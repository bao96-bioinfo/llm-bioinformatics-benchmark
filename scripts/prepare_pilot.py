#!/usr/bin/env python3
"""Prepare the available pilot candidates in one batch. Makes no model calls."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import write_new_json,sha256_file,utc_now
from ai4de.reference_batch import prepare_reference,batch_status
from ai4de.runtime import load_verified_runtime,prepare_runtime
from ai4de.studies import validate_packet
from ai4de.protocol import load_protocol
from ai4de.scenarios import build_cases


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',type=Path,default=ROOT/'registry/pilot_studies.json')
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--verify-runtime-from',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--study',action='append',help='Run selected studies only; full-pilot readiness still requires every study')
    args=parser.parse_args();registry=json.loads(args.registry.read_text())
    all_jobs=[s for s in registry['studies'] if s.get('staged_packet') and s['role']=='pilot_new']
    if args.study and not set(args.study)<={s['study_id'] for s in all_jobs}:raise ValueError('Unknown staged study')
    jobs=[s for s in all_jobs if not args.study or s['study_id'] in args.study]
    for study in jobs:validate_packet(ROOT/study['staged_packet'],require_review=False)
    plan={'status':'dry_run','created_at':utc_now(),'registry_sha256':sha256_file(args.registry),
          'studies':[{'study_id':s['study_id'],'packet_sha256':sha256_file(ROOT/s['staged_packet'])} for s in jobs],
          'missing_slots':registry['missing_slots'],'model_calls':0}
    if not args.execute:print(json.dumps(plan,indent=2));return 0
    if args.output.exists():raise FileExistsError('Use a new batch output directory; existing results are immutable')
    if args.verify_runtime_from:
        if args.runtime.name!='runtime.json':raise ValueError('--runtime must end in runtime.json')
        prepared=prepare_runtime(args.runtime.parent,execute=True,reuse_build=args.verify_runtime_from)
        if prepared['status']!='ready':print(json.dumps(prepared,indent=2));return 2
    load_verified_runtime(args.runtime)
    args.output.mkdir(parents=True);write_new_json(args.output/'plan.json',plan)
    reports={};protocol=load_protocol(ROOT/'configs/clean_rerun.json')
    for study in jobs:
        sid=study['study_id']
        result=prepare_reference(ROOT/study['staged_packet'],args.runtime,args.output/sid,execute=True)
        if result['status']=='candidate_ready_for_independent_review':
            try:
                cases=build_cases(result['packet_path'],args.output/sid/'review-cases',protocol,preview=True)
                result={**result,'n_preview_conditions':len(cases)}
            except (ValueError,OSError,KeyError) as exc:result={**result,'status':'preview_failed','error':str(exc)}
        reports[sid]=result
        print(json.dumps({'study_id':sid,'status':result['status']}),flush=True)
    available=batch_status([s['study_id'] for s in jobs],reports)
    summary={**available,'missing_source_slots':registry['missing_slots'],
             'other_studies_not_run_in_this_batch':[s['study_id'] for s in all_jobs if s not in jobs],
             'complete_pilot_ready':available['status']=='candidates_ready_for_independent_review' and not registry['missing_slots'] and len(jobs)==len(all_jobs),
             'independent_approval':False}
    write_new_json(args.output/'status.json',summary);print(json.dumps(summary,indent=2))
    return 0 if available['status']=='candidates_ready_for_independent_review' else 2

if __name__=='__main__':raise SystemExit(main())
