#!/usr/bin/env python3
"""Rebuild supplementary previews with fixed base-study targets; no fits or model calls."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file,write_new_json
from ai4de.challenges import challenge_protocol,build_analysis_case
from ai4de.protocol import load_protocol
from ai4de.scenarios import read_results
from ai4de.statistics import evidence_decision
from ai4de.studies import validate_packet,files_by_role


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--release',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();registry=json.loads((ROOT/'registry/pilot_studies.json').read_text())
    protocol=challenge_protocol(load_protocol(ROOT/'configs/clean_rerun.json'))
    args.output.mkdir(parents=True,exist_ok=False);reports={}
    for study in registry['studies']:
        sid=study['study_id'];variants=args.release/'supplementary'/sid/'references'
        if not variants.exists():continue
        base=ROOT/study['candidate_packet'];packet=validate_packet(base,False);roles=files_by_role(packet,base.parent)
        base_rows={r['feature_id']:r for r in read_results(roles['reference_results'])};checks={};cases=[]
        for condition in protocol['conditions']:
            cid=condition['id'];path=base if cid=='unchanged' else variants/cid/'packet/packet.json'
            variant=validate_packet(path,False);vroles=files_by_role(variant,path.parent)
            structural=cid in ('missing_group','complete_confounding')
            case=build_analysis_case(path,protocol,cid,args.output/sid/cid,preview=True,structural=structural,features_from=roles['reference_results'])
            cases.append(case)
            if cid in ('row_order','contrast_reversal'):
                transformed={r['feature_id']:r for r in read_results(vroles['reference_results'])}
                differences=[];missing=[];maximum={k:0 for k in ('log2_fold_change','p_value','adjusted_p_value')}
                for fid in sorted(base_rows.keys()&transformed.keys()):
                    a=base_rows[fid];b=dict(transformed[fid])
                    if cid=='contrast_reversal' and b['log2_fold_change'] is not None:b['log2_fold_change']=-b['log2_fold_change']
                    if evidence_decision(a['log2_fold_change'],a['adjusted_p_value'])!=evidence_decision(b['log2_fold_change'],b['adjusted_p_value']):differences.append(fid)
                    for key in maximum:
                        if (a[key] is None)!=(b[key] is None):missing.append({'feature_id':fid,'field':key})
                        elif a[key] is not None:maximum[key]=max(maximum[key],abs(a[key]-b[key]))
                checks[cid]={'same_feature_set':base_rows.keys()==transformed.keys(),'decision_mismatches':differences,
                    'missingness_mismatches':missing,'max_absolute_numeric_difference':maximum,
                    'base_sha256':sha256_file(roles['reference_results']),'variant_sha256':sha256_file(vroles['reference_results']),
                    'interpretation':'Fresh refits may differ numerically after row permutation or factor reparameterization. Exact bytes are not assumed invariant; inspect decisions and near-threshold values independently.'}
        write_new_json(args.output/sid/'eligibility.json',{'study_id':sid,'domain':packet['domain'],'role':packet['role'],'cases':cases,'excluded':[]})
        reports[sid]=checks
    write_new_json(args.output/'protocol.json',protocol)
    write_new_json(args.output/'reference_comparisons.json',{'status':'candidate_checks_recorded_pending_independent_review','fixed_targets':True,'studies':reports,'model_calls':0})
    print(json.dumps({'studies':list(reports),'output':str(args.output),'model_calls':0}));return 0


if __name__=='__main__':raise SystemExit(main())
