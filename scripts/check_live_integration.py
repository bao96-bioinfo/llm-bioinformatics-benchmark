#!/usr/bin/env python3
"""Live access and arithmetic-only stage checks. Never produces scientific observations."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.integration import run_integration
from ai4de.protocol import load_protocol

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--protocol',type=Path,default=ROOT/'configs/clean_rerun.json');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--execute',action='store_true');args=p.parse_args()
    result=run_integration(load_protocol(args.protocol),args.runtime,args.output,args.execute)
    print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2))
    return 2 if result['status']=='failed' else 0

if __name__=='__main__':raise SystemExit(main())
