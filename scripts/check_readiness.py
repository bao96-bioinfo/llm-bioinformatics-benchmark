#!/usr/bin/env python3
"""Inspect complete-handoff readiness without running models or fitting data."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import write_new_json
from ai4de.readiness import assess_readiness
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path);args=p.parse_args()
result=assess_readiness(ROOT,json.loads((ROOT/'registry/pilot_studies.json').read_text()))
if args.output:write_new_json(args.output,result)
print(json.dumps(result,indent=2))
raise SystemExit(0 if result['ready'] else 2)
