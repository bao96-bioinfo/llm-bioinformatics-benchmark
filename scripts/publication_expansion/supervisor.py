"""One locked owner and saved terminal receipts; uses the unchanged episode runner."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil

from ai4de.artifacts import digest, sha256_file, utc_now
from ai4de.runtime import load_verified_runtime, validate_probe
from instruction_study.qualification import execute_once
from instruction_study.supervisor import status_snapshot, needs_finalization
from instruction_study.assessment import verify_terminal_receipts
from robustness.execution import atomic_json, bind, exclusive_lock, run_episode
from .release import ROOT, read_json, load_release, software_hashes


@contextmanager
def claim_identities(rows,output):
    if len({r['episode_id'] for r in rows})!=len(rows):raise ValueError('Duplicate episode identity')
    with exclusive_lock(ROOT/'build/publication-expansion-supervisor.lock'):
        claims=ROOT/'build/publication-expansion-identity-claims'
        for row in rows:
            bind(claims/(digest(row['episode_id'])+'.json'),dict(
                episode_id=row['episode_id'],case_hash=row['case_hash'],protocol_hash=row['protocol_hash'],
                output=str(Path(output).resolve())))
        yield


def qualify(release_path,runtime_path,output):
    release=load_release(release_path);output=Path(output)
    binding=dict(manifest_sha256=sha256_file(Path(release_path)/'manifest.json'),runtime_sha256=sha256_file(runtime_path),software=software_hashes())
    bind(output/'binding.json',binding)
    if (output/'seal.json').exists():
        seal=read_json(output/'seal.json')
        if seal['binding']!=binding:raise ValueError('Qualification binding changed')
        for name,h in seal['files'].items():
            if sha256_file(output/name)!=h:raise ValueError('Qualification evidence changed')
        return seal
    runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
    probe=output/'runtime';inputs=probe/'input';work=probe/'work';inputs.mkdir(parents=True,exist_ok=True);work.mkdir(exist_ok=True)
    for name in ('probe_runtime.py','check_runtime.R'):
        target=work/name
        if not target.exists():shutil.copyfile(ROOT/'runtime'/name,target)
        if sha256_file(target)!=sha256_file(ROOT/'runtime'/name):raise ValueError('Runtime probe changed')
    (inputs/'marker.txt').write_text('read-only runtime fixture')
    hidden=probe/'hidden-reference.txt';hidden.write_text('Must be inaccessible to the analysis container.')
    obs=execute_once(inputs,work,runtime,dict(action='run_code',path='work/probe_runtime.py',args=[str(hidden.resolve())]),probe/'execution.json')
    validate_probe(json.loads(obs['stdout']))
    access=ROOT/'data/publication-expansion/access-001/preflight.json';report=read_json(access)
    if len(report['records'])!=1 or report['records'][0]['status']!='ready' or report['records'][0]['configuration']!=release['protocol']['configurations'][0]:
        raise ValueError('Required Opus xhigh preflight missing')
    shutil.copyfile(access,output/'access.json')
    evidence={str(p.relative_to(output)):sha256_file(p) for p in output.rglob('*') if p.is_file()}
    seal=dict(status='qualified',created_at=utc_now(),binding=binding,files=evidence)
    bind(output/'seal.json',seal);return seal


def supervise(release_path,runtime_path,output,execute=False,workers=3):
    release=load_release(release_path);rows=release['schedule'];output=Path(output).resolve()
    if not execute:return status_snapshot(rows,output/'episodes')
    if not 1<=workers<=3:raise ValueError('Use one to three concurrent workers')
    with claim_identities(rows,output),exclusive_lock(output/'supervisor.lock'):
        from complete_capability_evaluation import active_writers,active_containers
        if active_writers([output],exclude=[os.getpid()]) or active_containers([output]):raise RuntimeError('An existing writer or container owns this run')
        seal=qualify(release_path,runtime_path,output/'qualification')
        binding=dict(release=str(release['root']),manifest_sha256=sha256_file(release['root']/'manifest.json'),
            runtime_sha256=sha256_file(runtime_path),software=software_hashes(),seal_sha256=sha256_file(output/'qualification/seal.json'))
        bind(output/'binding.json',binding)
        runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
        def status(**extra):
            s=dict(status_snapshot(rows,output/'episodes'),pid=os.getpid(),**extra);atomic_json(output/'status.json',s);return s
        identities=sorted(r['episode_id'] for r in rows)
        if (output/'completion.json').exists():
            c=read_json(output/'completion.json')
            if c['binding']!=binding or c['identities']!=identities:raise ValueError('Completion binding changed')
            verify_terminal_receipts(output,rows,c['terminal_receipts'])
            s=status(stage='finished',active=[],blockers=[])
            if not s['all_terminal']:raise ValueError('Unfinished completion receipt')
            return s
        pending=[r for r in rows if needs_finalization(output/'episodes'/r['episode_id'])];errors=[]
        def perform(row):
            with exclusive_lock(output/'episode-locks'/(row['episode_id']+'.lock')):
                if software_hashes()!=binding['software']:raise ValueError('Execution software changed')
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
                for f in done:
                    row=active.pop(f)
                    try:
                        result=f.result()
                        if result['status']=='uncertain_tool_execution':errors.append(dict(episode_id=row['episode_id'],error=result))
                    except Exception as exc:errors.append(dict(episode_id=row['episode_id'],error=type(exc).__name__,message=str(exc)))
        s=status(stage='stopped' if (output/'STOP').exists() else ('held' if errors else 'finished'),active=[],blockers=errors)
        if s['all_terminal'] and not errors:
            receipts={str(p.relative_to(output)):sha256_file(p) for row in rows for p in
                [output/'episodes'/row['episode_id']/n for n in ('result.json','strict.json','finalization.json','trace.json','transcript.json')]}
            bind(output/'completion.json',dict(status='complete_terminal_outcomes',binding=binding,identities=identities,
                terminal_receipts=receipts,counts={k:v for k,v in s.items() if k not in ('updated_at','pid')}))
        return s
