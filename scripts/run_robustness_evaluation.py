#!/usr/bin/env python3
"""Prepare, inspect and execute the separate prompt robustness experiment."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    prepare=commands.add_parser('prepare');prepare.add_argument('--output',type=Path,required=True)
    schedule=commands.add_parser('schedule');schedule.add_argument('--release',type=Path,required=True)
    schedule.add_argument('--repeat',type=int,required=True);schedule.add_argument('--output',type=Path,required=True)
    inspect=commands.add_parser('inspect');inspect.add_argument('--release',type=Path,required=True)
    inspect.add_argument('--schedule',type=Path,required=True)
    summary=commands.add_parser('summarize')
    summary.add_argument('--release',type=Path,required=True);summary.add_argument('--schedule',type=Path,required=True)
    summary.add_argument('--runs',type=Path,required=True);summary.add_argument('--output',type=Path,required=True)
    qualify=commands.add_parser('qualify')
    qualify.add_argument('--release',type=Path,required=True)
    qualify.add_argument('--runtime',type=Path,default=ROOT/'data/runtime/evaluation-001/runtime.json')
    qualify.add_argument('--output',type=Path,required=True)
    qualify.add_argument('--stage',choices=['references','engineering','seal'],required=True)
    qualify.add_argument('--execute',action='store_true')
    for command in ('run','status'):
        item=commands.add_parser(command)
        item.add_argument('--release',type=Path,required=True);item.add_argument('--schedule',type=Path,required=True)
        item.add_argument('--output',type=Path,required=True)
        if command=='run':
            item.add_argument('--runtime',type=Path,default=ROOT/'data/runtime/evaluation-001/runtime.json')
            item.add_argument('--seal',type=Path,required=True)
            item.add_argument('--execute',action='store_true');item.add_argument('--workers',type=int,default=3)
    args=parser.parse_args(argv)
    from robustness.release import prepare_release,append_schedule,load_schedule
    if args.command=='prepare':
        result=prepare_release(args.output);print(json.dumps(dict(cases=len(result['cases']),data_kind=result['data_kind'])))
    elif args.command=='schedule':
        result=append_schedule(args.release,args.repeat,args.output);print(json.dumps(dict(repeat=args.repeat,episodes=len(result['episodes']))))
    elif args.command=='inspect':
        release,block=load_schedule(args.release,args.schedule)
        print(json.dumps(dict(data_kind=release['manifest']['data_kind'],repeat=block['repeat'],episodes=len(block['episodes']),model_calls=False)))
    elif args.command=='status':
        from robustness.supervisor import status_snapshot
        _,block=load_schedule(args.release,args.schedule)
        print(json.dumps(status_snapshot(block['episodes'],args.output/'episodes'),indent=2))
    elif args.command=='summarize':
        from robustness.assessment import export_assessment
        result=export_assessment(args.release,args.schedule,args.runs,args.output)
        print(json.dumps(result['counts'],indent=2))
    elif args.command=='qualify':
        if not args.execute:
            print(json.dumps(dict(mode='dry_run',stage=args.stage,model_calls=args.stage=='engineering')))
        else:
            from robustness.qualification import reference_checks,engineering_checks,seal_release
            function={'references':reference_checks,'engineering':engineering_checks,'seal':seal_release}[args.stage]
            result=function(args.release,args.runtime,args.output)
            print(json.dumps(dict(status=result['status'],stage=args.stage)))
    else:
        from robustness.supervisor import supervise
        print(json.dumps(supervise(args.release,args.schedule,args.runtime,args.seal,args.output,args.execute,args.workers),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
