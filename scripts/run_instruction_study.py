#!/usr/bin/env python3
"""Prepare, execute and assess the approved three-instruction DESeq2 study."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','qualify','run','status','assess','notebooks'])
    parser.add_argument('--release',default='data/instruction-study/release-002')
    parser.add_argument('--runtime',default='data/runtime/evaluation-001/runtime.json')
    parser.add_argument('--qualification',default='data/instruction-study/qualification-002')
    parser.add_argument('--run',default='runs/instruction-study/primary-001')
    parser.add_argument('--assessment',default='results/instruction-study/assessment-001')
    parser.add_argument('--output')
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--execute',action='store_true',help='Required to call providers or run reference containers.')
    args=parser.parse_args()
    def path(value):
        p=(ROOT/value).resolve();p.relative_to(ROOT);return p
    release=path(args.release);runtime=path(args.runtime);qualification=path(args.qualification);run=path(args.run)
    if args.command=='prepare':
        from instruction_study.release import prepare_release
        v=prepare_release(path(args.output) if args.output else release)
        result={k:v[k] for k in ('episode_count','publication_comparison_count')}
    elif args.command=='qualify':
        from instruction_study.qualification import qualify
        result=qualify(release,runtime,path(args.output) if args.output else qualification,args.execute)
    elif args.command in ('run','status'):
        from instruction_study.supervisor import supervise
        result=supervise(release,runtime,qualification,path(args.output) if args.output else run,
                         execute=args.execute and args.command=='run',workers=args.workers)
    elif args.command=='assess':
        from instruction_study.assessment import assess
        if not args.execute:raise SystemExit('Assessment executes saved-object checks in containers; add --execute.')
        result=assess(release,run,qualification,runtime,path(args.output or args.assessment),workers=args.workers)
    else:
        from instruction_study.notebooks import build_notebooks
        result=build_notebooks(release,run,path(args.assessment),execute=args.execute)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':main()
