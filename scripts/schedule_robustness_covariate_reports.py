#!/usr/bin/env python3
"""Continue the user's single 30-minute reporter for the combined 396 cases."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from ai4de.artifacts import utc_now
from robustness.execution import atomic_json, exclusive_lock
from robustness_covariate.release import load_schedule, read_json
from robustness_covariate.supervisor import combined_snapshot


def report_message(extension_runs, combined_runs, final=False):
    message = (f'Scheduled AI4DE three-instruction prompt-robustness progress report, authorized every 30 minutes. Project: {ROOT}. '
        f'Read {combined_runs}/binding.json and status.json, runs/robustness/primary-001/status.json, '
        f'{extension_runs}/status.json, both episode-result/strict/finalization sets, completion receipts and live processes. '
        'Approved scope: GSE194273, 22 conditions × general/specific/specific_covariate × six GPT/Claude settings × ONE repeat '
        '= 396 identities. The original264 includes83 preserved completed reports; the new covariate arm has132 episodes. '
        'Reuse the12 saved opening histories. Report fresh strict reports, format-assisted reports, remaining cases, '
        'format/turn-limit failures, interruptions, active phase and blockers. A finished report is not proof of a valid DEG table. '
        'Do not duplicate workers/timers, add repeats, or change sealed prompts/protocol/scoring. Read '
        'docs/superpowers/plans/2026-11-09-robustness-covariate-extension.md for outstanding authorized work. ')
    if final:
        message += ('All terminal receipts appeared. Verify396 unique identities and actual successful execution/table counts, '
            'then complete the numerical comparisons, independent discrepancy investigation and robustness section in '
            'Notebook01; preserve the completed three-instruction content and Notebook02. Terminal failures remain failures. ')
    return message+'This is continuation of the existing user-authorized task.'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--thread', required=True)
    parser.add_argument('--release', type=Path, required=True)
    parser.add_argument('--schedule', type=Path, required=True)
    parser.add_argument('--extension-runs', type=Path, required=True)
    parser.add_argument('--combined-runs', type=Path, required=True)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args(argv)
    release, block = load_schedule(args.release, args.schedule)
    if not args.execute:
        print(report_message(args.extension_runs, args.combined_runs))
        return
    state_path = ROOT/'build/robustness-covariate-reporting.json'
    with exclusive_lock(ROOT/'build/capability-reporting.lock'):
        state = dict(pid=os.getpid(), thread=args.thread, interval_seconds=1800,
                     started_at=utc_now(), n_reports_queued=0)
        due = time.time()+1800
        while True:
            state.update(status='scheduled', updated_at=utc_now(), next_due_epoch=due)
            atomic_json(state_path, state)
            if time.time() < due:
                time.sleep(min(30, due-time.time()))
                continue
            snapshot = combined_snapshot(release, block, args.extension_runs)
            path = args.combined_runs/'completion.json'
            final = False
            if path.exists():
                receipt = read_json(path)
                from ai4de.artifacts import digest
                identities = receipt.get('identities', [])
                final = (snapshot['all_terminal'] and len(identities) == snapshot['scheduled'] == len(set(identities))
                         and digest(sorted(identities)) == snapshot['identities_sha256'])
            try:
                result = subprocess.run(['codex', 'queue', '--thread', args.thread, '--message',
                    report_message(args.extension_runs, args.combined_runs, final)],
                    cwd=ROOT, capture_output=True, text=True, timeout=60)
                delivery = dict(at=utc_now(), returncode=result.returncode,
                                stdout=result.stdout[-2000:], stderr=result.stderr[-2000:])
            except subprocess.TimeoutExpired:
                delivery = dict(at=utc_now(), returncode=None, error='delivery_uncertain')
            state['last_delivery'] = delivery
            with (ROOT/'build/robustness-covariate-reporting-deliveries.jsonl').open('a') as stream:
                stream.write(json.dumps(delivery)+'\n')
            if delivery['returncode'] == 0:
                state['n_reports_queued'] += 1
                if final:
                    state.update(status='finished_after_terminal_report', updated_at=utc_now(), next_due_epoch=None)
                    atomic_json(state_path, state)
                    return
            due += 1800
            if due < time.time():
                due = time.time()+1800


if __name__ == '__main__':
    main()
