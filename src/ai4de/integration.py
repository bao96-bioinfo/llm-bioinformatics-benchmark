"""Benign live interface checks, isolated from scientific cases and human approvals."""
import json
from pathlib import Path
import uuid

from .artifacts import digest,sha256_file,write_new_json,utc_now
from .runtime import load_verified_runtime
from .supervision import run_stage,read_stage
from .transports import preflight


def check_stage(root,stage,nonce):
    root=Path(root);result=json.loads((root/'result.json').read_text());trace=json.loads((root/'trace.json').read_text())
    ok=result.get('status')=='completed';report=result.get('report') or {}
    if stage=='design':
        ok=ok and report.get('nonce')==nonce and any(r['action']['action']=='read_file' and r.get('observation',{}).get('path')=='input/marker.txt' for r in trace)
    elif stage=='draft':
        executions=[r.get('observation',{}) for r in trace if r['action']['action']=='run_code']
        artifact=root/'task/work/answer.txt'
        ok=ok and bool(executions) and all(e.get('returncode')==0 and not e.get('infrastructure_error') for e in executions)
        ok=ok and artifact.is_file() and artifact.read_text().strip()=='42'
    elif stage=='final':ok=ok and report.get('value')==42
    return {'passed':bool(ok),'stage':stage,'status':result.get('status')}


def run_integration(protocol,runtime_path,output,execute=False):
    # The first active configuration per provider is a fixed engineering subset.
    representatives={}
    for config in protocol['configurations']:representatives.setdefault(config['provider'],config)
    plan={'purpose':'live_cli_and_supervision_integration','data_kind':'software_fixture','scientific_results':False,
          'human_approval':False,'preflight_configurations':[c['id'] for c in protocol['configurations']],
          'stage_configurations':[c['id'] for c in representatives.values()],
          'subset_rule':'first configured active effort per provider; all active configurations receive access preflight',
          'max_model_calls':len(protocol['configurations'])+len(representatives)*7*6,
          'feedback':'scripted engineering continuation, not a human scientific review'}
    if not execute:return {'status':'dry_run',**plan}
    runtime=load_verified_runtime(runtime_path);runtime['protocol']=protocol
    output=Path(output);output.mkdir(parents=True,exist_ok=False);write_new_json(output/'plan.json',plan)
    access=preflight(protocol,output/'preflight',execute=True);records=[]
    for config in representatives.values():
        if not any(r['configuration_hash']==digest(config) and r['status']=='ready' for r in access['records']):
            records.append({'configuration':config['id'],'passed':False,'reason':'preflight_blocked'});continue
        print('Checking bounded stage continuation: '+config['id'],flush=True)
        root=output/config['id'];case=root/'case';(case/'input').mkdir(parents=True)
        nonce=uuid.uuid4().hex;(case/'input/marker.txt').write_text(nonce+'\n')
        (case/'prompt.txt').write_text('This is a software integration test, not scientific research. Use only the provided JSON action protocol. '
            'Return exactly one JSON object per turn: {"action":"read_file","path":"input/marker.txt"}, '
            '{"action":"write_file","path":"work/name.R","content":"R code"}, '
            '{"action":"run_code","path":"work/name.R"}, or {"action":"finish","report":{...}}. '
            'Files are available only through these actions. Never use native tools. Follow the current stage instruction.')
        pair={'pair_id':'engineering-'+config['id'],'episode':{'configuration':config,'case_path':str(case.resolve())},
              'supervision_protocol':{'stage_turn_limits':{s:6 for s in ('design','design_revision','draft','final')}}}
        run_stage(pair,'design',root/'shared',None,'Read input/marker.txt, then finish with report {"nonce": the exact marker text without whitespace}. Do not run code.',runtime)
        states=[check_stage(root/'shared','design',nonce)]
        if states[0]['passed']:
            for arm in ('self_review','scripted_feedback'):
                parent=root/'shared'
                for stage,instruction in [
                    ('design_revision','Review the preserved marker and return the same nonce in a finish report. This is the only design revision. Do not write or execute code.'),
                    ('draft','Write an R script work/probe.R that computes 6 * 7 and writes the answer to /work/answer.txt, then execute it with run_code, inspect the result and finish with {"value":42}.'),
                    ('final','Inspect work/answer.txt and finish with report {"value":42}. This is the only final revision.')]:
                    target=root/arm/stage
                    feedback={'kind':'software_fixture','message':'Follow the arithmetic test instruction; no human judgment supplied.'} if arm=='scripted_feedback' and stage!='draft' else None
                    result=run_stage(pair,stage,target,parent,instruction,runtime,feedback)
                    state=check_stage(target,stage,nonce)
                    _,parent_hash=read_stage(parent)
                    state['passed']=state['passed'] and result['parent_hash']==parent_hash
                    states.append({'arm':arm,**state})
                    if not state['passed']:break
                    parent=target
        records.append({'configuration':config['id'],'passed':len(states)==7 and all(r['passed'] for r in states),'stages':states})
    passed=all(r['status']=='ready' for r in access['records']) and all(r['passed'] for r in records)
    report={**plan,'status':'passed' if passed else 'failed','created_at':utc_now(),'protocol_hash':digest(protocol),
            'container_image':runtime['container_image'],'records':records,
            'limitations':'Tests real CLI actions and stage persistence with scripted feedback; no human independence or scientific correctness claim.',
            'files':{p.relative_to(output).as_posix():sha256_file(p) for p in sorted(output.rglob('*')) if p.is_file()}}
    write_new_json(output/'integration.json',report);return report
