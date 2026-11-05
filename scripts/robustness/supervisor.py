"""One locked coordinator; immutable prefixes before any scientific analysis."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import json
import os
from pathlib import Path
import time
import uuid

from ai4de.artifacts import digest,sha256_file,utc_now,write_new_json
from ai4de.runtime import load_verified_runtime
from ai4de.transports import preflight
from .execution import atomic_json,bind,ensure_history,exclusive_lock,run_episode
from .release import ROOT,read_json,load_schedule,software_hashes

TERMINAL={'completed','format_failure','turn_limit','interrupted','infrastructure_failure','history_interrupted'}


def status_snapshot(schedule,episodes):
    episodes=Path(episodes);counts=Counter();strict=Counter();recovered=0;rounds=Counter()
    for row in schedule:
        root=episodes/row['episode_id'];path=root/'result.json'
        if path.exists():
            result=read_json(path)
            if result['episode_id']!=row['episode_id']:raise ValueError('Result identity mismatch')
            if result['status'] not in TERMINAL:raise ValueError('Unknown terminal status')
            counts[result['status']]+=1;rounds[str(result.get('format_rounds',0))]+=1
            if (root/'strict.json').exists():
                first=read_json(root/'strict.json');strict[first['status']]+=1
                recovered+=result['status']=='completed' and first['status']=='format_failure'
        else:counts['remaining']+=1
    return dict(updated_at=utc_now(),scheduled=len(schedule),completed=counts['completed'],
        recovered=recovered,strict_completed=strict['completed'],strict_format_failures=strict['format_failure'],
        format_failures=counts['format_failure'],turn_limits=counts['turn_limit'],
        interruptions=counts['interrupted']+counts['infrastructure_failure']+counts['history_interrupted'],
        remaining=counts['remaining'],terminal=len(schedule)-counts['remaining'],rounds_used=dict(rounds),
        all_terminal=counts['remaining']==0,all_analyses_completed=counts['completed']==len(schedule))


def check_seal(release,seal_path,runtime_path):
    seal=read_json(seal_path)
    if seal['status']!='qualified':raise ValueError('Engineering qualification has not passed')
    if seal['release_manifest_sha256']!=sha256_file(release['root']/'manifest.json'):raise ValueError('Seal release changed')
    if seal['runtime_sha256']!=sha256_file(runtime_path):raise ValueError('Seal runtime changed')
    if seal['software']!=software_hashes():raise ValueError('Reviewed scientific software changed')
    for name,expected in seal['evidence'].items():
        if sha256_file(Path(seal_path).parent/name)!=expected:raise ValueError('Qualification evidence changed')
    return seal


def supervise(release_path,schedule_path,runtime_path,seal_path,output,execute=False,workers=3):
    release,block=load_schedule(release_path,schedule_path);rows=block['episodes'];output=Path(output).resolve()
    if not execute:return status_snapshot(rows,output/'episodes')
    if not 1<=workers<=6:raise ValueError('Workers must be between one and six')
    if release['manifest']['data_kind']!='observed_study':raise ValueError('Engineering fixture cannot enter scientific run')
    with exclusive_lock(output/'supervisor.lock'):
        # An orphaned provider/container must finish before a new coordinator resumes.
        from complete_capability_evaluation import active_writers,active_containers
        writers=active_writers([output],exclude=[os.getpid()]);containers=active_containers([output])
        if writers or containers:raise RuntimeError('Existing writer/container prevents safe resume: '+str(writers or containers))
        seal=check_seal(release,seal_path,runtime_path)
        binding=dict(release=str(release['root']),schedule_sha256=sha256_file(schedule_path),
                     seal_path=str(Path(seal_path).resolve()),seal_sha256=sha256_file(seal_path),runtime_sha256=sha256_file(runtime_path))
        bind(output/'binding.json',binding)
        runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
        protocol=release['protocol'];templates=read_json(release['root']/'templates.json')
        def status(**extra):
            value=dict(status_snapshot(rows,output/'episodes'),pid=os.getpid(),**extra)
            atomic_json(output/'status.json',value);return value
        if (output/'completion.json').exists():
            previous=read_json(output/'completion.json')
            if previous['identities']!=sorted(r['episode_id'] for r in rows) or previous['binding']!=binding:
                raise ValueError('Completion receipt identity mismatch')
            return status(stage='finished',active=[])
        status(stage='preflight',active=[])
        for attempt in range(protocol['max_failed_readiness']):
            check=preflight(protocol,output/'preflights'/uuid.uuid4().hex,execute=True)
            if all(r['status']=='ready' for r in check['records']):break
            status(stage='readiness_blocked',failed_readiness=attempt+1,active=[])
            if attempt+1==protocol['max_failed_readiness']:return status(stage='readiness_exhausted',active=[])
            time.sleep(30)
        history_manifest={}
        for config in protocol['configurations']:
            for kind,question in templates['histories'].items():
                status(stage='histories',active=[config['id']+'/'+kind])
                record=ensure_history(config,block['repeat'],kind,question,output/'histories',protocol)
                history_manifest[config['id']+'/'+kind]=record
        # Hash every actual prefix before any downstream analysis call.
        bind(output/'history-manifest.json',history_manifest)
        history_hash=digest(history_manifest)
        prefix_by_episode={row['episode_id']:(history_manifest[row['config_id']+'/'+row['history_kind']]['messages']
                                              if row['history_kind'] else []) for row in rows}
        bind(output/'episode-inputs.json',{row['episode_id']:dict(case_hash=row['case_hash'],
            prefix_hash=digest(prefix_by_episode[row['episode_id']]),history_manifest_hash=history_hash) for row in rows})
        pending=[row for row in rows if not (output/'episodes'/row['episode_id']/'result.json').exists()]
        failures=[]
        def perform(row):
            # Validate all frozen source files before each episode, including resume.
            check_seal(release,seal_path,runtime_path)
            prefix=prefix_by_episode[row['episode_id']]
            if prefix is None:
                result=dict(episode_id=row['episode_id'],case_hash=row['case_hash'],protocol_hash=row['protocol_hash'],
                            status='history_interrupted',format_rounds=0,report=None)
                write_new_json(output/'episodes'/row['episode_id']/'result.json',result)
                return result
            return run_episode(row,release['root']/row['case_path'],output/'episodes',runtime,prefix)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            active={};iterator=iter(pending)
            while True:
                while len(active)<workers:
                    row=next(iterator,None)
                    if row is None:break
                    active[pool.submit(perform,row)]=row
                if not active:break
                status(stage='analyses',active=[r['episode_id'] for r in active.values()],blockers=failures)
                done,_=wait(active,timeout=20,return_when=FIRST_COMPLETED)
                for future in done:
                    row=active.pop(future)
                    try:
                        result=future.result()
                        if result['status']=='uncertain_tool_execution':failures.append(dict(episode_id=row['episode_id'],error=result))
                    except Exception as exc:
                        failures.append(dict(episode_id=row['episode_id'],error=type(exc).__name__,message=str(exc)))
        value=status(stage='finished' if not failures else 'held',active=[],blockers=failures)
        if value['all_terminal']:
            bind(output/'completion.json',dict(status='complete_terminal_outcomes',binding=binding,
                identities=sorted(r['episode_id'] for r in rows),counts={k:v for k,v in value.items() if k!='updated_at'}))
        return value
