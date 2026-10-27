#!/usr/bin/env python3
"""Create an exact-ID codebook from a specified GTF; keep review pending."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.reference import prepare_annotation

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--counts',type=Path,required=True)
    parser.add_argument('--gtf',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(prepare_annotation(args.counts,args.gtf,args.output),indent=2))
