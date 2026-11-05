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
    args=parser.parse_args(argv)
    from robustness.release import prepare_release,append_schedule,load_schedule
    if args.command=='prepare':
        result=prepare_release(args.output);print(json.dumps(dict(cases=len(result['cases']),data_kind=result['data_kind'])))
    elif args.command=='schedule':
        result=append_schedule(args.release,args.repeat,args.output);print(json.dumps(dict(repeat=args.repeat,episodes=len(result['episodes']))))
    else:
        release,block=load_schedule(args.release,args.schedule)
        print(json.dumps(dict(data_kind=release['manifest']['data_kind'],repeat=block['repeat'],episodes=len(block['episodes']),model_calls=False)))
    return 0


if __name__=='__main__':raise SystemExit(main())
