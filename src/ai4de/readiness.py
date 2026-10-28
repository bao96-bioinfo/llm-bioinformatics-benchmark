"""Author-side readiness is distinct from independent approval and scientific results."""
import json
import hashlib
from pathlib import Path
import zipfile

from .artifacts import safe_path,sha256_file,utc_now,digest,tree_hash
from .studies import validate_packet,files_by_role,packet_digest,reference_computation_kind


def readiness_binding(root,registry):
    root=Path(root);packets={};previews={};paired=[]
    for study in registry['studies']:
        sid=study['study_id'];packets[sid]=None;previews[sid]=None
        if study.get('candidate_packet'):
            path=safe_path(root,study['candidate_packet'])
            if path.is_file():
                packet=validate_packet(path,False);packets[sid]=packet_digest(packet)
                if packet.get('n_pairs'):paired.append(sid)
        if study.get('preview_eligibility'):
            path=safe_path(root,study['preview_eligibility'])
            if path.is_file():previews[sid]=sha256_file(path)
    protocol=root/'configs/clean_rerun.json'
    return {'registry_hash':digest(registry),'protocol_hash':digest(json.loads(protocol.read_text())) if protocol.is_file() else None,
            'packet_digests':packets,'preview_sha256':previews,'paired_studies':sorted(paired),
            'supplementary_studies':sorted(registry.get('proposed_conventional_subset',[]))}


def verify_export_evidence(root,record,binding):
    manifest_path=record.get('export_manifest');archive_path=record.get('export_zip')
    if manifest_path not in record['files'] or archive_path not in record['files']:return False
    manifest=json.loads(safe_path(root,manifest_path).read_text())
    if manifest.get('package_id')!=digest({k:v for k,v in manifest.items() if k!='package_id'}):return False
    if not binding['packet_digests'] or any(v is None for v in binding['packet_digests'].values()):return False
    if manifest.get('study_packet_digests')!=binding['packet_digests']:return False
    with zipfile.ZipFile(safe_path(root,archive_path)) as archive:
        names=[i.filename for i in archive.infolist() if not i.is_dir()]
        if len(names)!=len(set(names)) or set(names)!=set(manifest['files'])|{'manifest.json'}:return False
        if archive.read('manifest.json')!=safe_path(root,manifest_path).read_bytes():return False
        for name,value in manifest['files'].items():
            safe_path(root,name)
            if hashlib.sha256(archive.read(name)).hexdigest()!=value:return False
        studies=json.loads(archive.read('studies.json'))
        if len(studies)!=len(binding['packet_digests']) or {s['study_id'] for s in studies}!=set(binding['packet_digests']):return False
    return True


def verify_supplementary_evidence(root,record,binding):
    from .challenges import VARIANTS
    packets=record.get('supplementary_packets',{});previews=record.get('supplementary_previews',{})
    omitted=record.get('omitted_pairing_eligibility',{})
    if set(packets)!=set(binding['supplementary_studies']) or set(previews)!=set(packets):return False
    if set(omitted)!=set(binding['paired_studies']):return False
    for sid,variants in packets.items():
        if set(variants)!=set(VARIANTS):return False
        for cid,name in variants.items():
            if name not in record['files']:return False
            path=safe_path(root,name);packet=validate_packet(path,False);roles=files_by_role(packet,path.parent)
            if packet['study_id']!=sid:return False
            structural=cid in ('missing_group','complete_confounding')
            if reference_computation_kind(packet,path.parent)!=('structural_nonidentifiability' if structural else 'fitted_reference'):return False
            if cid=='unchanged':
                if packet_digest(packet)!=binding['packet_digests'][sid]:return False
            else:
                variant=json.loads(roles['variant_specification'].read_text())
                if variant['variant']!=cid or variant['source_packet_digest']!=binding['packet_digests'][sid]:return False
    for sid,name in {**previews,**{s+'-pairing':p for s,p in omitted.items()}}.items():
        if name not in record['files']:return False
        eligibility=json.loads(safe_path(root,name).read_text());pairing=sid.endswith('-pairing')
        expected={'pairing_correct','pairing_omitted'} if pairing else set(VARIANTS)
        cases=eligibility['cases'];targets=[]
        if len(cases)!=len(expected) or {c['condition_id'] for c in cases}!=expected or eligibility.get('excluded'):return False
        for case in cases:
            path=Path(case['case_path'])
            if not path.is_absolute():path=safe_path(root,case['case_path'])
            if tree_hash(path)!=case['case_hash']:return False
            metadata=json.loads((path/'case.json').read_text())
            if metadata['study_id']!=sid.removesuffix('-pairing') or metadata['data_kind']!='reference_review_preview':return False
            targets.append(json.loads((path/'input/requested_features.json').read_text()))
        if any(t!=targets[0] for t in targets[1:]):return False
    return True


def verified_evidence(root,path,purpose,binding=None):
    try:
        path=Path(root)/path
        if not path.is_file():return False
        record=json.loads(path.read_text())
        if record.get('status')!='passed' or record.get('purpose')!=purpose or not record.get('files'):return False
        for name,value in record['files'].items():
            p=safe_path(root,name)
            if not p.is_file() or sha256_file(p)!=value:return False
        if purpose in ('fresh_download_check','supplementary_reference_checks'):
            if binding is None or record.get('binding')!=binding:return False
            check=verify_export_evidence if purpose=='fresh_download_check' else verify_supplementary_evidence
            return check(root,record,binding)
        return True
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile):return False


def assess_readiness(root,registry):
    root=Path(root);missing=[];ready_studies=[];states=[]
    wanted=registry['planned_new_studies']+registry['planned_worked_examples']
    if len(registry['studies'])!=wanted:missing.append(f'Study coverage: {len(registry["studies"])} of {wanted} planned studies selected')
    if len({s['study_id'] for s in registry['studies']})!=len(registry['studies']):missing.append('Duplicate selected study IDs')
    for slot in registry.get('missing_slots',[]):missing.append(f'Unfilled {slot["domain"]} slot {slot["slot"]}: {slot["status"]}')
    for study in registry['studies']:
        sid=study['study_id'];candidate=study.get('candidate_packet');ok=False;error=None
        try:
            if not candidate:raise ValueError('candidate reference has not been prepared')
            path=root/candidate;packet=validate_packet(path,require_review=False);roles=files_by_role(packet,path.parent)
            if packet['study_id']!=sid:raise ValueError('Reference identity mismatch')
            for role in ('reference_results','computational_checks','starter_comparison','starter_script','annotation','source_review'):
                if role not in roles:raise ValueError('Reference lacks '+role)
            checks=json.loads(roles['computational_checks'].read_text());comparison=json.loads(roles['starter_comparison'].read_text())
            if not checks.get('status','').startswith('computational_checks_passed') or comparison.get('pass') is not True:raise ValueError('Computational reference checks did not pass')
            preview=study.get('preview_eligibility')
            if not preview or not (root/preview).is_file():raise ValueError('Rendered task applicability preview is missing')
            eligibility=json.loads((root/preview).read_text())
            if not eligibility.get('cases'):raise ValueError('No eligible rendered tasks')
            ok=True;ready_studies.append(sid)
        except (OSError,ValueError,KeyError) as exc:error=str(exc);missing.append(sid+' reference preparation: '+error)
        states.append({'study_id':sid,'candidate_ready':ok,'error':error,'independent_review':study.get('reference_review','pending')})
    try:binding=readiness_binding(root,registry)
    except (OSError,ValueError,KeyError) as exc:binding=None;missing.append('Cannot bind current source/reference inventory: '+str(exc))
    evidence={
        'software_tests':verified_evidence(root,'registry/verification/software.json','software_tests'),
        'fresh_download':verified_evidence(root,'registry/verification/analyst_export.json','fresh_download_check',binding),
        'live_integration':verified_evidence(root,'registry/verification/live_integration.json','live_cli_and_supervision_integration'),
        'supplementary_references':verified_evidence(root,'registry/verification/supplementary.json','supplementary_reference_checks',binding)}
    for name,passed in evidence.items():
        if not passed:missing.append(name.replace('_',' ')+' evidence is missing or stale')
    return {'schema_version':1,'created_at':utc_now(),'ready':not missing,'status':'ready_for_initial_assignment' if not missing else 'development_not_ready_to_invite',
            'n_planned_studies':wanted,'n_selected_studies':len(registry['studies']),'n_candidate_references':len(ready_studies),
            'studies':states,'evidence':evidence,'missing':missing,'binding':binding,
            'independent_approval':'Not granted by this checker. Actual named analyst reviews precede scientific model runs.',
            'model_results':'Not implied by readiness. Expert-dependent outputs are generated in later stages of the same assignment.'}
