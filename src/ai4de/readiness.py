"""Author-side readiness is distinct from independent approval and scientific results."""
import json
from pathlib import Path

from .artifacts import safe_path,sha256_file,utc_now
from .studies import validate_packet,files_by_role


def verified_evidence(root,path,purpose):
    path=Path(root)/path
    if not path.is_file():return False
    record=json.loads(path.read_text())
    if record.get('status')!='passed' or record.get('purpose')!=purpose or not record.get('files'):return False
    for name,value in record['files'].items():
        p=safe_path(root,name)
        if not p.is_file() or sha256_file(p)!=value:return False
    return True


def assess_readiness(root,registry):
    root=Path(root);missing=[];ready_studies=[];states=[]
    wanted=registry['planned_new_studies']+registry['planned_worked_examples']
    if len(registry['studies'])!=wanted:missing.append(f'Study coverage: {len(registry["studies"])} of {wanted} planned studies selected')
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
    evidence={
        'software_tests':verified_evidence(root,'registry/verification/software.json','software_tests'),
        'fresh_download':verified_evidence(root,'registry/verification/analyst_export.json','fresh_download_check'),
        'live_integration':verified_evidence(root,'registry/verification/live_integration.json','live_cli_and_supervision_integration'),
        'supplementary_references':verified_evidence(root,'registry/verification/supplementary.json','supplementary_reference_checks')}
    for name,passed in evidence.items():
        if not passed:missing.append(name.replace('_',' ')+' evidence is missing or stale')
    return {'schema_version':1,'created_at':utc_now(),'ready':not missing,'status':'ready_for_initial_assignment' if not missing else 'development_not_ready_to_invite',
            'n_planned_studies':wanted,'n_selected_studies':len(registry['studies']),'n_candidate_references':len(ready_studies),
            'studies':states,'evidence':evidence,'missing':missing,
            'independent_approval':'Not granted by this checker. Actual named analyst reviews precede scientific model runs.',
            'model_results':'Not implied by readiness. Expert-dependent outputs are generated in later stages of the same assignment.'}
