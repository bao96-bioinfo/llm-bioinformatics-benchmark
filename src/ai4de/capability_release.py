"""Freeze, run and replay the computational-reference capability experiment."""
import json
from pathlib import Path
import uuid

from .artifacts import digest, safe_path, sha256_file, tree_hash, utc_now, write_new_json
from .capability_analysis import summarize_capability
from .capability_cases import build_capability_cases
from .capability_scoring import score_capability_episode
from .protocol import build_schedule, load_protocol
from .runner import run_episode, validate_episode, validate_launch
from .runtime import load_verified_runtime
from .scoring import EXECUTION_HOLDS
from .transports import preflight

ROOT = Path(__file__).resolve().parents[2]


def software_hashes(root=ROOT):
    root = Path(root)
    paths = [*root.glob('src/ai4de/*.py'), *root.glob('prompts/*'),
             root/'scripts/run_capability_evaluation.py', root/'requirements-verified.txt',
             root/'runtime/versions.json']
    return {str(p.relative_to(root)): sha256_file(p) for p in sorted(paths) if p.is_file()}


def paper_claim_from_spec(spec):
    claim = spec.get('source_claim')
    if claim is None:
        return None
    direction = claim.get('claimed_direction', claim.get('direction', ''))
    if direction.startswith('higher'):
        sign = 'up'
    elif direction.startswith('lower'):
        sign = 'down'
    else:
        raise ValueError('Published-claim direction needs explicit curation')
    for field, expected in [('contrast_numerator', spec['condition_b']), ('contrast_denominator', spec['condition_a'])]:
        if field in claim and claim[field] != expected:
            raise ValueError('Published claim uses another comparison')
    return {'feature_id': claim.get('exact_count_row', claim.get('count_id')),
            'gene_name': claim['gene'], 'direction': sign,
            'source_location': claim.get('source_location', claim.get('location')),
            'selection_basis': claim.get('source_basis', claim.get('basis')),
            'curation': 'author-curated before agent outcomes; not independently adjudicated'}


def prepare_release(destination, registry_path=ROOT/'registry/pilot_studies.json',
                    protocol_path=ROOT/'configs/capability.json', project_root=ROOT):
    project_root = Path(project_root).resolve()
    protocol = load_protocol(protocol_path)
    if protocol.get('suite') != 'capability':
        raise ValueError('Only the capability protocol belongs in this release')
    registry = json.loads(Path(registry_path).read_text())
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    write_new_json(destination/'protocol.json', protocol)
    eligibility = []; references = []
    for study in registry['studies']:
        packet = project_root/study['candidate_packet']
        spec_path = project_root/study['specification'] if study.get('specification') else None
        claim = paper_claim_from_spec(json.loads(spec_path.read_text())) if spec_path else None
        cases = build_capability_cases(packet, destination/'cases'/study['study_id'], protocol, claim)
        eligible = json.loads((destination/'cases'/study['study_id']/'eligibility.json').read_text())
        if eligible['study_id'] != study['study_id']:
            raise ValueError('Registry and packet study IDs differ')
        eligibility.append(eligible)
        metadata = json.loads((Path(cases[0]['case_path'])/'case.json').read_text())
        if len({json.loads((Path(c['case_path'])/'case.json').read_text())['input_hash'] for c in cases}) != 1:
            raise ValueError('Instruction conditions must receive identical inputs')
        references.append({'study_id': study['study_id'], 'domain': eligible['domain'],
            'role': eligible['role'], 'packet': str(packet), 'packet_sha256': sha256_file(packet),
            'specification_sha256': sha256_file(spec_path) if spec_path else None,
            'validation': metadata['reference_validation'], 'paper_claim': metadata['paper_claim']})
    schedule = build_schedule(protocol, eligibility, protocol['seed'])
    write_new_json(destination/'schedule.json', schedule)
    write_new_json(destination/'reference_summary.json', references)
    files = {str(p.relative_to(destination)): sha256_file(p) for p in sorted(destination.rglob('*')) if p.is_file()}
    manifest = {'schema_version': 1, 'created_at': utc_now(), 'purpose': 'agentic_de_capability',
        'protocol_hash': digest(protocol), 'n_studies': len(eligibility), 'n_cases': sum(len(e['cases']) for e in eligibility),
        'n_episodes': len(schedule), 'references': references, 'files': files, 'software': software_hashes(project_root),
        'human_review_required': False, 'scientific_results': False,
        'scope': 'Author-staged cohorts; computational reference checks; ordinary/specific guidance; no human baseline.'}
    write_new_json(destination/'manifest.json', manifest)
    return manifest


def load_release(batch, verify_software=True):
    batch = Path(batch).resolve()
    manifest = json.loads((batch/'manifest.json').read_text())
    if manifest.get('purpose') != 'agentic_de_capability':
        raise ValueError('Not a capability release')
    actual = {str(p.relative_to(batch)) for p in batch.rglob('*') if p.is_file() and p != batch/'manifest.json'}
    if actual != set(manifest['files']):
        raise ValueError('Release file inventory changed')
    for name, expected in manifest['files'].items():
        if sha256_file(safe_path(batch, name)) != expected:
            raise ValueError('Release file hash changed: '+name)
    if verify_software and manifest['software'] != software_hashes():
        raise ValueError('Release software changed; freeze a new release before new model calls')
    protocol = load_protocol(batch/'protocol.json')
    if digest(protocol) != manifest['protocol_hash']:
        raise ValueError('Release protocol hash changed')
    schedule = json.loads((batch/'schedule.json').read_text())
    eligibility = [json.loads((batch/'cases'/r['study_id']/'eligibility.json').read_text()) for r in manifest['references']]
    if build_schedule(protocol, eligibility, protocol['seed']) != schedule or len(schedule) != manifest['n_episodes']:
        raise ValueError('Release schedule differs from the complete crossed design')
    for eligible in eligibility:
        if {c['condition_id'] for c in eligible['cases']} != {'ordinary', 'specific'}:
            raise ValueError('Release lacks matched instruction conditions')
        for case in eligible['cases']:
            if not Path(case['case_path']).resolve().is_relative_to(batch/'cases') or tree_hash(case['case_path']) != case['case_hash']:
                raise ValueError('Release case hash or path changed')
    return {'manifest': manifest, 'protocol': protocol, 'schedule': schedule}


def run_release(batch, runtime_path, output, execute=False, limit=None):
    release = load_release(batch); schedule = release['schedule']; output = Path(output).resolve()
    if limit is not None and limit < 1:
        raise ValueError('limit must be positive')
    pending = [row for row in schedule if not (output/row['episode_id']).exists()]
    report = {'mode': 'execute' if execute else 'dry_run_no_model_calls', 'n_scheduled': len(schedule),
              'existing_preserved': len(schedule)-len(pending), 'pending': len(pending), 'launched': 0}
    if not execute:
        return report
    runtime = load_verified_runtime(runtime_path)
    binding = {'batch': str(Path(batch).resolve()), 'manifest_sha256': sha256_file(Path(batch)/'manifest.json'),
               'runtime_sha256': sha256_file(runtime_path)}
    output.mkdir(parents=True, exist_ok=True)
    if (output/'batch.json').exists():
        if json.loads((output/'batch.json').read_text()) != binding:
            raise ValueError('Run directory is bound to another batch or runtime')
    else:
        write_new_json(output/'batch.json', binding)
    # Validate every case before spending on access checks, including existing attempts.
    for row in {r['case_path']: r for r in schedule}.values():
        validate_episode(row, release['protocol'])
    if not pending:
        return {**report, 'status': 'all_attempts_preserved'}
    check_dir = output/'preflights'/uuid.uuid4().hex
    print(json.dumps({'stage': 'preflight', 'path': str(check_dir)}), flush=True)
    check = preflight(release['protocol'], check_dir, execute=True)
    if not all(row['status'] == 'ready' for row in check['records']):
        return {**report, 'status': 'preflight_blocked', 'preflight': str(check_dir/'preflight.json')}
    runtime.update(protocol=release['protocol'], preflight=check)
    selected = pending if limit is None else pending[:limit]
    for row in selected:
        validate_launch(row, row['case_path'], runtime)
    status = 'selected_attempts_finished'
    for row in selected:
        print(json.dumps({'stage': 'episode_start', 'order': row['order'], 'study': row['study_id'],
                          'condition': row['condition_id'], 'configuration': row['config_id'],
                          'repeat': row['repeat'], 'episode_id': row['episode_id']}), flush=True)
        result = run_episode(row, row['case_path'], output, runtime)
        report['launched'] += 1
        print(json.dumps({'stage': 'episode_end', 'episode_id': row['episode_id'], 'status': result['status']}), flush=True)
        if result['status'] in EXECUTION_HOLDS:
            status = 'execution_hold'
            break
    return {**report, 'status': status, 'pending': len(pending)-report['launched']}


def summarize_release(batch, runs, output):
    release = load_release(batch); runs = Path(runs)
    scores = [score_capability_episode(runs/r['episode_id'], r['case_path'], scheduled_episode=r)
              for r in release['schedule'] if (runs/r['episode_id']).exists()]
    summary = summarize_capability(release['schedule'], scores)
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    write_new_json(output/'scores.json', scores); write_new_json(output/'summary.json', summary)
    from .capability_plotting import plot_capability_overview
    figures = plot_capability_overview(summary, output/'figures')
    # Wenric is always separate; never enters the new-study estimate.
    worked = plot_capability_overview(summary, output/'worked_example', cohort='worked_example')
    write_new_json(output/'provenance.json', {'batch_manifest_sha256': sha256_file(Path(batch)/'manifest.json'),
        'runs': str(runs.resolve()), 'created_at': utc_now(), 'software': software_hashes(),
        'figures': [str(p.relative_to(output)) for p in figures+worked]})
    return summary
