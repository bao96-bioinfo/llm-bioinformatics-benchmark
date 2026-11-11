#!/usr/bin/env python3
"""Continue the user's existing 30-minute updates in the same conversation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import utc_now
from robustness.execution import atomic_json,exclusive_lock
from publication_expansion.release import load_release,read_json
from instruction_study.supervisor import status_snapshot


def message(final):
    return (f'Scheduled AI4DE ten-publication expansion progress report, authorized every 30 minutes. Project: {ROOT}. '
        'Read runs/publication-expansion/primary-001/status.json, its ten episode result/strict/finalization sets, completion.json if present, '
        'results/publication-expansion/assessment-001/summary.json if present, and live processes. '
        'Approved scope: ten additional studies, one fresh Opus5.5 xhigh specific_covariate analysis each. '
        'Report strict and format-assisted reports, remaining cases, failures/interruptions, execution-verified tables and investigation/notebook status separately. '
        'Do not duplicate workers or timers or change sealed prompts/protocol/scoring. Preserve Notebook01 and existing Notebook02 sections. '
        + ('All terminal receipts appeared. Verify all ten identities, then continue authorized numerical assessment, independent discrepancy investigation and Notebook02 extension. ' if final else '')
        + 'Follow docs/superpowers/plans/2026-11-11-publication-expansion.md. This is continuation of the existing user-authorized task.')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--thread',required=True);ap.add_argument('--execute',action='store_true');args=ap.parse_args()
    if not args.execute:print(message(False));return
    release=load_release(ROOT/'data/publication-expansion/release-001');run=ROOT/'runs/publication-expansion/primary-001'
    state_path=ROOT/'build/publication-expansion-reporting.json'
    with exclusive_lock(ROOT/'build/capability-reporting.lock'):
        previous=read_json(state_path) if state_path.exists() else {}
        same=previous.get('thread')==args.thread and isinstance(previous.get('next_due_epoch'),(int,float))
        state=dict(previous if same else {},pid=os.getpid(),thread=args.thread,interval_seconds=1800,
                   started_at=previous.get('started_at',utc_now()) if same else utc_now(),
                   n_reports_queued=previous.get('n_reports_queued',0) if same else 0)
        due=max(time.time(),previous['next_due_epoch']) if same else time.time()+1800
        while True:
            if (run/'STOP').exists():
                atomic_json(state_path,dict(state,status='stopped',updated_at=utc_now()));return
            state.update(status='scheduled',updated_at=utc_now(),next_due_epoch=due);atomic_json(state_path,state)
            if time.time()<due:time.sleep(min(30,due-time.time()));continue
            snapshot=status_snapshot(release['schedule'],run/'episodes');final=False
            if (run/'completion.json').exists():
                final=snapshot['all_terminal'] and read_json(run/'completion.json').get('identities')==sorted(r['episode_id'] for r in release['schedule'])
            try:
                p=subprocess.run(['codex','queue','--thread',args.thread,'--message',message(final)],cwd=ROOT,capture_output=True,text=True,timeout=60)
                delivery=dict(at=utc_now(),returncode=p.returncode,stdout=p.stdout[-2000:],stderr=p.stderr[-2000:])
            except subprocess.TimeoutExpired:delivery=dict(at=utc_now(),returncode=None,error='delivery_uncertain')
            state['last_delivery']=delivery
            with (ROOT/'build/publication-expansion-reporting-deliveries.jsonl').open('a') as f:f.write(json.dumps(delivery)+'\n')
            if delivery['returncode']==0:
                state['n_reports_queued']+=1
                if final:
                    atomic_json(state_path,dict(state,status='finished_after_terminal_report',updated_at=utc_now(),next_due_epoch=None));return
            due=max(due+1800,time.time()+1)


if __name__=='__main__':main()
