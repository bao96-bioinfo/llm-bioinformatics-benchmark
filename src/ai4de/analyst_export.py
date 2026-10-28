"""Allowlisted neutral toolkit and separate role-specific, hash-bound assignments."""
import gzip
import json
from pathlib import Path
import shutil

from .artifacts import digest, safe_path, sha256_file, write_new_json, utc_now
from .studies import validate_packet, files_by_role, packet_digest

ROOT=Path(__file__).resolve().parents[2]
NEUTRAL_ROLES={'counts','samples','annotation','analysis_contract','reference_spec','source_review','original_metadata'}


def copy_checked(source,destination):
    source,destination=Path(source),Path(destination)
    if source.is_symlink() or not source.is_file():raise ValueError('Only regular files may be exported')
    before=sha256_file(source);destination.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as inp,destination.open('xb') as out:shutil.copyfileobj(inp,out)
    if sha256_file(destination)!=before:raise ValueError('Source changed while exporting')


def export_task(task,files,output):
    output=Path(output)
    # Validate all paths before producing a partial task directory.
    for name,source in files.items():
        safe_path(output,name)
        if Path(source).is_symlink() or not Path(source).is_file():raise ValueError('Nonregular task file')
    hashes={name:sha256_file(source) for name,source in files.items()}
    if task.get('files') is not None and task['files']!=hashes:raise ValueError('Checkpoint files changed before export')
    if task['kind'] not in ('reference','assessment','supervision','conventional'):raise ValueError('Unknown task role')
    if task['kind'] in ('supervision','conventional') and any('_reference' in n or 'reference_results' in n or 'episode.json' in n for n in files):
        raise ValueError('Role-inappropriate reference or model identity file')
    output.mkdir(parents=True,exist_ok=False)
    for name,source in files.items():copy_checked(source,safe_path(output,name))
    frozen={**task,'files':hashes};frozen['package_hash']=digest(frozen)
    write_new_json(output/'task.json',frozen)
    return output/'task.json'


def export_toolkit(packet_paths,output,readiness):
    packets=[(Path(p),validate_packet(p,require_review=False)) for p in packet_paths]
    inventory={p['study_id']:packet_digest(p) for _,p in packets}
    if len(inventory)!=len(packets):raise ValueError('Duplicate exported study')
    if readiness.get('ready') and (not inventory or len(inventory)!=readiness.get('n_planned_studies')
            or inventory!=readiness.get('binding',{}).get('packet_digests')):
        raise ValueError('Ready export must contain the exact complete verified packet inventory')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    for name in ('analyst.py','README.md','TASKS.md','form.html'):
        copy_checked(ROOT/'analyst_package'/name,output/name)
    for name in ('__init__.py','artifacts.py','runtime.py','review_workflow.py','tools.py'):
        copy_checked(ROOT/'src/ai4de'/name,output/'_kit/ai4de'/name)
    for name in ('Dockerfile','install.R','check_runtime.R','probe_runtime.py','versions.json'):
        copy_checked(ROOT/'runtime'/name,output/'runtime'/name)
    for name in ('reference_deseq2.R','check_generic_reference.R'):
        copy_checked(ROOT/'scripts'/name,output/'scripts'/name)
    copy_checked(ROOT/'configs/review_policy.json',output/'review_policy.json')
    studies=[]
    for packet_path,packet in packets:
        sid=packet['study_id'];destination=safe_path(output,'studies/'+sid)
        destination.mkdir(parents=True,exist_ok=False)
        roles=files_by_role(packet,packet_path.parent);inputs={}
        if 'source_specification' in roles:
            source_spec=json.loads(roles['source_specification'].read_text())
            public={k:source_spec[k] for k in ('source_claim','review_questions','samples','annotation') if k in source_spec}
            public['sources']=[{k:v for k,v in s.items() if k!='path'} for s in source_spec['sources']]
            if isinstance(public.get('annotation'),dict):public['annotation'].pop('source_path',None)
            write_new_json(destination/'sources.json',public)
        for role in sorted(NEUTRAL_ROLES&roles.keys()):
            source=roles[role];name=role+source.suffix
            if role in ('counts','original_metadata'):
                name='counts.tsv.gz' if role=='counts' else name+'.gz'
                with source.open('rb') as inp,(destination/name).open('xb') as raw:
                    with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as out:shutil.copyfileobj(inp,out)
                if sha256_file(source)!=next(f['sha256'] for f in packet['files'] if f['role']==role):raise ValueError('Compressed input changed')
            else:copy_checked(source,destination/name)
            inputs[role]=name
        study={'study_id':sid,'domain':packet['domain'],'role':packet['role'],
               'condition_a':packet['condition_a'],'condition_b':packet['condition_b'],
               'n_samples':packet.get('n_samples'),'n_pairs':packet.get('n_pairs'),'inputs':inputs,
               'status':'source_candidate_not_independent_approval'}
        write_new_json(destination/'study.json',study);studies.append(study)
    write_new_json(output/'studies.json',studies)
    write_new_json(output/'readiness.json',readiness)
    (output/'.gitignore').write_text('__pycache__/\n*.pyc\nwork/\nreturns/\ndata/runtime/\n')
    files={p.relative_to(output).as_posix():sha256_file(p) for p in sorted(output.rglob('*')) if p.is_file()}
    manifest={'schema_version':1,'created_at':utc_now(),'purpose':'neutral_analyst_toolkit',
              'ready_to_invite':bool(readiness.get('ready')),'study_packet_digests':inventory,'files':files}
    manifest['package_id']=digest(manifest)
    write_new_json(output/'manifest.json',manifest)
    return output/'manifest.json'
