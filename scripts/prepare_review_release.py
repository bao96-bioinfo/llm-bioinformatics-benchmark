#!/usr/bin/env python3
"""Prepare selected supplementary references and optional numeric-ID retry; no model calls."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import write_new_json,sha256_file
from ai4de.challenges import challenge_inputs,challenge_protocol,build_analysis_case,omitted_pairing_cases
from ai4de.reference_batch import prepare_reference
from ai4de.reference import assemble_candidate_packet
from ai4de.runtime import load_verified_runtime
from ai4de.protocol import load_protocol
from ai4de.studies import validate_packet,files_by_role
from ai4de.scenarios import build_cases


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--execute',action='store_true');p.add_argument('--initial-batch',type=Path,default=ROOT/'data/references/pilot-candiate-001')
    p.add_argument('--study',action='append',help='Prepare only selected studies; reuse completed releases for other domains')
    p.add_argument('--skip-corrected-check',action='store_true',help='Do not repeat the already successful GSE184233 retry')
    args=p.parse_args();registry=json.loads((ROOT/'registry/pilot_studies.json').read_text());core=load_protocol(ROOT/'configs/clean_rerun.json')
    if args.study and not set(args.study)<={s['study_id'] for s in registry['studies']}:raise ValueError('Unknown selected study')
    subset=[sid for sid in registry['proposed_conventional_subset'] if not args.study or sid in args.study]
    protocol=challenge_protocol(core);pairing=challenge_protocol(core,True)
    plan={'model_calls':0,'corrected_check_study':None if args.skip_corrected_check else 'GSE184233','supplementary_subset':subset,
          'supplementary_variants':list(c['id'] for c in protocol['conditions']),
          'fresh_fit_variants':['contrast_reversal','row_order','reduced_replication'],
          'missing_domains':registry['proposed_conventional_missing_domains'],'execute':args.execute}
    if not args.execute:print(json.dumps(plan,indent=2));return 0
    load_verified_runtime(args.runtime);args.output.mkdir(parents=True,exist_ok=False);write_new_json(args.output/'plan.json',plan)
    correction=None
    if not args.skip_corrected_check:
        corrected=next(s for s in registry['studies'] if s['study_id']=='GSE184233')
        correction=prepare_reference(ROOT/corrected['staged_packet'],args.runtime,args.output/'GSE184233',execute=True)
        if correction['status']=='candidate_ready_for_independent_review':
            build_cases(correction['packet_path'],args.output/'GSE184233/review-cases',core,preview=True)
    reports={};omitted={}
    for study in registry['studies']:
        sid=study['study_id']
        if args.study and sid not in args.study:continue
        base=(ROOT/study['candidate_packet'] if study.get('candidate_packet') else args.initial_batch/sid/'packet/packet.json')
        if not base.exists():continue
        packet=validate_packet(base,require_review=False)
        if packet.get('n_pairs'):
            cases=omitted_pairing_cases(base,pairing,args.output/'omitted-pairing'/sid,preview=True)
            omitted[sid]={'n_cases':len(cases),'status':'candidate_preview_pending_review'}
        if sid not in subset:continue
        destination=args.output/'supplementary'/sid
        transformed=challenge_inputs(base,destination/'inputs');roles=files_by_role(packet,base.parent);cases=[];statuses={}
        for cid in transformed:
            candidate=None;structural=transformed[cid]['reference_kind']=='structural_nonidentifiability'
            if cid=='unchanged':candidate=base;statuses[cid]={'status':'existing_fresh_candidate_reused_as_unchanged_control'}
            elif structural:
                checks=destination/'inputs'/cid/'structural_checks.json'
                write_new_json(checks,{'status':'structural_nonidentifiability_verified_pending_independent_review',
                    'reason':transformed[cid]['rank_issue'],'source_study_defect_claim':False,
                    'counts_sha256':sha256_file(destination/'inputs'/cid/'counts.tsv')})
                candidate=assemble_candidate_packet(destination/'inputs'/cid/'packet.json',
                    {'computational_checks':checks,'feature_selection_reference':roles['reference_results']},destination/'references'/cid/'packet')
                statuses[cid]={'status':'structural_candidate_pending_review'}
            else:
                result=prepare_reference(destination/'inputs'/cid/'packet.json',args.runtime,destination/'references'/cid,execute=True)
                statuses[cid]=result
                if result['status']=='candidate_ready_for_independent_review':candidate=Path(result['packet_path'])
            if candidate:
                cases.append(build_analysis_case(candidate,protocol,cid,destination/'review-cases'/cid,preview=True,
                                                 structural=structural,features_from=roles['reference_results']))
        write_new_json(destination/'review-cases/eligibility.json',{'study_id':sid,'domain':packet['domain'],'role':packet['role'],
            'cases':cases,'excluded':[{'condition_id':cid,'reason':r} for cid,r in statuses.items() if r.get('status')=='failed']})
        reports[sid]=statuses
    write_new_json(args.output/'supplementary_protocol.json',protocol);write_new_json(args.output/'omitted_pairing_protocol.json',pairing)
    success=(correction is None or correction['status']=='candidate_ready_for_independent_review') and len(reports)==len(subset) and all(
        r.get('status')!='failed' for rows in reports.values() for r in rows.values())
    result={'status':'available_candidates_prepared' if success else 'incomplete','corrected_reference':correction,
            'supplementary':reports,'omitted_pairing':omitted,'missing_domains':plan['missing_domains'],
            'full_pilot_ready':False,'independent_approval':False}
    write_new_json(args.output/'status.json',result);print(json.dumps(result,indent=2));return 0 if success else 2

if __name__=='__main__':raise SystemExit(main())
