#!/usr/bin/env python3
"""Schedule and advance the paired supervision experiment; model calls require --execute."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import write_new_json
from ai4de.protocol import load_protocol
from ai4de.runtime import load_verified_runtime
from ai4de.supervision import build_supervision_schedule,start_pair,advance_pair,materialize_arm
from ai4de.supervision_analysis import summarize_supervision,plot_supervision_panel,collect_supervision


def read(path):return json.loads(Path(path).read_text())


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--protocol',type=Path,default=ROOT/'configs/clean_rerun.json');p.add_argument('--supervision-protocol',type=Path,default=ROOT/'configs/supervision_pilot.json')
    sub=p.add_subparsers(dest='command',required=True)
    q=sub.add_parser('schedule');q.add_argument('--eligibility',type=Path,nargs='+',required=True);q.add_argument('--condition',default='a_no_script');q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('start');q.add_argument('--schedule',type=Path,required=True);q.add_argument('--pair-id',required=True);q.add_argument('--output',type=Path,required=True)
    q.add_argument('--runtime',type=Path,required=True);q.add_argument('--preflight',type=Path,required=True);q.add_argument('--execute',action='store_true')
    q=sub.add_parser('advance');q.add_argument('--pair',type=Path,required=True);q.add_argument('--arm',choices=['self_review','expert'],required=True);q.add_argument('--runtime',type=Path,required=True);q.add_argument('--preflight',type=Path,required=True);q.add_argument('--roster',type=Path,required=True);q.add_argument('--exposures',type=Path,required=True);q.add_argument('--feedback',type=Path);q.add_argument('--execute',action='store_true')
    q=sub.add_parser('materialize');q.add_argument('--pair',type=Path,required=True);q.add_argument('--arm',choices=['self_review','expert'],required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('summarize');q.add_argument('--schedule',type=Path,required=True);q.add_argument('--records',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('collect');q.add_argument('--schedule',type=Path,required=True);q.add_argument('--runs',type=Path,required=True);q.add_argument('--views',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    q=sub.add_parser('plot');q.add_argument('--summary',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
    args=p.parse_args();protocol=load_protocol(args.protocol);supervision=read(args.supervision_protocol)
    try:
        if args.command=='schedule':
            rows=build_supervision_schedule(protocol,[read(p) for p in args.eligibility],supervision,args.condition)
            write_new_json(args.output,rows);result={'scheduled_pairs':len(rows),'output':str(args.output)}
        elif args.command in ('start','advance'):
            runtime=load_verified_runtime(args.runtime);runtime.update({'protocol':protocol,'preflight':read(args.preflight)})
            if args.command=='start':
                selected=[r for r in read(args.schedule) if r['pair_id']==args.pair_id]
                if len(selected)!=1:raise ValueError('Expected exactly one scheduled pair')
                row=selected[0];result=start_pair(row['episode'],row['case_path'],args.output,runtime,supervision,args.execute)
            else:result=advance_pair(args.pair,args.arm,runtime,read(args.roster),read(args.exposures),read(args.feedback) if args.feedback else None,args.execute)
        elif args.command=='materialize':result={'view':str(materialize_arm(args.pair,args.arm,args.output))}
        elif args.command=='summarize':
            result=summarize_supervision(read(args.schedule),read(args.records));write_new_json(args.output,result)
        elif args.command=='collect':
            result=collect_supervision(read(args.schedule),args.runs,args.views);write_new_json(args.output,result)
        else:result={'files':[str(p) for panel in ('quality','time','takeover') for p in plot_supervision_panel(panel,read(args.summary),args.output)]}
        print(json.dumps(result,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError) as exc:print(json.dumps({'error':str(exc)}));return 2

if __name__=='__main__':raise SystemExit(main())
