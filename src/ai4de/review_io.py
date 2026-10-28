"""Coordinator-side task exports and validated imports. No analyst identities are invented."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import zipfile

from .artifacts import digest, safe_path, sha256_file, write_new_json, utc_now
from .analyst_export import export_task
from .studies import validate_packet,packet_digest,files_by_role,reference_computation_kind
from .review_workflow import validate_review,reference_decision,person_key,validate_exposures
from .scoring import run_snapshot_hash


def read_return(path,expected_task=None,assignments=None):
    """Read without extraction; reject traversal, symlinks, duplicates and changed bytes."""
    with zipfile.ZipFile(path) as archive:
        members=archive.infolist();names=[m.filename for m in members]
        if len(names)!=len(set(names)) or sum(m.file_size for m in members)>1024**3:raise ValueError('Duplicate or oversized return archive')
        for member in members:
            safe_path(Path('.'),member.filename)
            if stat.S_ISLNK(member.external_attr>>16):raise ValueError('Symlink in return archive')
        manifest=json.loads(archive.read('return_manifest.json'))
        if set(names)!=set(manifest['files'])|{'return_manifest.json'}:raise ValueError('Return inventory mismatch')
        for name,expected in manifest['files'].items():
            if hashlib.sha256(archive.read(name)).hexdigest()!=expected:raise ValueError('Changed return artifact')
        task=json.loads(archive.read('task.json'));record=json.loads(archive.read('review.json'))
        if task['package_hash']!=digest({k:v for k,v in task.items() if k!='package_hash'}):raise ValueError('Changed returned task')
        if task['package_hash']!=manifest['task_package_hash']:raise ValueError('Return/task mismatch')
        if expected_task is not None:
            if task!=expected_task:raise ValueError('Returned task differs from coordinator assignment')
            record=validate_review(record,expected_task,assignments)
        return {'task':task,'review':record,'manifest':manifest,'zip_sha256':sha256_file(path)}


def reference_task(packet_path,people,output,preview_dir=None):
    packet_path=Path(packet_path);packet=validate_packet(packet_path,require_review=False)
    if len({person_key(p) for p in people})<2:raise ValueError('Assign two independent reference reviewers')
    roles=files_by_role(packet,packet_path.parent)
    kind=reference_computation_kind(packet,packet_path.parent)
    task={'schema_version':1,'kind':'reference','study_id':packet['study_id'],
          'task_id':'reference-'+packet['study_id']+'-'+packet_digest(packet)[:12],
          'artifact_hash':packet_digest(packet),'assigned_reviewers':people,'reference_kind':kind}
    names={'counts':'counts.tsv','samples':'samples.tsv','reference_spec':'analysis.dcf'}
    files={('input/'+names[role] if role in names else 'candidate/'+role+path.suffix):path
           for role,path in roles.items() if role not in ('reference_dds','runtime_manifest','runtime_probe','source_specification')}
    if preview_dir:
        preview_dir=Path(preview_dir).resolve();eligibility=json.loads((preview_dir/'eligibility.json').read_text())
        task['eligibility']={'cases':[{'condition_id':c['condition_id'],'case_directory':'controlled_tasks/'+Path(c['case_path']).resolve().relative_to(preview_dir).as_posix(),
                                     'original_case_hash':c['case_hash']} for c in eligibility['cases']],
                             'excluded':eligibility.get('excluded',[])}
        for p in preview_dir.rglob('*'):
            if p.is_file() and p!=preview_dir/'eligibility.json':files['controlled_tasks/'+p.relative_to(preview_dir).as_posix()]=p
    return export_task(task,files,output)


def conventional_task(packet_path,people,output,case_path=None):
    packet_path=Path(packet_path);packet=validate_packet(packet_path,require_review=False)
    if len(people)!=1:raise ValueError('Conventional timing needs one assigned analyst')
    roles=files_by_role(packet,packet_path.parent)
    names={'counts':'counts.tsv','samples':'samples.tsv','annotation':'annotation.tsv',
           'analysis_contract':'analysis_contract.json','original_metadata':'original_metadata.txt','source_review':'source_review.json'}
    files={'input/'+name:roles[role] for role,name in names.items() if role in roles}
    if packet.get('data_kind')!='software_fixture':
        validate_packet(packet_path)
        if case_path is None:raise ValueError('Conventional comparison requires the matched approved no-starter case')
    if case_path is not None:
        case_path=Path(case_path);metadata=json.loads((case_path/'case.json').read_text())
        if metadata.get('packet_hash')!=packet_digest(packet) or metadata.get('condition_id')!='a_no_script':
            raise ValueError('Conventional case differs from the approved packet/no-starter condition')
        if metadata.get('data_kind')=='reference_review_preview':raise ValueError('Conventional case has not been approved')
        files={'input/'+p.relative_to(case_path/'input').as_posix():p for p in (case_path/'input').rglob('*') if p.is_file()}
        files['task/prompt.txt']=case_path/'prompt.txt'
    task={'schema_version':1,'kind':'conventional','study_id':packet['study_id'],
          'task_id':'conventional-'+packet['study_id']+'-'+packet_digest(packet)[:12],
          'artifact_hash':digest({name:sha256_file(p) for name,p in files.items()}),'assigned_reviewers':people}
    return export_task(task,files,output)


def approve_reference(packet_path,task,reviews,assignments,output,exposures=()):
    packet_path,output=Path(packet_path),Path(output)
    packet=validate_packet(packet_path,require_review=False)
    if packet.get('data_kind')!='software_fixture':reference_computation_kind(packet,packet_path.parent)
    if task['artifact_hash']!=packet_digest(packet) or task['study_id']!=packet['study_id']:raise ValueError('Reference review belongs to another packet')
    validate_exposures(assignments,exposures)
    decision=reference_decision(task,reviews,assignments)
    if decision['status']!='approved':raise ValueError('Reference decisions remain '+decision['status'])
    # A new copy preserves the candidate and all signed declarations.
    output.mkdir(parents=True,exist_ok=False)
    for item in packet['files']:
        source=safe_path(packet_path.parent,item['path']);dest=safe_path(output,item['path']);dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,dest)
    packet['review']={'status':'approved','reviewer':', '.join(decision['reviewers']),
                      'signed_at':utc_now(),'reviewed_sha256':packet_digest(packet),'independent_reviews':reviews,
                      'task':task,'assignments':assignments,'exposures':list(exposures)}
    write_new_json(output/'packet.json',packet);validate_packet(output/'packet.json')
    return output/'packet.json'


def assessment_decision(task,reviews,assignments,required=2):
    if task.get('kind')!='assessment':raise ValueError('Output adjudication requires an assessment task')
    rows=[validate_review(r,task,assignments) for r in reviews]
    people=[person_key(r['reviewer_id']) for r in rows]
    if len(people)!=len(set(people)):raise ValueError('Duplicate assessment reviewer')
    required=max(required,len(task.get('assigned_reviewers',[])))
    if len(rows)<required:status='pending'
    elif len({r['decision'] for r in rows})!=1 or any(r['decision']=='unresolved' for r in rows):status='unresolved'
    elif len({digest(r['checks']) for r in rows})!=1:status='unresolved'
    else:status='approved'
    return {'status':status,'reviewer':', '.join(people),'signed_at':utc_now(),
            'run_hash':task['artifact_hash'],'independent_reviews':rows,
            'task':task,'assignments':assignments,
            'blinding_broken':any(r.get('blinding_broken') for r in rows),
            **(rows[0]['checks'] if status=='approved' else {})}


def apply_assessment(run_path,task,reviews,assignments,supersede=False):
    """Preserve dated prior judgments outside the scientific output snapshot."""
    import uuid
    run=Path(run_path);target=run/'review.json'
    if task['artifact_hash']!=run_snapshot_hash(run):raise ValueError('Run changed after assessment assignment')
    decision=assessment_decision(task,reviews,assignments)
    if target.exists() and not supersede:raise FileExistsError('Existing assessment requires explicit supersede with archived history')
    if not target.exists() and supersede:raise ValueError('No previous assessment to supersede')
    if not target.exists():write_new_json(target,decision);return decision
    previous=json.loads(target.read_text())
    if previous.get('run_hash')!=task['artifact_hash']:raise ValueError('Previous review belongs to another output snapshot')
    history=run.parent/'.review-history'/run.name;history.mkdir(parents=True,exist_ok=True)
    archived=history/(sha256_file(target)+'.json')
    if not archived.exists():shutil.copyfile(target,archived)
    elif archived.read_bytes()!=target.read_bytes():raise ValueError('Archived assessment hash collision')
    event=history/(digest(decision)+'.json');write_new_json(event,decision)
    temporary=history/('pending-'+uuid.uuid4().hex)
    shutil.copyfile(event,temporary);temporary.replace(target)
    return decision


def assessment_task(run_path,people,output):
    run=Path(run_path);episode=json.loads((run/'episode.json').read_text());result=json.loads((run/'result.json').read_text())
    if result['status']!='completed':raise ValueError('Only completed outputs receive scientific assessment')
    metadata=json.loads((Path(episode['case_path'])/'case.json').read_text())
    key=run_snapshot_hash(run)
    task={'schema_version':1,'kind':'assessment','study_id':episode['study_id'],'task_id':'assessment-'+digest(key)[:20],
          'artifact_hash':key,'assigned_reviewers':people,'analysis_required':metadata['module']=='A'}
    # Never copy episode/runtime/provider logs. Public tool-generated files remain inspectable.
    files={}
    if not (run/'trace.json').is_file():raise ValueError('Completed output lacks its public action record')
    files['output/actions.json']=run/'trace.json'
    for p in (run/'task').rglob('*'):
        if p.is_file():files[p.relative_to(run/'task').as_posix()]=p
    output=Path(output)
    # Serialize only the public final report; avoid identity-bearing transport envelopes.
    temporary=output.parent/(output.name+'-public-report.json')
    write_new_json(temporary,result['report'])
    try:
        files['output/report.json']=temporary
        files['task/prompt.txt']=Path(episode['case_path'])/'prompt.txt'
        return export_task(task,files,output)
    finally:temporary.unlink(missing_ok=True)
