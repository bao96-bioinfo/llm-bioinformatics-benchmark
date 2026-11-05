#!/usr/bin/env python3
"""Continue the user-authorized 30-minute reporting in this same conversation."""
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
from robustness.release import load_schedule,read_json
from robustness.supervisor import status_snapshot


def report_message(runs,final):
    return (f'Scheduled AI4DE prompt-robustness progress report, explicitly requested every 30 minutes. Project: {ROOT}. '
        f'Read {runs}/status.json, the numbered episode outcomes, its completion.json if present, and live processes. '
        'The approved first pass is GSE194273: 22 conditions × two requests × six GPT/Claude settings × one repeat = 264 analyses, '
        'plus 12 saved opening-history calls. Report fresh strict completions, format-assisted completions, remaining jobs, '
        'format/turn-limit failures, interruptions and blockers. Do not duplicate workers or timers, add repeats, or change '
        'prompts/protocol/scoring. Verify all 264 identities and actual successful counts before claiming completion. '
        + ('The terminal-outcome receipt appeared. Verify it, then continue the authorized difference investigation, final assessment '
           'and Notebook 01 integration; terminal failures are not successful analyses. ' if final else '')
        + 'This is a progress update within the ongoing project.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--thread',required=True);parser.add_argument('--runs',type=Path,required=True)
    parser.add_argument('--release',type=Path,required=True);parser.add_argument('--schedule',type=Path,required=True)
    parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    _,block=load_schedule(args.release,args.schedule)
    if not args.execute:
        print(report_message(args.runs,False));return
    state_path=ROOT/'build/robustness-reporting.json'
    # Same lock as the old reporter, which already stopped after its final report.
    with exclusive_lock(ROOT/'build/capability-reporting.lock'):
        state=dict(pid=os.getpid(),thread=args.thread,interval_seconds=1800,started_at=utc_now(),n_reports_queued=0)
        due=time.time()+1800
        while True:
            state.update(status='scheduled',updated_at=utc_now(),next_due_epoch=due)
            atomic_json(state_path,state)
            if time.time()<due:
                time.sleep(min(30,due-time.time()));continue
            snapshot=status_snapshot(block['episodes'],args.runs/'episodes')
            receipt=args.runs/'completion.json';final=False
            if receipt.exists():
                identities=read_json(receipt).get('identities',[])
                final=snapshot['all_terminal'] and identities==sorted(r['episode_id'] for r in block['episodes'])
            try:
                result=subprocess.run(['codex','queue','--thread',args.thread,'--message',report_message(args.runs,final)],
                                      cwd=ROOT,capture_output=True,text=True,timeout=60)
                delivery=dict(at=utc_now(),returncode=result.returncode,stdout=result.stdout[-2000:],stderr=result.stderr[-2000:])
            except subprocess.TimeoutExpired:delivery=dict(at=utc_now(),returncode=None,error='delivery_uncertain')
            state['last_delivery']=delivery
            with (ROOT/'build/robustness-reporting-deliveries.jsonl').open('a') as stream:stream.write(json.dumps(delivery)+'\n')
            if delivery['returncode']==0:
                state['n_reports_queued']+=1
                if final:
                    state.update(status='finished_after_completion_report',updated_at=utc_now(),next_due_epoch=None)
                    atomic_json(state_path,state);return
            due+=1800
            if due<time.time():due=time.time()+1800


if __name__=='__main__':main()
