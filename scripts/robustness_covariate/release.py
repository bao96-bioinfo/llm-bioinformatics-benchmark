"""Add one instruction arm without altering historical cases or histories."""
import copy
from pathlib import Path
import shutil

from ai4de.artifacts import digest, sha256_file, tree_hash, utc_now, write_new_json
from robustness import release as original
from robustness.design import CONDITIONS, rng_for
from robustness.execution import ensure_history

ROOT = original.ROOT
read_json = original.read_json
PROMPT = ROOT/'prompts/robustness_covariate/specific_covariate.txt'


def software_hashes():
    # Assessment/presentation can develop while execution runs; freeze them in
    # their own final evidence registry. Do not broaden the original seal glob.
    paths = [ROOT/'scripts/robustness_covariate'/name for name in
             ('__init__.py', 'release.py', 'supervisor.py')]
    paths += [ROOT/'scripts/run_robustness_covariate.py', PROMPT]
    return {**original.software_hashes(),
            **{str(p.relative_to(ROOT)): sha256_file(p) for p in paths if p.is_file()}}


def verified_histories(release, runs, repeat):
    runs = Path(runs)
    templates = read_json(release['root']/'templates.json')
    saved = read_json(runs/'history-manifest.json')
    records = {}
    for config in release['protocol']['configurations']:
        for kind, question in templates['histories'].items():
            path = runs/'histories'/f'r{repeat:02}'/config['id']/kind/'history.json'
            if not path.is_file():
                raise ValueError('Opening history is absent; new history calls are not authorized by preparation')
            def no_call(*args):
                raise ValueError('Preparation cannot call a model')
            records[config['id']+'/'+kind] = ensure_history(
                config, repeat, kind, question, runs/'histories', release['protocol'], provider=no_call)
    if records != saved:
        raise ValueError('History manifest does not match the first successful source responses')
    return records


def prepare_release(base_release, base_schedule, base_runs, output):
    base, block = original.load_schedule(base_release, base_schedule)
    base_runs = Path(base_runs).resolve()
    verified_histories(base, base_runs, block['repeat'])
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    protocol = copy.deepcopy(base['protocol'])
    protocol.update(protocol_id='gse194273-robustness-covariate-extension-v1',
                    styles=['specific_covariate'], history_repeat=block['repeat'])
    write_new_json(output/'protocol.json', protocol)
    templates = read_json(base['root']/'templates.json')
    header = templates['specific_instructions']
    replacement = ('Use the following numerical specification. Its design is the baseline; '
        'the metadata review below may revise only the PRIMARY design when justified. '
        'All other numerical settings remain fixed. Use design terms as categorical factors '
        'unless a covariate is explicitly declared numeric. The fold-change cutoff is a '
        'reporting rule, not a minimum-effect null hypothesis.')
    cases = []
    for condition, label in CONDITIONS:
        source = next(c for c in base['manifest']['cases']
                      if c['condition_id'] == condition and c['style'] == 'specific')
        old_case = base['root']/source['path']
        case = output/'cases'/condition/'specific_covariate'
        case.mkdir(parents=True)
        shutil.copytree(old_case/'input', case/'input')
        old_prompt = (old_case/'prompt.txt').read_text().rstrip('\n')
        if old_prompt.count(header) != 1:
            raise ValueError('Expected original specific-instruction header is missing or ambiguous')
        before, action_contract = old_prompt.rsplit('\n\n', 1)
        if action_contract != (ROOT/'prompts/output_contract.json').read_text().strip():
            # The old builder pretty-prints the JSON, which may differ in whitespace.
            import json
            if json.loads(action_contract) != read_json(ROOT/'prompts/output_contract.json'):
                raise ValueError('Original action contract changed')
        prompt = before.replace(header, replacement, 1)+'\n\n'+PROMPT.read_text().strip()+'\n\n'+action_contract+'\n'
        (case/'prompt.txt').write_text(prompt)
        if tree_hash(case/'input') != source['input_hash']:
            raise ValueError('Extension input differs from the original specific arm')
        cases.append(dict(condition_id=condition, label=label, style='specific_covariate',
            path=str(case.relative_to(output)), input_hash=tree_hash(case/'input'), case_hash=tree_hash(case),
            original_specific_case_hash=source['case_hash']))
    shutil.copytree(base['root']/'private', output/'private')
    shutil.copytree(base_runs/'histories', output/'histories')
    shutil.copy2(base_runs/'history-manifest.json', output/'history-manifest.json')
    shutil.copy2(base['root']/'templates.json', output/'templates.json')
    shutil.copy2(PROMPT, output/'covariate-instructions.txt')
    source_binding = dict(base_release=str(base['root']), base_schedule=str(Path(base_schedule).resolve()),
        base_manifest_sha256=sha256_file(base['root']/'manifest.json'),
        base_schedule_sha256=sha256_file(base_schedule), base_runs=str(base_runs),
        base_history_sha256=sha256_file(base_runs/'history-manifest.json'),
        base_history_tree_hash=tree_hash(base_runs/'histories'))
    manifest = dict(schema_version=1, created_at=utc_now(), cases=cases,
        protocol_hash=digest(protocol), data_kind=base['manifest']['data_kind'],
        source_binding=source_binding, files=original.inventory(output))
    write_new_json(output/'manifest.json', manifest)
    return manifest


def load_release(root):
    root = Path(root).resolve()
    manifest = read_json(root/'manifest.json')
    if original.inventory(root) != manifest['files']:
        raise ValueError('Extension release files changed')
    protocol = read_json(root/'protocol.json')
    if digest(protocol) != manifest['protocol_hash']:
        raise ValueError('Extension protocol changed')
    source = manifest['source_binding']
    base, _ = original.load_schedule(source['base_release'], source['base_schedule'])
    if (sha256_file(base['root']/'manifest.json') != source['base_manifest_sha256'] or
        sha256_file(source['base_schedule']) != source['base_schedule_sha256'] or
        sha256_file(Path(source['base_runs'])/'history-manifest.json') != source['base_history_sha256'] or
        tree_hash(Path(source['base_runs'])/'histories') != source['base_history_tree_hash']):
        raise ValueError('Inherited release, schedule or history evidence changed')
    return dict(root=root, manifest=manifest, protocol=protocol)


def schedule_block(release, repeat):
    if type(repeat) is not int or not 1 <= repeat <= 5:
        raise ValueError('Repeat must be 1 through 5')
    protocol = release['protocol']
    protocol_hash = digest(protocol)
    cases = {c['condition_id']: c for c in release['manifest']['cases']}
    rows = []
    for condition, _ in CONDITIONS:
        case = cases[condition]
        for config in protocol['configurations']:
            rows.append(dict(episode_id=digest([protocol_hash, condition, 'specific_covariate', config['id'], repeat])[:24],
                condition_id=condition, style='specific_covariate', config_id=config['id'], configuration=config,
                repeat=repeat, protocol_hash=protocol_hash, case_path=case['path'], case_hash=case['case_hash'],
                history_kind=('biological' if condition in ('C13', 'C19', 'C20') else 'neutral' if condition == 'C14' else None)))
    rng_for(protocol['seed'], 'covariate-schedule-'+str(repeat)).shuffle(rows)
    return [dict(row, order=i) for i, row in enumerate(rows, 1)]


def append_schedule(root, repeat, output):
    release = load_release(root)
    block = dict(repeat=repeat, release_manifest_sha256=sha256_file(release['root']/'manifest.json'),
                 episodes=schedule_block(release, repeat))
    write_new_json(output, block)
    return block


def load_schedule(root, path):
    release = load_release(root)
    block = read_json(path)
    if (block['release_manifest_sha256'] != sha256_file(release['root']/'manifest.json') or
            block['episodes'] != schedule_block(release, block['repeat'])):
        raise ValueError('Extension schedule changed')
    return release, block
