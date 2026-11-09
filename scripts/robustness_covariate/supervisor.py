"""One additive coordinator using the frozen robustness episode executor."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import os
from pathlib import Path
import time
import uuid

from ai4de.artifacts import digest, sha256_file, utc_now, write_new_json
from ai4de.runtime import load_verified_runtime
from ai4de.transports import preflight
from robustness import supervisor as original
from robustness import release as old_release
from robustness.execution import atomic_json, bind, exclusive_lock, run_episode, _outcome
from .release import ROOT, read_json, load_schedule, load_release, software_hashes, verified_histories


def checked_snapshot(rows, runs):
    """Count reports, not scientific success, with identity and receipt checks."""
    ids = [r['episode_id'] for r in rows]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate episode identity')
    runs = Path(runs)
    for row in rows:
        folder = runs/'episodes'/row['episode_id']
        if not (folder/'result.json').exists():
            continue
        result = read_json(folder/'result.json')
        if any(result.get(k) != row[k] for k in ('episode_id', 'case_hash', 'protocol_hash')):
            raise ValueError('Terminal receipt belongs to a different case or protocol')
        if (folder/'finalization.json').exists() and read_json(folder/'finalization.json')['result'] != result:
            raise ValueError('Finalization and terminal result disagree')
        if (folder/'strict.json').exists():
            strict = read_json(folder/'strict.json')
            if any(strict.get(k) != row[k] for k in ('episode_id', 'case_hash', 'protocol_hash')):
                raise ValueError('Strict receipt identity mismatch')
        if result['status'] == 'completed' and (folder/'trace.json').exists():
            trace = read_json(folder/'trace.json')
            if not trace or trace[-1].get('action') != {'action': 'finish', 'report': result['report']}:
                raise ValueError('Finished report and final action disagree')
        if not original.needs_finalization(folder):
            events = sorted((folder/'events').glob('*.json'))
            if [p.stem for p in events] != [f'{i:04d}' for i in range(1, len(events)+1)]:
                raise ValueError('Terminal event sequence has a gap')
            state = read_json(events[-1] if events else folder/'initial.json')
            if result['status'] == 'turn_limit' and state['status'] == 'running':
                # The frozen executor derives this terminal state between calls,
                # without appending a new model-call event. Both sealed protocols
                # use exactly 32 accepted actions.
                if len(state['trace']) != 32:
                    raise ValueError('Turn-limit receipt has the wrong accepted-action count')
                state = dict(state, status='turn_limit')
            finalization = read_json(folder/'finalization.json')
            if finalization.get('state_sha256') != digest(state):
                raise ValueError('Finalized state hash differs from the terminal event')
            if read_json(folder/'trace.json') != state['trace'] or read_json(folder/'transcript.json') != state['messages']:
                raise ValueError('Saved trace or transcript differs from the terminal event')
            expected = _outcome(row, state)
            if any(result.get(k) != value for k, value in expected.items() if k != 'finished_at'):
                raise ValueError('Terminal outcome differs from replayed event state')
    return original.status_snapshot(rows, runs/'episodes')


def guard_roots(release, output):
    return [Path(output).resolve(), Path(release['manifest']['source_binding']['base_runs']).resolve(),
            ROOT/'runs/robustness', ROOT/'runs/instruction-study']


def record_completion(output, binding, identities, value):
    if not value['all_terminal'] or len(set(identities)) != len(identities):
        raise ValueError('Cannot record completion without unique terminal identities')
    def stable(item):
        if isinstance(item, dict):
            return {k:stable(v) for k,v in item.items() if k not in ('updated_at', 'pid', 'stage')}
        return item
    record = dict(status='complete_terminal_outcomes', binding=binding,
                  identities=sorted(identities), counts=stable(value))
    bind(Path(output)/'completion.json', record)
    return record


def combined_snapshot(release, block, extension_runs):
    source = release['manifest']['source_binding']
    _, base = old_release.load_schedule(source['base_release'], source['base_schedule'])
    first = checked_snapshot(base['episodes'], source['base_runs'])
    second = checked_snapshot(block['episodes'], extension_runs)
    ids = [r['episode_id'] for r in base['episodes']+block['episodes']]
    if len(set(ids)) != len(ids):
        raise ValueError('Original and extension identities overlap')
    summed = {key: first[key]+second[key] for key in (
        'scheduled', 'completed', 'strict_completed', 'recovered', 'strict_format_failures',
        'format_failures', 'turn_limits', 'interruptions', 'remaining', 'terminal', 'finalization_pending')}
    rounds = {}
    for value in (first, second):
        for key, count in value['rounds_used'].items():
            rounds[key] = rounds.get(key, 0)+count
    return dict(summed, updated_at=utc_now(), original=first, covariate=second,
        rounds_used=rounds, identities_sha256=digest(sorted(ids)),
        all_terminal=first['all_terminal'] and second['all_terminal'],
        all_reports_completed=first['all_analyses_completed'] and second['all_analyses_completed'],
        execution_assessment='Not inferred from report completion; assess saved execution receipts and tables separately.')


def qualify(release_path, base_seal, runtime_path, output):
    release = load_release(release_path)
    source = release['manifest']['source_binding']
    base = old_release.load_release(source['base_release'])
    original.check_seal(base, base_seal, runtime_path)
    verified_histories(base, source['base_runs'], release['protocol']['history_repeat'])
    # The unchanged executor already has executed low-effort provider/history/
    # arithmetic tests and transformed reference fits. Bind that evidence rather
    # than calling the same models again just to test an additive prompt.
    record = dict(status='qualified', created_at=utc_now(),
        release_manifest_sha256=sha256_file(release['root']/'manifest.json'),
        runtime_sha256=sha256_file(runtime_path), software=software_hashes(),
        base_seal=str(Path(base_seal).resolve()), base_seal_sha256=sha256_file(base_seal),
        inherited_evidence=read_json(base_seal)['evidence'],
        scope='Original executed reference invariance and live engineering qualification, unchanged executor and tools, byte-identical transformed inputs and verified first successful histories. New instruction/scheduler covered by extension regression tests and prelaunch review.')
    write_new_json(Path(output)/'seal.json', record)
    return record


def check_seal(release, seal_path, runtime_path):
    seal = read_json(seal_path)
    if (seal['status'] != 'qualified' or
        seal['release_manifest_sha256'] != sha256_file(release['root']/'manifest.json') or
        seal['runtime_sha256'] != sha256_file(runtime_path) or seal['software'] != software_hashes() or
        seal['base_seal_sha256'] != sha256_file(seal['base_seal'])):
        raise ValueError('Extension qualification binding changed')
    original.check_seal({'root': Path(release['manifest']['source_binding']['base_release'])},
                        seal['base_seal'], runtime_path)
    return seal


def supervise(release_path, schedule_path, runtime_path, seal_path, output, workers=3):
    release, block = load_schedule(release_path, schedule_path)
    if release['manifest']['data_kind'] != 'observed_study':
        raise ValueError('Engineering fixtures cannot enter the scientific run')
    if block['repeat'] != release['protocol']['history_repeat']:
        raise ValueError('A new repeat requires its own saved opening histories and qualified release')
    if not 1 <= workers <= 6:
        raise ValueError('Workers must be between one and six')
    output = Path(output).resolve()
    rows = block['episodes']
    with original.claim_schedule(rows, output), exclusive_lock(output/'supervisor.lock'):
        from complete_capability_evaluation import active_writers, active_containers
        roots = guard_roots(release, output)
        writers = active_writers(roots, exclude=[os.getpid()])+original.robustness_launchers(exclude=[os.getpid()])
        containers = active_containers(roots)
        if writers or containers:
            raise RuntimeError('Existing writer/container prevents safe extension launch: '+str(writers or containers))
        check_seal(release, seal_path, runtime_path)
        binding = dict(release=str(release['root']), schedule_sha256=sha256_file(schedule_path),
            seal_path=str(Path(seal_path).resolve()), seal_sha256=sha256_file(seal_path),
            runtime_sha256=sha256_file(runtime_path))
        bind(output/'binding.json', binding)
        runtime = load_verified_runtime(runtime_path)
        protocol = release['protocol']
        runtime['protocol'] = protocol
        def status(**extra):
            value = dict(checked_snapshot(rows, output), pid=os.getpid(), **extra)
            atomic_json(output/'status.json', value)
            return value
        if (output/'completion.json').exists():
            saved = read_json(output/'completion.json')
            if saved['binding'] != binding or saved['identities'] != sorted(r['episode_id'] for r in rows):
                raise ValueError('Extension completion receipt changed')
            if not checked_snapshot(rows, output)['all_terminal']:
                raise ValueError('Completion receipt exists with unfinished episodes')
            return status(stage='finished', active=[])
        status(stage='preflight', active=[])
        readiness_path = output/'readiness.json'
        maximum = protocol['max_failed_readiness']
        remaining = original.readiness_remaining(readiness_path, maximum)
        if remaining == 0:
            return status(stage='readiness_exhausted', active=[])
        for _ in range(remaining):
            report = preflight(protocol, output/'preflights'/uuid.uuid4().hex, execute=True)
            ready = all(r['status'] == 'ready' for r in report['records'])
            saved = original.record_readiness(readiness_path, ready, maximum)
            if ready:
                break
            status(stage='readiness_blocked', active=[], failed_readiness=saved['consecutive_failures'])
            if original.readiness_remaining(readiness_path, maximum) == 0:
                return status(stage='readiness_exhausted', active=[])
            time.sleep(30)
        histories = read_json(release['root']/'history-manifest.json')
        bind(output/'history-manifest.json', histories)
        prefixes = {r['episode_id']: (histories[r['config_id']+'/'+r['history_kind']]['messages']
                     if r['history_kind'] else []) for r in rows}
        bind(output/'episode-inputs.json', {r['episode_id']: dict(case_hash=r['case_hash'],
             prefix_hash=digest(prefixes[r['episode_id']]), history_manifest_hash=digest(histories)) for r in rows})
        pending = [r for r in rows if original.needs_finalization(output/'episodes'/r['episode_id'])]
        failures = []
        def perform(row):
            check_seal(release, seal_path, runtime_path)
            return run_episode(row, release['root']/row['case_path'], output/'episodes', runtime, prefixes[row['episode_id']])
        with ThreadPoolExecutor(max_workers=workers) as pool:
            active = {}
            iterator = iter(pending)
            while True:
                while len(active) < workers:
                    row = next(iterator, None)
                    if row is None:
                        break
                    active[pool.submit(perform, row)] = row
                if not active:
                    break
                status(stage='analyses', active=[r['episode_id'] for r in active.values()], blockers=failures)
                done, _ = wait(active, timeout=20, return_when=FIRST_COMPLETED)
                for future in done:
                    row = active.pop(future)
                    try:
                        result = future.result()
                        if result['status'] == 'uncertain_tool_execution':
                            failures.append(dict(episode_id=row['episode_id'], error=result))
                    except Exception as exc:
                        failures.append(dict(episode_id=row['episode_id'], error=type(exc).__name__, message=str(exc)))
        value = status(stage='held' if failures else 'finished', active=[], blockers=failures)
        if value['all_terminal'] and not failures:
            bind(output/'completion.json', dict(status='complete_terminal_outcomes', binding=binding,
                identities=sorted(r['episode_id'] for r in rows), counts={k:v for k,v in value.items() if k != 'updated_at'}))
        return value


def complete(release_path, schedule_path, runtime_path, seal_path, extension_runs, output, workers=3):
    """Wait for an existing original worker, finish original work, then extend."""
    release, block = load_schedule(release_path, schedule_path)
    source = release['manifest']['source_binding']
    output = Path(output).resolve()
    seal = check_seal(release, seal_path, runtime_path)
    with exclusive_lock(ROOT/'build/robustness-extension-coordinator.lock'):
        binding = dict(release=str(release['root']), schedule=str(Path(schedule_path).resolve()),
            schedule_sha256=sha256_file(schedule_path), seal=str(Path(seal_path).resolve()), seal_sha256=sha256_file(seal_path),
            extension_runs=str(Path(extension_runs).resolve()), runtime=str(Path(runtime_path).resolve()))
        bind(output/'binding.json', binding)
        def status(stage):
            value = dict(combined_snapshot(release, block, extension_runs), pid=os.getpid(), stage=stage)
            atomic_json(output/'status.json', value)
            return value
        while original.robustness_launchers(exclude=[os.getpid()]):
            status('waiting_for_original_supervisor')
            time.sleep(30)
        value = status('checking_original')
        if not value['original']['all_terminal']:
            original.supervise(source['base_release'], source['base_schedule'], runtime_path,
                seal['base_seal'], source['base_runs'], execute=True, workers=workers)
            value = status('checking_original')
        if not value['original']['all_terminal']:
            return status('held_original_incomplete')
        status('covariate_arm')
        supervise(release_path, schedule_path, runtime_path, seal_path, extension_runs, workers)
        value = status('finished')
        if value['all_terminal']:
            _, base = old_release.load_schedule(source['base_release'], source['base_schedule'])
            record_completion(output, binding,
                [r['episode_id'] for r in base['episodes']+block['episodes']], value)
        else:
            value = status('held_covariate_incomplete')
        return value
