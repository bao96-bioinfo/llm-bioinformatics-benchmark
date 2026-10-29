#!/usr/bin/env python3
"""Finish a frozen batch without overwriting or success-selecting its attempts.

No model calls without --execute. Terminal model failures are retained. Only
infrastructure/process interruptions receive a fresh, separately saved attempt.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import sys
import time
import uuid

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from ai4de.artifacts import sha256_file, tree_hash, utc_now, write_new_json
from ai4de.capability_release import load_release
from ai4de.capability_scoring import score_capability_episode
from ai4de.capability_analysis import summarize_capability
from ai4de.capability_plotting import plot_capability_overview
from ai4de.runner import run_episode, validate_launch
from ai4de.runtime import load_verified_runtime
from ai4de.scoring import EXECUTION_HOLDS
from ai4de.transports import preflight

TERMINAL = {'completed', 'format_failure', 'turn_limit'}
SELECTION_RULE = 'First terminal model outcome; infrastructure recovery only; original attempts preserved.'


def attempt_record(path, episode, index):
    path = Path(path)
    result_path = path/'result.json'
    if path.is_symlink():
        raise ValueError('Attempt directories cannot be symlinks')
    try:
        identity = json.loads((path/'episode.json').read_text())
    except (FileNotFoundError, json.JSONDecodeError) as exc:
        if result_path.exists():
            raise ValueError('Completed result has corrupt episode identity') from exc
        identity = episode  # Initialization interrupted; never fabricate a result.
    if identity != episode:
        raise ValueError('Attempt identity differs from the frozen schedule')
    status, result_hash = 'interrupted', None
    if result_path.exists():
        result = json.loads(result_path.read_text())
        if any(result.get(k) != episode[k] for k in ('episode_id', 'case_hash', 'protocol_hash')):
            raise ValueError('Result identity differs from the frozen schedule')
        status = result.get('status')
        if status not in TERMINAL | EXECUTION_HOLDS:
            raise ValueError('Unrecognized result status; cannot silently retry it')
        result_hash = sha256_file(result_path)
    return {'path': str(path), 'status': status, 'recovery_index': index,
            'result_sha256': result_hash}


def inspect_job(episode, primary, recovery):
    attempts = []
    original = Path(primary)/episode['episode_id']
    if original.exists():
        attempts.append(attempt_record(original, episode, 0))
    parent = Path(recovery)/'attempts'/episode['episode_id']
    for index, directory in enumerate(sorted(parent.iterdir()) if parent.exists() else [], 1):
        if directory.name != f'{index:04d}' or not directory.is_dir() or directory.is_symlink():
            raise ValueError('Non-contiguous or invalid recovery attempt directory')
        receipt = json.loads((directory/'attempt.json').read_text())
        if receipt.get('episode_id') != episode['episode_id'] or receipt.get('recovery_index') != index:
            raise ValueError('Recovery receipt identity differs from schedule')
        previous = receipt.get('previous_attempts', [])
        if [p['path'] for p in previous] != [a['path'] for a in attempts]:
            raise ValueError('Recovery receipt omits or reorders previous attempts')
        for record in previous:
            if tree_hash(record['path']) != record['tree_sha256']:
                raise ValueError('Previous attempt changed after recovery reservation')
        attempts.append(attempt_record(directory/episode['episode_id'], episode, index))
    selected = next((a for a in attempts if a['status'] in TERMINAL), None)
    return {'episode_id': episode['episode_id'], 'order': episode['order'],
            'attempts': attempts, 'selected': selected}


def reserve_recovery(job, recovery, maximum):
    if job['selected'] is not None:
        raise ValueError('A terminal model outcome already exists; no retry allowed')
    if not job['attempts']:
        raise ValueError('Use the original run directory for an unattempted job')
    index = max(a['recovery_index'] for a in job['attempts']) + 1
    if index > maximum:
        raise RuntimeError('Infrastructure recovery ceiling reached; job remains unresolved')
    directory = Path(recovery)/'attempts'/job['episode_id']/f'{index:04d}'
    write_new_json(directory/'attempt.json', {
        'episode_id': job['episode_id'], 'recovery_index': index,
        'created_at': utc_now(), 'selection_rule': SELECTION_RULE,
        'previous_attempts': [{'path': a['path'], 'status': a['status'],
                               'tree_sha256': tree_hash(a['path'])} for a in job['attempts']],
    })
    return directory


@contextmanager
def exclusive_lock(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError('Another completion supervisor is already active') from exc
        try:
            yield
        finally:
            fcntl.flock(stream, fcntl.LOCK_UN)


def active_writers(roots, exclude=()):
    roots = [Path(p).resolve() for p in roots]
    excluded = set(exclude) | {os.getpid()}
    found = []
    for process in psutil.process_iter(['pid', 'cmdline', 'create_time', 'status']):
        try:
            if process.pid in excluded or process.info['status'] == psutil.STATUS_ZOMBIE:
                continue
            args = process.info['cmdline'] or []
            launcher = '--execute' in args and any(Path(a).name in
                ('run_capability_evaluation.py', 'complete_capability_evaluation.py') for a in args)
            cwd = Path(process.cwd()).resolve()
            if launcher or any(cwd.is_relative_to(root) for root in roots):
                found.append({'pid': process.pid, 'create_time': process.info['create_time']})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return found


def selected_manifest(jobs):
    if any(job['selected'] is None for job in jobs):
        raise ValueError('Cannot finalize a batch with unresolved jobs')
    ids = [job['episode_id'] for job in jobs]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate scheduled episode in selection')
    return [{'episode_id': job['episode_id'], 'order': job['order'],
             **job['selected'], 'attempts': job['attempts']} for job in jobs]


def log_event(recovery, event, **values):
    record = {'created_at': utc_now(), 'event': event, **values}
    print(json.dumps(record), flush=True)
    with (Path(recovery)/'events.jsonl').open('a') as stream:
        stream.write(json.dumps(record)+'\n')
        stream.flush()
        os.fsync(stream.fileno())


def write_status(recovery, status, **values):
    target = Path(recovery)/'status.json'
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps({'updated_at': utc_now(), 'status': status, **values}, indent=2)+'\n')
    temp.replace(target)  # Mutable heartbeat only; raw attempt artifacts are append-only.


@contextmanager
def supervisor_lock(primary, recovery):
    with exclusive_lock(Path(primary)/'.completion.lock'):
        try:
            yield
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            write_status(recovery, 'needs_attention', error=type(exc).__name__, message=str(exc))
            raise


def export_results(release, primary, recovery, output, jobs):
    manifest = selected_manifest(jobs)
    final_output = Path(output)
    if final_output.exists():
        raise FileExistsError('Final export directory already exists; no overwrite allowed')
    output = final_output.parent/f'.{final_output.name}-partial-{uuid.uuid4().hex}'
    output.mkdir(parents=True, exist_ok=False)
    write_new_json(output/'selection.json', {'selection_rule': SELECTION_RULE, 'episodes': manifest})
    summaries = {}
    selected = {record['episode_id']: record for record in manifest}
    for label in ('original', 'recovered'):
        scores = []
        for row in release['schedule']:
            path = Path(primary)/row['episode_id'] if label == 'original' else Path(selected[row['episode_id']]['path'])
            scores.append(score_capability_episode(path, row['case_path'], scheduled_episode=row))
        summary = summarize_capability(release['schedule'], scores)
        destination = output/label
        write_new_json(destination/'scores.json', scores)
        write_new_json(destination/'summary.json', summary)
        plot_capability_overview(summary, destination/'figures')
        plot_capability_overview(summary, destination/'worked_example', cohort='worked_example')
        summaries[label] = {k: summary[k] for k in ('n_scheduled','n_attempted','n_missing','n_execution_holds')}
    if summaries['recovered']['n_execution_holds'] or summaries['recovered']['n_missing']:
        raise ValueError('Recovered summary still has unresolved scheduled jobs')
    provenance = {'created_at': utc_now(), 'selection_rule': SELECTION_RULE,
                  'policy_sha256': sha256_file(Path(recovery)/'policy.json'),
                  'supervisor_sha256': sha256_file(Path(__file__)),
                  'n_terminal_outcomes': len(manifest),
                  'statuses': dict(Counter(r['status'] for r in manifest)),
                  'n_selected_recoveries': sum(r['recovery_index'] > 0 for r in manifest),
                  'summaries': summaries}
    write_new_json(output/'provenance.json', provenance)
    write_new_json(output/'completion.json', {'status': 'complete_terminal_outcomes', **provenance})
    if final_output.exists():
        raise FileExistsError('Final export appeared during generation; no overwrite allowed')
    output.rename(final_output)
    return provenance


def complete(args):
    release = load_release(args.batch)
    runtime = load_verified_runtime(args.runtime)
    if not args.execute:
        if active_writers([args.primary, args.recovery]):
            return {'mode': 'dry_run', 'n_scheduled': len(release['schedule']),
                    'active_writer': True, 'instruction': 'Live selection waits for the existing writer.'}
        jobs = [inspect_job(row, args.primary, args.recovery) for row in release['schedule']]
        return {'mode':'dry_run', 'n_scheduled':len(jobs),
                'n_terminal':sum(j['selected'] is not None for j in jobs),
                'n_unresolved':sum(j['selected'] is None for j in jobs)}
    args.recovery.mkdir(parents=True, exist_ok=True)
    binding = {'batch_manifest_sha256':sha256_file(args.batch/'manifest.json'),
               'runtime_sha256':sha256_file(args.runtime), 'primary':str(args.primary),
               'selection_rule':SELECTION_RULE, 'max_recoveries':args.max_recoveries,
               'max_preflight_failures':args.max_preflight_failures,
               'retry_seconds':args.retry_seconds,
               'supervisor_sha256':sha256_file(Path(__file__))}
    with supervisor_lock(args.primary, args.recovery):
        policy = args.recovery/'policy.json'
        if policy.exists():
            if json.loads(policy.read_text()) != binding:
                raise ValueError('Recovery policy or supervisor changed; use a reviewed new recovery root')
        else:
            write_new_json(policy, binding)
        if (args.output/'completion.json').exists():
            raise ValueError('Completion output already exists; do not relaunch its jobs')
        access = None
        preflight_failures = 0
        while True:
            writers = active_writers([args.primary,args.recovery])
            if writers:
                write_status(args.recovery, 'waiting_for_existing_writer', processes=writers)
                log_event(args.recovery, 'waiting_for_existing_writer', processes=writers)
                time.sleep(args.retry_seconds)
                access = None
                continue
            # Reload hashes before each launch; never run changed frozen code/data.
            release = load_release(args.batch)
            jobs = [inspect_job(row,args.primary,args.recovery) for row in release['schedule']]
            remaining = [job for job in jobs if job['selected'] is None]
            write_status(args.recovery,'running',n_terminal=len(jobs)-len(remaining),n_unresolved=len(remaining))
            if not remaining:
                result = export_results(release,args.primary,args.recovery,args.output,jobs)
                write_status(args.recovery,'complete_terminal_outcomes',**result)
                log_event(args.recovery,'complete_terminal_outcomes',**result)
                return result
            if access is None:
                access = preflight(release['protocol'],args.recovery/'preflights'/uuid.uuid4().hex,execute=True)
                if not all(r['status']=='ready' for r in access['records']):
                    preflight_failures += 1
                    access = None
                    log_event(args.recovery,'preflight_blocked',consecutive_failures=preflight_failures)
                    if preflight_failures >= args.max_preflight_failures:
                        raise RuntimeError('Preflight failure ceiling reached; outcomes remain unresolved')
                    time.sleep(min(600,args.retry_seconds*2**min(preflight_failures-1,4)))
                    continue
                preflight_failures = 0
            runtime = load_verified_runtime(args.runtime)
            runtime.update(protocol=release['protocol'],preflight=access)
            job = remaining[0]
            row = next(row for row in release['schedule'] if row['episode_id']==job['episode_id'])
            validate_launch(row,row['case_path'],runtime)
            if active_writers([args.primary,args.recovery]):
                continue
            destination = args.primary if not job['attempts'] else reserve_recovery(job,args.recovery,args.max_recoveries)
            log_event(args.recovery,'episode_start',episode_id=row['episode_id'],order=row['order'],
                      output=str(destination),recovery=bool(job['attempts']))
            result = run_episode(row,row['case_path'],destination,runtime)
            # Validate preserved originals/earlier recoveries immediately after execution.
            inspect_job(row,args.primary,args.recovery)
            log_event(args.recovery,'episode_end',episode_id=row['episode_id'],status=result['status'])
            if result['status'] in EXECUTION_HOLDS:
                access = None
                time.sleep(args.retry_seconds)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--batch',type=Path,default=ROOT/'data/capability/release-001')
    parser.add_argument('--runtime',type=Path,default=ROOT/'data/runtime/evaluation-001/runtime.json')
    parser.add_argument('--primary',type=Path,default=ROOT/'runs/capability/primary-001')
    parser.add_argument('--recovery',type=Path,default=ROOT/'runs/capability/recovery-001')
    parser.add_argument('--output',type=Path,default=ROOT/'results/capability/complete-001')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--max-recoveries',type=int,default=10)
    parser.add_argument('--max-preflight-failures',type=int,default=20)
    parser.add_argument('--retry-seconds',type=float,default=60)
    args = parser.parse_args(argv)
    if args.max_recoveries<1 or args.max_preflight_failures<1 or args.retry_seconds<1:
        parser.error('Retry ceilings and delay must be positive')
    for name in ('batch','runtime','primary','recovery','output'):
        setattr(args,name,getattr(args,name).resolve())
    if any(a==b or a.is_relative_to(b) or b.is_relative_to(a) for a,b in
           ((args.primary,args.recovery),(args.primary,args.output),(args.recovery,args.output))):
        parser.error('Primary, recovery and output directories must be separate')
    try:
        result = complete(args)
        print(json.dumps(result,indent=2),flush=True)
        return 0
    except (OSError,ValueError,RuntimeError,KeyError) as exc:
        print(json.dumps({'error':type(exc).__name__,'message':str(exc)}),file=sys.stderr,flush=True)
        return 2


if __name__=='__main__':
    raise SystemExit(main())
