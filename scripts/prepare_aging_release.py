#!/usr/bin/env python3
"""Compute the final three aging candidates and their prespecified extra checks; no model calls."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file,write_new_json


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--execute',action='store_true');args=p.parse_args()
    registry_path=ROOT/'registry/pilot_studies.json';registry=json.loads(registry_path.read_text())
    studies=[s['study_id'] for s in registry['studies'] if s['domain']=='aging_senescence' and s['role']=='pilot_new']
    if len(studies)!=3:raise ValueError('Three staged aging studies are required')
    selected=[item for sid in studies for item in ('--study',sid)]
    commands=[
        [sys.executable,str(ROOT/'scripts/prepare_pilot.py'),'--runtime',str(args.runtime),'--output',str(args.output/'base'),*selected],
        [sys.executable,str(ROOT/'scripts/prepare_review_release.py'),'--runtime',str(args.runtime),'--output',str(args.output/'extra'),
         '--initial-batch',str(args.output/'base'),'--skip-corrected-check',*selected]]
    plan={'studies':studies,'model_calls':0,'registry_sha256':sha256_file(registry_path),'commands':commands,'execute':args.execute}
    if not args.execute:print(json.dumps(plan,indent=2));return 0
    args.output.mkdir(parents=True,exist_ok=False);write_new_json(args.output/'plan.json',plan)
    for command in commands:
        result=subprocess.run([*command,'--execute'],cwd=ROOT)
        if result.returncode:
            write_new_json(args.output/'status.json',{'status':'incomplete','failed_command':command,'returncode':result.returncode,'model_calls':0});return 2
    if sha256_file(registry_path)!=plan['registry_sha256']:raise ValueError('Registry changed during batch; inspect preserved outputs')
    result={'status':'aging_candidates_prepared_pending_independent_review','studies':studies,'model_calls':0,'independent_approval':False}
    write_new_json(args.output/'status.json',result);print(json.dumps(result,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
