#!/usr/bin/env python3
"""Queue user-authorized progress reports into the existing Codex conversation."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT/'build/capability-reporting.json'
RECEIPT = ROOT/'results/capability/complete-001/completion.json'


def utc(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).isoformat()


def completed(phase='primary'):
    receipt = (ROOT/'results/capability/format-recovery-001/completion.json'
               if phase=='format-recovery' else RECEIPT)
    try:
        record = json.loads(receipt.read_text())
    except (OSError, ValueError):
        return False
    if phase=='format-recovery':
        return (record.get('status')=='finished_format_recovery' and record.get('n_scheduled')==780
                and record.get('n_remaining')==0)
    return record.get('status') == 'complete_terminal_outcomes' and record.get('n_terminal_outcomes') == 780


def message(final=False, phase='primary'):
    if phase=='format-recovery':
        return (
            'Scheduled AI4DE format-recovery progress report, explicitly requested every 30 minutes. '
            f'Project: {ROOT}. Read runs/capability/format-recovery-001/status.json, its numbered '
            'attempt outcomes, results/capability/format-recovery-001/completion.json if present, '
            'and live processes. Baseline: 666 completed analyses and 114 format failures among 780 cases. '
            'Report fresh counts of recovered analyses, total completed analyses, remaining eligible cases, '
            'format/turn-limit failures, interruptions, rounds used and blockers. Five recovery rounds '
            'per failed case is the ceiling. Do not duplicate workers or timers or change prompts/scoring. '
            'Keep strict-interface and format-assisted results distinct; verify all 780 identities before '
            'claiming all analyses completed. '
            + ('The recovery completion receipt appeared; verify it and report actual remaining failures. '
               if final else '')
            + 'This is a status update within the ongoing project.'
        )
    return (
        'Scheduled AI4DE progress report, explicitly requested by the user every 30 minutes. '
        f'Project: {ROOT}. '
        'Check current primary/recovery outcomes, runs/capability/recovery-001/status.json, '
        'results/capability/complete-001/completion.json and live processes. '
        'Report concise fresh counts here: completed analyses, format/turn-limit failures, '
        'unresolved interruptions, remaining jobs, recovery activity and any blocker. '
        'Do not duplicate launchers or change prompts/protocol/scoring. '
        'Verify 780 terminal outcomes before claiming completion. '
        + ('The timer detected the completion receipt; verify it and give the final progress report. '
           if final else '')
        + 'This is a status update within the ongoing project.'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--thread', required=True)
    parser.add_argument('--interval-minutes', type=float, default=30)
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--phase', choices=('primary','format-recovery'), default='primary')
    args = parser.parse_args()
    if args.interval_minutes <= 0:
        parser.error('Interval must be positive')
    executable = shutil.which('codex')
    if not executable:
        parser.error('The installed Codex CLI is unavailable')
    interval = args.interval_minutes*60
    started = time.time()
    next_due = started+interval
    if not args.execute:
        print(json.dumps({'mode':'dry_run_no_messages', 'thread':args.thread,
                          'first_due_utc':utc(next_due), 'message':message(phase=args.phase)}, indent=2))
        return
    STATE.parent.mkdir(parents=True, exist_ok=True)
    with (STATE.parent/'capability-reporting.lock').open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('A progress reporter is already running; no duplicate started')
        state = {'pid':os.getpid(), 'thread':args.thread, 'interval_seconds':interval,
                 'phase':args.phase,'started_at':utc(started), 'n_reports_queued':0, 'last_delivery':None}
        while True:
            now = time.time()
            state.update(status='scheduled', updated_at=utc(now), next_due_utc=utc(next_due))
            temp = STATE.with_suffix('.tmp')
            temp.write_text(json.dumps(state,indent=2)+'\n');temp.replace(STATE)
            if now < next_due:
                time.sleep(min(30,next_due-now))
                continue
            final = completed(args.phase)
            command = [executable,'queue','--thread',args.thread,'--message',message(final,phase=args.phase)]
            try:
                result = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,timeout=60)
                delivery = {'at':utc(time.time()),'returncode':result.returncode,
                            'stdout':result.stdout[-2000:],'stderr':result.stderr[-2000:]}
            except subprocess.TimeoutExpired:
                # Delivery may have happened; avoid producing duplicate reports.
                delivery = {'at':utc(time.time()),'returncode':None,'error':'queue_timeout_delivery_uncertain'}
            state['last_delivery'] = delivery
            with (STATE.parent/'capability-reporting-deliveries.jsonl').open('a') as stream:
                stream.write(json.dumps(delivery)+'\n')
            if delivery['returncode'] == 0:
                state['n_reports_queued'] += 1
                if final:
                    state.update(status='finished_after_completion_report',updated_at=utc(time.time()),next_due_utc=None)
                    temp.write_text(json.dumps(state,indent=2)+'\n');temp.replace(STATE)
                    return
            next_due += interval
            if next_due <= time.time():
                next_due += (int((time.time()-next_due)//interval)+1)*interval


if __name__ == '__main__':
    main()
