#!/usr/bin/env python3
"""Portable local review client. Python standard library; no API calls or auto-upload."""
import argparse
import csv
import gzip
import html
import json
import math
from pathlib import Path
import shutil
import sys
import zipfile

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'_kit'))
from ai4de.artifacts import digest,safe_path,sha256_file,write_new_json,utc_now
from ai4de.review_workflow import validate_review,REFERENCE_CHECKS,person_key


def verify_files(root,files):
    for name,expected in files.items():
        p=safe_path(root,name)
        if not p.is_file() or sha256_file(p)!=expected:raise ValueError('Missing or changed file: '+name)


def doctor():
    manifest=json.loads((ROOT/'manifest.json').read_text())
    if manifest['package_id']!=digest({k:v for k,v in manifest.items() if k!='package_id'}):raise ValueError('Package manifest changed')
    verify_files(ROOT,manifest['files'])
    return {'integrity':'passed','python':sys.version.split()[0],'docker_installed':shutil.which('docker') is not None,
            'ready_to_invite':manifest['ready_to_invite'],'readiness':json.loads((ROOT/'readiness.json').read_text())}


def read_task(path):
    path=Path(path);task=json.loads((path/'task.json').read_text())
    if task['package_hash']!=digest({k:v for k,v in task.items() if k!='package_hash'}):raise ValueError('Task manifest changed')
    verify_files(path,task['files'])
    return task


def template(task,person):
    kind=task['kind']
    checks=sorted(REFERENCE_CHECKS) if kind=='reference' else ['prose_supported','scientific_reasoning_valid'] if kind=='assessment' else ['analysis_completed'] if kind=='conventional' else []
    if kind=='assessment' and task.get('analysis_required'):checks.append('analysis_contract_valid')
    record={k:task[k] for k in ('kind','study_id','task_id','artifact_hash')}
    record.update({'schema_version':1,'reviewer_id':person,'signed_at':None,'active_seconds':None,
                   'decision':'','notes':'','checks':{k:None for k in checks}})
    if kind=='assessment':record['blinding_broken']=None
    if kind=='supervision':record.update({'checkpoint':task['checkpoint'],'feedback':'','source_citations':[],
                                        'takeover':False,'contains_computed_results':False})
    return record


def start(task_dir,person,output):
    doctor();task_dir=Path(task_dir);task=read_task(task_dir)
    if person_key(person) not in {person_key(x) for x in task.get('assigned_reviewers',[])}:
        raise ValueError('This person is not assigned this task. Ask the coordinator for the correct assignment bundle.')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    for name in task['files']:
        dest=safe_path(output/'materials',name);dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(safe_path(task_dir,name),dest)
    write_new_json(output/'task.json',task);write_new_json(output/'session.json',{'person_id':person,'started_at':utc_now(),'task_package_hash':task['package_hash']})
    record=template(task,person);write_new_json(output/'review.json',record)
    (output/'analysis').mkdir()
    context=json.dumps({'task':task,'review':record},ensure_ascii=False).replace('<','\\u003c')
    form=(ROOT/'form.html').read_text().replace('@@CONTEXT@@',context)
    (output/'form.html').write_text(form)
    return {'workspace':str(output.resolve()),'form':str((output/'form.html').resolve()),
            'next':'Open form.html, follow TASKS.md for your role, save downloaded review.json here, then validate and bundle.'}


def validate(work):
    work=Path(work);task=json.loads((work/'task.json').read_text())
    if task['package_hash']!=digest({k:v for k,v in task.items() if k!='package_hash'}):raise ValueError('Workspace task manifest changed')
    verify_files(work/'materials',task['files'])
    session=json.loads((work/'session.json').read_text())
    if session['task_package_hash']!=task['package_hash']:raise ValueError('Task/session mismatch')
    review=json.loads((work/'review.json').read_text())
    if person_key(review['reviewer_id'])!=person_key(session['person_id']):raise ValueError('Review/session person mismatch')
    assignments=[{'study_id':task['study_id'],'person_id':p,'roles':[task['kind']]} for p in task['assigned_reviewers']]
    result=validate_review(review,task,assignments,task.get('active_seconds_allowance',900))
    analysis=[p for p in (work/'analysis').rglob('*') if p.is_file()]
    if any(p.is_symlink() for p in work.rglob('*')):raise ValueError('Symlinks cannot be returned')
    if task['kind'] in ('reference','conventional') and result['decision'] in ('approved','completed'):
        if not any(p.suffix in ('.R','.py','.ipynb') for p in analysis) or not any(p.suffix in ('.tsv','.csv','.json') for p in analysis):
            raise ValueError('A completed computational analysis requires the actual analysis script/notebook and result artifacts in analysis/')
    return {'status':'valid_return','review':result,'n_analysis_files':len(analysis)}


def bundle(work,output):
    work=Path(work);validated=validate(work);output=Path(output)
    selected={name:work/name for name in ('review.json','task.json','session.json')}
    selected.update({p.relative_to(work).as_posix():p for p in (work/'analysis').rglob('*') if p.is_file()})
    manifest={'schema_version':1,'created_at':utc_now(),'files':{n:sha256_file(p) for n,p in selected.items()},
              'task_package_hash':json.loads((work/'task.json').read_text())['package_hash']}
    with zipfile.ZipFile(output,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name,p in selected.items():archive.write(p,name)
        archive.writestr('return_manifest.json',json.dumps(manifest,indent=2))
    return {'status':'return_bundle_created','path':str(output.resolve()),'sha256':sha256_file(output),
            'next':'Send this ZIP through the agreed private channel. Nothing has been uploaded.'}


def analyze(work,runtime_path):
    """An optional reproducibility check, explicitly not an independent analysis."""
    from ai4de.runtime import load_verified_runtime
    from ai4de.tools import TaskTools
    work=Path(work).resolve();task=json.loads((work/'task.json').read_text())
    if task['kind']=='conventional':raise ValueError('Conventional comparison requires your independent workflow; do not run the supplied reference recipe first')
    if task['kind']!='reference':raise ValueError('Checkpoint/assessment roles cannot run a hidden reference fit')
    verify_files(work/'materials',task['files']);runtime=load_verified_runtime(runtime_path)
    inputs=work/'materials/input';analysis=work/'analysis'
    for name in ('counts.tsv','samples.tsv','analysis.dcf'):
        if not (inputs/name).is_file():raise ValueError('Task lacks input/'+name)
    script=analysis/'reference_rerun.R'
    if not script.exists():shutil.copyfile(ROOT/'scripts/reference_deseq2.R',script)
    logs=analysis/'reference_rerun_logs';logs.mkdir(parents=True,exist_ok=False)
    action={'action':'run_code','path':'work/reference_rerun.R',
            'args':['/input/counts.tsv','/input/samples.tsv','/input/analysis.dcf','/work/reference_rerun']}
    write_new_json(logs/'request.json',{'action':action,'container_image':runtime['container_image'],'timeout_seconds':3600})
    result=TaskTools(inputs,analysis,{**runtime,'code_timeout_seconds':3600}).dispatch(action)
    write_new_json(logs/'response.json',result)
    (logs/'stdout.txt').write_text(result.get('stdout',''));(logs/'stderr.txt').write_text(result.get('stderr',''))
    if result.get('returncode')!=0 or result.get('infrastructure_error'):
        raise RuntimeError('Reference rerun failed; preserved execution and cleanup details: '+str(logs))
    return {'status':'reference_recipe_rerun','independent_review_completed':False,
            'next':'Audit the scientific design and sources, preserve your independent analysis and explain agreement/disagreement.'}


def compare(first,second):
    def read(path):
        with Path(path).open() as stream:
            rows=list(csv.DictReader(stream,delimiter='\t'))
        if not rows or len({r['feature_id'] for r in rows})!=len(rows):raise ValueError('Missing/duplicate result feature IDs')
        return {r['feature_id']:r for r in rows}
    a,b=read(first),read(second);differences=[]
    for fid in sorted(set(a)&set(b)):
        for field in ('log2_fold_change','p_value','adjusted_p_value'):
            x,y=a[fid][field],b[fid][field]
            missing=lambda v:v in ('','NA','NaN','null')
            same=(missing(x) and missing(y)) or (not missing(x) and not missing(y) and math.isclose(float(x),float(y),rel_tol=1e-8,abs_tol=1e-10))
            if not same:differences.append({'feature_id':fid,'field':field,'first':x,'second':y})
    return {'missing_in_second':sorted(set(a)-set(b)),'extra_in_second':sorted(set(b)-set(a)),
            'n_numeric_differences':len(differences),'differences':differences,
            'interpretation':'Numerical comparison only. Different justified designs may differ; explain rather than force agreement.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor')
    p=sub.add_parser('start');p.add_argument('task');p.add_argument('--person',required=True);p.add_argument('--output',required=True)
    p=sub.add_parser('validate');p.add_argument('work')
    p=sub.add_parser('bundle');p.add_argument('work');p.add_argument('--output',required=True)
    p=sub.add_parser('analyze');p.add_argument('work');p.add_argument('--runtime',required=True)
    p=sub.add_parser('compare');p.add_argument('first');p.add_argument('second')
    p=sub.add_parser('runtime');p.add_argument('--output',default='data/runtime/analyst-001');p.add_argument('--reuse-build')
    args=parser.parse_args()
    try:
        if args.command=='doctor':result=doctor()
        elif args.command=='start':result=start(args.task,args.person,args.output)
        elif args.command=='validate':result=validate(args.work)
        elif args.command=='bundle':result=bundle(args.work,args.output)
        elif args.command=='analyze':result=analyze(args.work,args.runtime)
        elif args.command=='compare':result=compare(args.first,args.second)
        else:
            doctor()
            from ai4de.runtime import prepare_runtime
            result=prepare_runtime(args.output,execute=True,reuse_build=args.reuse_build)
        print(json.dumps(result,indent=2));return 2 if result.get('status')=='failed' else 0
    except (ValueError,OSError,KeyError,TypeError,RuntimeError) as exc:
        print(str(exc),file=sys.stderr);return 2

if __name__=='__main__':raise SystemExit(main())
