#!/usr/bin/env python3
"""Build and probe the pinned analysis environment; never calls an LLM."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.runtime import prepare_runtime

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--reuse-build',type=Path,help='Verify an existing immutable image from a preserved build; do not rebuild it')
    args=parser.parse_args()
    report=prepare_runtime(args.output,args.execute,args.reuse_build)
    print(json.dumps(report,indent=2))
    return 2 if report['status']=='failed' else 0

if __name__=='__main__': raise SystemExit(main())
