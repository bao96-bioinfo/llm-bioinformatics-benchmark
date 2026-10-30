#!/usr/bin/env python3
"""Run at most five format-only continuations per failed case; preserve baseline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file, tree_hash, utc_now, write_new_json
from ai4de.capability_release import load_release
from ai4de.capability_scoring import score_capability_episode
from ai4de.capability_analysis import summarize_capability
from ai4de.capability_plotting import plot_capability_overview
from ai4de.runner import validate_launch
from ai4de.runtime import load_verified_runtime
from ai4de.scoring import EXECUTION_HOLDS
from ai4de.transports import preflight
from complete_capability_evaluation import (active_containers, active_writers,
    exclusive_lock, log_event, validate_original_binding, write_status)
from format_recovery import (AMENDMENT_ID, FORMAT_MESSAGE, MAX_ROUNDS,
    continue_episode, inspect_chain, read_json, reserve_round)

SELECTION_RULE = ('Original completed outcomes unchanged; first completed format-assisted '
                  'continuation, otherwise last round; at most five rounds; never select by score.')


def load_baseline(release, selection):
    rows = read_json(selection)['episodes']
    ids = [r['episode_id'] for r in rows]
    schedule = release['schedule']
    if len(ids)!=len(set(ids)) or set(ids)!={e['episode_id'] for e in schedule}:
        raise ValueError('Baseline identities differ from the full schedule or contain duplicates')
    by_id = {r['episode_id']:r for r in rows}
    for episode in schedule:
        record = by_id[episode['episode_id']]
        if record.get('order') != episode['order'] or record.get('status') not in ('completed','format_failure','turn_limit'):
            raise ValueError('Baseline selection is not a complete ordered terminal schedule')
    return by_id


def progress_counts(jobs):
    counts = Counter(j['selected']['status'] for j in jobs)
    return {'n_scheduled':len(jobs), 'n_completed':counts['completed'],
            'n_format_failure':counts['format_failure'], 'n_turn_limit':counts['turn_limit'],
            'n_unresolved':sum(counts[s] for s in EXECUTION_HOLDS),
            'n_terminal_outcomes':sum(counts[s] for s in ('completed','format_failure','turn_limit')),
            'n_remaining':sum(j['eligible'] for j in jobs),
            'n_recovered':sum(j['rounds_used']>0 and j['selected']['status']=='completed' for j in jobs),
            'n_budget_exhausted':sum(j['rounds_used']==MAX_ROUNDS and j['selected']['status']!='completed' for j in jobs),
            'n_action_budget_exhausted':sum(j.get('action_budget_exhausted',False) for j in jobs),
            'n_rounds':sum(j['rounds_used'] for j in jobs),
            'rounds_per_case':dict(Counter(str(j['rounds_used']) for j in jobs)),
            'statuses':dict(counts)}


def binding(args):
    return {'amendment_id':AMENDMENT_ID, 'selection_rule':SELECTION_RULE,
            'max_rounds':MAX_ROUNDS, 'format_message':FORMAT_MESSAGE,
            'original_binding':validate_original_binding(args),
            'baseline_selection':str(args.baseline),
            'baseline_selection_sha256':sha256_file(args.baseline),
            'initial_source_trees':{r['episode_id']:tree_hash(r['path'])
                                    for r in read_json(args.baseline)['episodes'] if r['status']=='format_failure'},
            'output':str(args.output), 'retry_seconds':args.retry_seconds,
            'software':{name:sha256_file(ROOT/'scripts'/name) for name in
                        ('format_recovery.py','recover_capability_formats.py','complete_capability_evaluation.py')}}


def verify_binding(args, expected):
    if binding(args)!=expected:
        raise ValueError('Recovery policy, runtime, baseline or implementation changed')
    return load_release(args.batch)  # Includes frozen scientific source hashes, also after preflight.


def export_results(release, baseline, recovery, output, jobs):
    ids = [j['episode_id'] for j in jobs]
    scheduled_ids = {e['episode_id'] for e in release['schedule']}
    if len(ids)!=len(set(ids)) or set(ids)!=scheduled_ids or set(baseline)!=scheduled_ids:
        raise ValueError('Export identities differ from the full schedule or contain duplicates')
    counts = progress_counts(jobs)
    if counts['n_remaining']:
        raise ValueError('Recovery still has eligible cases')
    if Path(output).exists():
        raise FileExistsError('Assisted results already exist; no overwrite allowed')
    staging = Path(output).parent/f'.{Path(output).name}-partial-{uuid.uuid4().hex}'
    staging.mkdir(parents=True)
    selected = {j['episode_id']:j for j in jobs}
    selection = [{'episode_id':j['episode_id'],'order':j['order'],**j['selected'],
                  'rounds_used':j['rounds_used'],'format_assisted':j['rounds_used']>0,
                  'action_budget_exhausted':j.get('action_budget_exhausted',False),
                  'attempts':j['attempts']} for j in jobs]
    write_new_json(staging/'selection.json',{'selection_rule':SELECTION_RULE,'episodes':selection})
    for label in ('strict','assisted'):
        scores = []
        for episode in release['schedule']:
            record = baseline[episode['episode_id']] if label=='strict' else selected[episode['episode_id']]['selected']
            scores.append(score_capability_episode(record['path'],episode['case_path'],scheduled_episode=episode))
        summary = summarize_capability(release['schedule'],scores)
        write_new_json(staging/label/'scores.json',scores)
        write_new_json(staging/label/'summary.json',summary)
        plot_capability_overview(summary,staging/label/'figures')
        plot_capability_overview(summary,staging/label/'worked_example',cohort='worked_example')
    provenance = {'created_at':utc_now(), 'amendment_id':AMENDMENT_ID,
                  'selection_rule':SELECTION_RULE,'policy_sha256':sha256_file(Path(recovery)/'policy.json'),
                  'all_analyses_completed':counts['n_completed']==len(jobs),**counts}
    write_new_json(staging/'completion.json',{'status':'finished_format_recovery',**provenance})
    write_new_json(staging/'provenance.json',provenance)
    if Path(output).exists():
        raise FileExistsError('Output appeared during export; preserve both artifacts')
    staging.rename(output)
    return provenance


def recover(args):
    release = load_release(args.batch)
    baseline = load_baseline(release,args.baseline)
    expected = binding(args)
    for eid,source_hash in expected['initial_source_trees'].items():
        baseline[eid] = {**baseline[eid],'tree_sha256':source_hash}
    policy_path = args.recovery/'policy.json'
    if not args.execute:
        policy_hash = sha256_file(policy_path) if policy_path.exists() else None
        jobs = [inspect_chain(e,baseline[e['episode_id']],args.recovery,policy_hash,release['protocol']['max_turns']) for e in release['schedule']]
        return {'mode':'dry_run_no_model_calls',**progress_counts(jobs)}
    args.recovery.mkdir(parents=True,exist_ok=True)
    with exclusive_lock(args.primary/'.completion.lock'):
        try:
            if policy_path.exists():
                if read_json(policy_path)!=expected:
                    raise ValueError('Recovery policy changed; do not resume with altered controls')
            else:
                write_new_json(policy_path,expected)
            policy_hash = sha256_file(policy_path)
            if (args.output/'completion.json').exists():
                jobs = [inspect_chain(e,baseline[e['episode_id']],args.recovery,policy_hash,release['protocol']['max_turns']) for e in release['schedule']]
                counts = progress_counts(jobs)
                receipt = read_json(args.output/'completion.json')
                if (counts['n_remaining'] or receipt.get('status')!='finished_format_recovery'
                    or receipt.get('policy_sha256')!=policy_hash
                    or any(receipt.get(k)!=v for k,v in counts.items())):
                    raise ValueError('Saved completion receipt does not match verified outcomes')
                saved = read_json(args.output/'selection.json')['episodes']
                if (len(saved)!=len(jobs) or any(r.get('episode_id')!=j['episode_id']
                    or any(r.get(k)!=v for k,v in j['selected'].items()) for r,j in zip(saved,jobs))):
                    raise ValueError('Saved completion selection differs from verified outcomes')
                return receipt
            access = None
            access_failures = 0
            while True:
                roots = [args.primary,ROOT/'runs/capability/recovery-001',args.recovery]
                writers = active_writers(roots) or active_containers(roots)
                if writers:
                    write_status(args.recovery,'waiting_for_existing_worker',workers=writers)
                    time.sleep(args.retry_seconds)
                    access = None
                    continue
                release = verify_binding(args,expected)
                jobs = [inspect_chain(e,baseline[e['episode_id']],args.recovery,policy_hash,release['protocol']['max_turns']) for e in release['schedule']]
                counts = progress_counts(jobs)
                pending = sorted((j for j in jobs if j['eligible']),key=lambda j:(j['rounds_used'],j['order']))
                write_status(args.recovery,'running',**counts)
                if not pending:
                    result = export_results(release,baseline,args.recovery,args.output,jobs)
                    write_status(args.recovery,'finished_format_recovery',**result)
                    log_event(args.recovery,'finished_format_recovery',**result)
                    return result
                if shutil.disk_usage(args.recovery).free < 2*1024**3:
                    raise RuntimeError('Less than 2 GiB free; preserve evidence and free space before resuming')
                job = pending[0]
                episode = next(e for e in release['schedule'] if e['episode_id']==job['episode_id'])
                provider = episode['configuration']['provider']
                if access is None or access['provider']!=provider:
                    report = preflight(release['protocol'],args.recovery/'preflights'/uuid.uuid4().hex,
                                       execute=True,provider=provider)
                    if not report['records'] or not all(r['status']=='ready' for r in report['records']):
                        access_failures += 1
                        write_status(args.recovery,'waiting_for_access',access_failures=access_failures,**counts)
                        if access_failures>=20:
                            raise RuntimeError('Access check ceiling reached; no analysis round reserved')
                        time.sleep(args.retry_seconds)
                        continue
                    access = {'provider':provider,'report':report}
                    access_failures = 0
                verify_binding(args,expected)
                runtime = load_verified_runtime(args.runtime)
                runtime.update(protocol=release['protocol'],preflight=access['report'])
                validate_launch(episode,episode['case_path'],runtime)
                if active_writers(roots) or active_containers(roots):
                    continue
                job = inspect_chain(episode,baseline[episode['episode_id']],args.recovery,policy_hash,release['protocol']['max_turns'])
                destination = reserve_round(job,args.recovery,policy_hash)
                write_status(args.recovery,'running_episode',episode_id=episode['episode_id'],
                             configuration=episode['configuration']['id'],current_round=job['rounds_used']+1,**counts)
                log_event(args.recovery,'round_start',episode_id=episode['episode_id'],
                          round=job['rounds_used']+1,source=job['source'],destination=str(destination))
                result = continue_episode(episode,Path(job['source']),destination,runtime,
                                          {'id':AMENDMENT_ID,'policy_sha256':policy_hash})
                inspect_chain(episode,baseline[episode['episode_id']],args.recovery,policy_hash,release['protocol']['max_turns'])
                log_event(args.recovery,'round_end',episode_id=episode['episode_id'],
                          round=job['rounds_used']+1,status=result['status'])
                if result['status'] in EXECUTION_HOLDS:
                    access = None
                    time.sleep(args.retry_seconds)
        except Exception as exc:
            write_status(args.recovery,'needs_attention',error=type(exc).__name__,message=str(exc))
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch',type=Path,default=ROOT/'data/capability/release-001')
    parser.add_argument('--runtime',type=Path,default=ROOT/'data/runtime/evaluation-001/runtime.json')
    parser.add_argument('--primary',type=Path,default=ROOT/'runs/capability/primary-001')
    parser.add_argument('--baseline',type=Path,default=ROOT/'results/capability/complete-001/selection.json')
    parser.add_argument('--recovery',type=Path,default=ROOT/'runs/capability/format-recovery-001')
    parser.add_argument('--output',type=Path,default=ROOT/'results/capability/format-recovery-001')
    parser.add_argument('--retry-seconds',type=float,default=60)
    parser.add_argument('--execute',action='store_true')
    args = parser.parse_args(argv)
    for name in ('batch','runtime','primary','baseline','recovery','output'):
        setattr(args,name,getattr(args,name).resolve())
    if args.retry_seconds<1:
        parser.error('Retry delay must be positive')
    sources = [args.batch,args.primary,args.baseline.parent,ROOT/'runs/capability/recovery-001']
    for target in (args.recovery,args.output):
        if any(target==s or target.is_relative_to(s) or s.is_relative_to(target) for s in sources):
            parser.error('New artifacts must be separate from all baseline and release directories')
    if args.recovery==args.output or args.recovery.is_relative_to(args.output) or args.output.is_relative_to(args.recovery):
        parser.error('Run and result directories must be separate')
    try:
        print(json.dumps(recover(args),indent=2),flush=True)
        return 0
    except Exception as exc:
        print(json.dumps({'error':type(exc).__name__,'message':str(exc)}),file=sys.stderr,flush=True)
        return 2


if __name__=='__main__':raise SystemExit(main())
