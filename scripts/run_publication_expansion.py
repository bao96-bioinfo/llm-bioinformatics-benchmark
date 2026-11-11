#!/usr/bin/env python3
"""Stage, run and assess ten additional publication comparisons."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['prepare','run','status','assess','notebook'])
    p.add_argument('--selection',default='data/publication-expansion/selection-001.json')
    p.add_argument('--release',default='data/publication-expansion/release-001')
    p.add_argument('--run',default='runs/publication-expansion/primary-001')
    p.add_argument('--runtime',default='data/runtime/evaluation-001/runtime.json')
    p.add_argument('--assessment',default='results/publication-expansion/assessment-001')
    p.add_argument('--workers',type=int,default=3);p.add_argument('--execute',action='store_true')
    a=p.parse_args()
    def path(value):
        x=(ROOT/value).resolve();x.relative_to(ROOT);return x
    release=path(a.release);run=path(a.run);runtime=path(a.runtime);assessment=path(a.assessment)
    if a.command=='prepare':
        from publication_expansion.release import prepare_release
        result=prepare_release(path(a.selection),release)
        result={k:result[k] for k in ('episode_count','publication_comparison_count')}
    elif a.command in ('run','status'):
        from publication_expansion.supervisor import supervise
        result=supervise(release,runtime,run,execute=a.command=='run' and a.execute,workers=a.workers)
    elif a.command=='assess':
        if not a.execute:raise SystemExit('Use --execute for saved-model inspection.')
        from publication_expansion.assessment import assess
        result=assess(release,run,runtime,assessment)
    else:
        from publication_expansion.notebook import build_notebook
        result=build_notebook(release,run,assessment,execute=a.execute)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':main()
