#!/usr/bin/env python3
"""Acquire exact source bytes for a curated study; no models, fits or automatic approval."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import uuid
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file,write_new_json,utc_now
from ai4de.acquisition import original_symbol_codebook
from ai4de.staging import stage_study


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--spec',type=Path,required=True)
    p.add_argument('--execute',action='store_true');p.add_argument('--stage-output',type=Path)
    p.add_argument('--record',type=Path);args=p.parse_args();spec_path=args.spec.resolve();spec=json.loads(spec_path.read_text())
    overrides=json.loads((ROOT/'registry/source-retrieval.json').read_text())['overrides'];plan=[]
    for source in spec['sources']:
        destination=(spec_path.parent/source['path']).resolve();destination.relative_to(ROOT)
        override=overrides.get(source['sha256'],{})
        plan.append({**source,**override,'destination':str(destination.relative_to(ROOT))})
    report={'purpose':'source_acquisition_not_enrollment','study_id':spec['study_id'],'created_at':utc_now(),'sources':plan,'execute':args.execute}
    if not args.execute:print(json.dumps(report,indent=2));return 0
    if args.record is None:raise ValueError('--execute requires a new --record JSON path')
    if args.record.exists():raise FileExistsError(args.record)
    for item in plan:
        destination=ROOT/item['destination']
        if destination.exists():
            if sha256_file(destination)!=item['sha256']:raise ValueError('Existing source differs; preserve it and investigate: '+item['destination'])
            item['action']='existing_bytes_verified';continue
        destination.parent.mkdir(parents=True,exist_ok=True);temporary=destination.with_name(destination.name+'.download-'+uuid.uuid4().hex)
        if item.get('transformation')=='original_symbol_codebook':
            parent=ROOT/item['source_path']
            if sha256_file(parent)!=item['source_sha256']:raise ValueError('Derived codebook source changed')
            original_symbol_codebook(parent,temporary)
        else:
            subprocess.run(['curl','--fail','--silent','--show-error','--location','--max-time','300',item.get('download_url',item['url']),'-o',str(temporary)],check=True)
        if sha256_file(temporary)!=item['sha256']:raise ValueError('Downloaded/derived bytes differ; original attempt retained at '+str(temporary))
        temporary.rename(destination);item['action']='retrieved_and_hash_verified'
    report['status']='source_bytes_verified';write_new_json(args.record,report)
    if args.stage_output:report['staged_packet']=str(stage_study(spec_path,args.stage_output))
    print(json.dumps({'study_id':spec['study_id'],'status':report['status'],'record':str(args.record),'staged_packet':report.get('staged_packet')},indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
