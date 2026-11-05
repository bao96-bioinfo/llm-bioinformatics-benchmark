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
    else:
        from robustness.supervisor import supervise
        print(json.dumps(supervise(args.release,args.schedule,args.runtime,args.seal,args.output,args.execute,args.workers),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
