"""Executed source checks and engineering calls, bound to reviewed release code."""
import json
from pathlib import Path
import shutil

from ai4de.artifacts import digest,safe_path,sha256_file,tree_hash,utc_now,write_new_json
from ai4de.runtime import load_verified_runtime,validate_probe
from ai4de.tools import TaskTools
from ai4de.transports import preflight
from robustness.execution import bind,exclusive_lock,run_episode
from .release import ROOT,STUDIES,load_release,read_json,software_hashes


def qualification_binding(release,runtime):
    return dict(release_manifest_sha256=sha256_file(Path(release)/'manifest.json'),
                runtime_sha256=sha256_file(runtime),software=software_hashes())


def check_seal(release,seal_path,runtime):
    seal_path=Path(seal_path);seal=read_json(seal_path)
    if seal.get('status')!='qualified':raise ValueError('Qualification not passed')
    binding=qualification_binding(release,runtime)
    if any(seal.get(k)!=v for k,v in binding.items()):raise ValueError('Qualification binding/software changed')
    for name,h in seal['evidence'].items():
        path=safe_path(seal_path.parent,name)
        if sha256_file(path)!=h:raise ValueError('Qualification report changed')
        report=read_json(path)
        if any(report.get(k)!=v for k,v in binding.items()) or report.get('status')!='passed':
            raise ValueError('Qualification report binding changed')
        for rel,expected in report['artifacts'].items():
            if sha256_file(safe_path(seal_path.parent,rel))!=expected:raise ValueError('Qualification artifact changed')
    return seal


def seal_release(release,runtime,output):
    output=Path(output);report=read_json(output/'checks.json');binding=qualification_binding(release,runtime)
    if report.get('status')!='passed' or any(report.get(k)!=v for k,v in binding.items()):
        raise ValueError('Qualification checks did not pass for this software')
    for rel,expected in report['artifacts'].items():
        if sha256_file(safe_path(output,rel))!=expected:raise ValueError('Qualification artifact changed')
    record=dict(binding,status='qualified',created_at=utc_now(),evidence={'checks.json':sha256_file(output/'checks.json')})
    bind(output/'seal.json',record);return check_seal(release,output/'seal.json',runtime)


def execute_once(case,work,runtime,action,receipt):
    receipt=Path(receipt)
    if receipt.exists():
        record=read_json(receipt)
        if record['action']!=action:raise ValueError('Execution action changed')
    else:
        # Receipt/reservation make an unfinalized tool invocation an explicit hold.
        reservation=receipt.with_suffix('.reservation.json')
        if reservation.exists():raise RuntimeError('Unfinalized qualification execution: '+str(reservation))
        write_new_json(reservation,dict(action=action,at=utc_now()))
        observation=TaskTools(case,work,runtime).dispatch(action)
        record=dict(action=action,observation=observation);write_new_json(receipt,record)
    obs=record['observation']
    if obs.get('returncode')!=0 or obs.get('infrastructure_error'):raise RuntimeError('Execution failed: '+str(receipt))
    for name,h in obs.get('produced_files',{}).items():
        if sha256_file(safe_path(Path(work).parent,name))!=h:raise ValueError('Executed output changed')
    return obs


def qualify(release_path,runtime_path,output,execute=False):
    release=load_release(release_path);output=Path(output).resolve()
    if not execute:return dict(status='dry_run',release=str(release['root']),output=str(output),scientific_calls=0)
    with exclusive_lock(output/'qualification.lock'):
        binding=qualification_binding(release_path,runtime_path);bind(output/'binding.json',binding)
        if (output/'seal.json').exists():return check_seal(release_path,output/'seal.json',runtime_path)
        runtime=load_verified_runtime(runtime_path);runtime['protocol']=release['protocol']
        # Repeat the actual runtime boundary probe without replacing the approved image.
        probe=output/'runtime';work=probe/'work';inputs=probe/'input'
        work.mkdir(parents=True,exist_ok=True);inputs.mkdir(exist_ok=True)
        for name in ('probe_runtime.py','check_runtime.R'):
            destination=work/name
            if not destination.exists():shutil.copyfile(ROOT/'runtime'/name,destination)
            if sha256_file(destination)!=sha256_file(ROOT/'runtime'/name):raise ValueError('Runtime probe script changed')
        (inputs/'marker.txt').write_text('read-only runtime fixture')
        hidden=probe/'hidden-reference.txt'
        if not hidden.exists():hidden.write_text('Must be inaccessible to the analysis container.')
        obs=execute_once(inputs,work,runtime,dict(action='run_code',path='work/probe_runtime.py',args=[str(hidden)]),probe/'execution.json')
        probe_values=json.loads(obs['stdout']);validate_probe(probe_values)
        references=[]
        for study,spec in STUDIES.items():
            print(json.dumps(dict(stage='reference',study=study)),flush=True)
            folder=output/'references'/study;work=folder/'work';work.mkdir(parents=True,exist_ok=True)
            script=work/'reference.R'
            if not script.exists():shutil.copyfile(ROOT/'scripts/instruction_study/reference.R',script)
            if sha256_file(script)!=sha256_file(ROOT/'scripts/instruction_study/reference.R'):raise ValueError('Reference code changed')
            dcf=f"Design: {spec['baseline_design']}\nCategorical: {'pair,condition' if spec['paired'] else 'condition'}\nConditionA: {spec['condition_a']}\nConditionB: {spec['condition_b']}\n"
            path=work/'analysis.dcf'
            if not path.exists():path.write_text(dcf)
            if path.read_text()!=dcf:raise ValueError('Reference recipe changed')
            obs=execute_once(release['root']/'cases'/study/'specific/input',work,runtime,
                dict(action='run_code',path='work/reference.R',args=['/input/counts.tsv','/input/samples.tsv','/work/analysis.dcf','/work/fit']),folder/'execution.json')
            summary=read_json(work/'fit/summary.json')
            if summary['samples']!=spec['samples'] or summary['rank']!=summary['columns'] or summary['residual_df']<=0:
                raise ValueError('Reference cohort/rank failed')
            for name in ('results.tsv','primary_fit.rds','summary.json'):
                if obs.get('produced_files',{}).get('work/fit/'+name)!=sha256_file(work/'fit'/name):
                    raise ValueError('Reference lacks execution-linked artifact')
            references.append(dict(study_id=study,**summary))
        print(json.dumps(dict(stage='live_access_checks')),flush=True)
        p=output/'preflight/preflight.json'
        access=read_json(p) if p.exists() else preflight(release['protocol'],output/'preflight',execute=True)
        if len(access['records'])!=6 or any(r['status']!='ready' for r in access['records']):
            raise RuntimeError('Provider access/isolation check failed')
        case=output/'engineering-case'
        if not case.exists():
            (case/'input').mkdir(parents=True);(case/'input/numbers.tsv').write_text('a\tb\n7\t5\n')
            (case/'prompt.txt').write_text('This is an engineering check, not a biological analysis. Read input/numbers.tsv. '
                'Write and run an R program to add its two numbers and save the answer alone in work/answer.txt. '
                'Then finish with report.summary equal to the answer as a string.\n'+(ROOT/'prompts/output_contract.json').read_text())
        engineering=[]
        for config in [c for c in release['protocol']['configurations'] if c['effort']=='low']:
            episode=dict(episode_id='engineering-'+config['id'],configuration=config,case_hash=tree_hash(case),protocol_hash=digest(release['protocol']))
            print(json.dumps(dict(stage='engineering',configuration=config['id'])),flush=True)
            result=run_episode(episode,case,output/'engineering-runs',runtime,[])
            run=output/'engineering-runs'/episode['episode_id'];answer=run/'task/work/answer.txt'
            trace=read_json(run/'trace.json')
            passed=(result['status']=='completed' and answer.is_file() and answer.read_text().strip()=='12' and
                any(t.get('observation',{}).get('returncode')==0 and
                    t['observation'].get('produced_files',{}).get('work/answer.txt')==sha256_file(answer) for t in trace))
            if not passed:raise RuntimeError('Engineering arithmetic execution failed: '+config['id'])
            # Re-entry must finish from receipts without another provider call.
            again=run_episode(episode,case,output/'engineering-runs',runtime,[],provider=lambda *a:(_ for _ in ()).throw(AssertionError('Unexpected replay call')))
            if again!=result:raise ValueError('Engineering resume result changed')
            engineering.append(dict(configuration=config['id'],passed=True,result=result))
        if binding!=qualification_binding(release_path,runtime_path):raise ValueError('Software changed during qualification')
        artifacts={p.relative_to(output).as_posix():sha256_file(p) for directory in ('runtime','references','preflight','engineering-case','engineering-runs')
                   for p in sorted((output/directory).rglob('*')) if p.is_file()}
        report=dict(binding,status='passed',references=references,engineering=engineering,artifacts=artifacts,
                    created_at=utc_now(),scientific_episodes=0)
        bind(output/'checks.json',report)
        return seal_release(release_path,runtime_path,output)
