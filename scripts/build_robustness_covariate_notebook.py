#!/usr/bin/env python3
"""Append final robustness evidence to Notebook01 after independent review."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assessment',type=Path,required=True)
    parser.add_argument('--review',type=Path,required=True)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    from robustness_covariate.notebooks import build_notebook
    from robustness.execution import atomic_json
    result=build_notebook(args.assessment,args.review,execute=args.execute)
    atomic_json(ROOT/'build/robustness-covariate-notebook.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
