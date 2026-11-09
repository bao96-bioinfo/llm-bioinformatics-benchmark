"""Single owner, immutable episode identities and bounded receipt-based resume."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from contextlib import contextmanager
import os
from pathlib import Path

from ai4de.artifacts import digest,sha256_file,utc_now
from ai4de.runtime import load_verified_runtime
from robustness.execution import atomic_json,bind,exclusive_lock,run_episode
from .release import ROOT,read_json,load_release
from .qualification import check_seal

TERMINAL={'completed','format_failure','turn_limit','interrupted','infrastructure_failure'}


def needs_finalization(root):
    return not all((Path(root)/name).is_file() for name in
        ('result.json','strict.json','transcript.json','trace.json','finalization.json'))


@contextmanager
def claim_schedule(rows,output):
    identities=sorted(r['episode_id'] for r in rows)
    if len(set(identities))!=len(identities):raise ValueError('Duplicate scheduled identity')
    claims=ROOT/'build/instruction-study-schedule-claims';key=digest(identities)
    with exclusive_lock(ROOT/'build/instruction-study-supervisor.lock'),exclusive_lock(claims/(key+'.lock')):
        bind(claims/(key+'.json'),dict(identities=identities,output=str(Path(output).resolve())))
        yield


def status_snapshot(rows,episodes):
    episodes=Path(episodes);counts=Counter();strict=Counter();rounds=Counter();recovered=0;partial=0
    expected={r['episode_id'] for r in rows}
    if episodes.exists() and {p.name for p in episodes.iterdir() if p.is_dir()}-expected:
        raise ValueError('Unexpected episode identity in output')
    for row in rows:
        root=episodes/row['episode_id'];path=root/'result.json'
        if not path.exists():counts['remaining']+=1;continue
        result=read_json(path)
        if any(result.get(k)!=row[k] for k in ('episode_id','case_hash','protocol_hash')):
            raise ValueError('Result identity mismatch')
        if result['status'] not in TERMINAL:raise ValueError('Unknown terminal status')
        counts[result['status']]+=1;rounds[str(result.get('format_rounds',0))]+=1
        partial+=needs_finalization(root)
        if (root/'strict.json').is_file():
            first=read_json(root/'strict.json')
            if any(first.get(k)!=row[k] for k in ('episode_id','case_hash','protocol_hash')):
                raise ValueError('Strict result identity mismatch')
            strict[first['status']]+=1
            recovered+=result['status']=='completed' and first['status']=='format_failure'
    return dict(updated_at=utc_now(),scheduled=len(rows),terminal=len(rows)-counts['remaining'],
        completed=counts['completed'],strict_completed=strict['completed'],recovered=recovered,
        strict_format_failures=strict['format_failure'],format_failures=counts['format_failure'],
        turn_limits=counts['turn_limit'],interruptions=counts['interrupted']+counts['infrastructure_failure'],
        remaining=counts['remaining'],rounds_used=dict(rounds),finalization_pending=partial,
        all_terminal=counts['remaining']==0 and partial==0,
        all_episodes_returned_reports=counts['completed']==len(rows) and partial==0,
        completion_scope='Accepted finish actions; executable analyses and numerical correctness are assessed separately.')


def supervise(release_path,runtime_path,qualification,output,execute=False,workers=3):
    release=load_release(release_path);rows=release['schedule'];output=Path(output).resolve()
    if not execute:return status_snapshot(rows,output/'episodes')
    if not 1<=workers<=6:raise ValueError('Workers must be between one and six')
    seal_path=Path(qualification)/'seal.json'
    with claim_schedule(rows,output),exclusive_lock(output/'supervisor.lock'):
        from complete_capability_evaluation import active_writers,active_containers
        writers=active_writers([output],exclude=[os.getpid()]);containers=active_containers([output])
        if writers or containers:raise RuntimeError('Existing writer/container prevents safe resume: '+str(writers or containers))
        check_seal(release_path,seal_path,runtime_path)
        binding=dict(release=str(release['root']),manifest_sha256=sha256_file(release['root']/'manifest.json'),
            seal_path=str(seal_path.resolve()),seal_sha256=sha256_file(seal_path),runtime_sha256=sha256_file(runtime_path))
        bind(output/'binding.json',binding)
        runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
        def status(**extra):
            value=dict(status_snapshot(rows,output/'episodes'),pid=os.getpid(),**extra)
            atomic_json(output/'status.json',value);return value
        if (output/'completion.json').exists():
            previous=read_json(output/'completion.json')
            if previous['identities']!=sorted(r['episode_id'] for r in rows) or previous['binding']!=binding:
                raise ValueError('Completion identity/binding differs')
            for name,h in previous['terminal_receipts'].items():
                if sha256_file(output/name)!=h:raise ValueError('Terminal receipt changed')
            s=status(stage='finished',active=[],blockers=[])
            if not s['all_terminal']:raise ValueError('Completion receipt exists with unfinished cases')
            return s
        pending=[r for r in rows if needs_finalization(output/'episodes'/r['episode_id'])]
        errors=[]
        def perform(row):
            with exclusive_lock(output/'episode-locks'/(row['episode_id']+'.lock')):
                check_seal(release_path,seal_path,runtime_path)
                return run_episode(row,release['root']/row['case_path'],output/'episodes',runtime,[])
        with ThreadPoolExecutor(max_workers=workers) as pool:
            active={};iterator=iter(pending)
            while True:
                stopped=(output/'STOP').exists()
                while not stopped and len(active)<workers:
                    row=next(iterator,None)
                    if row is None:break
                    active[pool.submit(perform,row)]=row
                status(stage='stopping' if stopped else 'analyses',active=[r['episode_id'] for r in active.values()],blockers=errors)
                if not active:break
                done,_=wait(active,timeout=20,return_when=FIRST_COMPLETED)
                for future in done:
                    row=active.pop(future)
                    try:
                        result=future.result()
                        if result['status']=='uncertain_tool_execution':errors.append(dict(episode_id=row['episode_id'],error=result))
                    except Exception as exc:
                        errors.append(dict(episode_id=row['episode_id'],error=type(exc).__name__,message=str(exc)))
        s=status(stage='stopped' if (output/'STOP').exists() else ('held' if errors else 'finished'),active=[],blockers=errors)
        if s['all_terminal'] and not errors:
            receipts={str(p.relative_to(output)):sha256_file(p) for r in rows
                      for p in [output/'episodes'/r['episode_id']/n for n in ('result.json','strict.json','finalization.json','trace.json','transcript.json')]}
            bind(output/'completion.json',dict(status='complete_terminal_outcomes',binding=binding,
                identities=sorted(r['episode_id'] for r in rows),terminal_receipts=receipts,
                counts={k:v for k,v in s.items() if k not in ('updated_at','pid')}))
        return s
