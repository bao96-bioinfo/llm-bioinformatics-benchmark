#!/usr/bin/env python3
"""Fresh candidate fits and an unapproved analyst packet; no model calls."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file, utc_now, write_new_json
from ai4de.protocol import load_protocol
from ai4de.reference import assemble_candidate_packet, compare_reference_tables
from ai4de.runtime import load_verified_runtime, prepare_runtime
from ai4de.scenarios import build_cases
from ai4de.studies import validate_packet, files_by_role
from ai4de.tools import TaskTools


def prepare(runtime_path, output, execute=False):
    output=Path(output).resolve()
    study_path=ROOT/'data/studies/GSE103001/packet.json'
    annotation_dir=ROOT/'data/annotation/GSE103001-ensembl75-v1'
    study=validate_packet(study_path,require_review=False)
    roles=files_by_role(study,study_path.parent)
    annotation=json.loads((annotation_dir/'annotation_provenance.json').read_text())
    if annotation['counts_sha256']!=sha256_file(roles['counts']): raise ValueError('Annotation belongs to different counts')
    if annotation['annotation_sha256']!=sha256_file(annotation_dir/'annotation.tsv'): raise ValueError('Annotation hash changed')
    plan={'status':'dry_run','purpose':'candidate_reference_not_scientific_model_results','study_id':'GSE103001',
          'cohort':'44 deposited samples, 22 paired patients; independent source/design review pending',
          'runtime':str(runtime_path),'output':str(output),'created_at':utc_now()}
    if not execute: return plan
    runtime=load_verified_runtime(runtime_path)
    if output.exists(): raise FileExistsError(output)
    output.mkdir(parents=True)
    write_new_json(output/'plan.json',plan)
    stage='snapshot_inputs'
    try:
        source_packet_hash=sha256_file(study_path)
        runtime_hash=sha256_file(runtime_path)
        annotation_record_hash=sha256_file(annotation_dir/'annotation_provenance.json')
        inputs=output/'input'; work=output/'work';inputs.mkdir();work.mkdir()
        for role,name in [('counts','counts.tsv'),('samples','samples.tsv'),('reference_spec','analysis.dcf')]:
            shutil.copyfile(roles[role],inputs/name)
            if sha256_file(inputs/name)!=sha256_file(roles[role]): raise ValueError('Input changed during snapshot')
        for name in ('reference_deseq2.R','starter_wenric.R','check_reference.R'):
            shutil.copyfile(ROOT/'scripts'/name,work/name)
        write_new_json(output/'source_hashes.json',{'study_packet':sha256_file(study_path),
            'runtime_manifest':sha256_file(runtime_path),'inputs':{p.name:sha256_file(p) for p in inputs.iterdir()},
            'scripts':{p.name:sha256_file(p) for p in work.iterdir()}})
        # Trusted reference preparation may take longer than a scored agent action.
        tools=TaskTools(inputs,work,{**runtime,'code_timeout_seconds':3600})
        jobs=[('reference_fit','reference_deseq2.R',['/input/counts.tsv','/input/samples.tsv','/input/analysis.dcf','/work/reference-fit']),
              ('starter_fit','starter_wenric.R',['/input/counts.tsv','/input/samples.tsv','/work/starter-fit']),
              ('computational_checks','check_reference.R',['/input/counts.tsv','/input/samples.tsv','/work/reference-fit','/work/checks.json'])]
        for stage,script,arguments in jobs:
            print(f'Running {stage}; outputs remain candidate analyses.',flush=True)
            action={'action':'run_code','path':'work/'+script,'args':arguments}
            log=output/'logs'/stage;log.mkdir(parents=True)
            write_new_json(log/'request.json',action)
            result=tools.dispatch(action)
            write_new_json(log/'response.json',result)
            (log/'stdout.txt').write_text(result.get('stdout',''))
            (log/'stderr.txt').write_text(result.get('stderr',''))
            if result.get('returncode')!=0 or result.get('infrastructure_error'):
                raise RuntimeError(f'{stage} failed; inspect {log}')
        stage='compare_starter'
        comparison=compare_reference_tables(work/'reference-fit/results.tsv',work/'starter-fit/results.tsv')
        write_new_json(output/'starter_comparison.json',comparison)
        if not comparison['pass']: raise ValueError('Reference/starter disagreement; do not approve this candidate')
        stage='assemble_packet'
        if sha256_file(study_path)!=source_packet_hash or sha256_file(runtime_path)!=runtime_hash:
            raise ValueError('Study/runtime manifest changed during fitting')
        if (sha256_file(annotation_dir/'annotation_provenance.json')!=annotation_record_hash
            or sha256_file(annotation_dir/'annotation.tsv')!=annotation['annotation_sha256']):
            raise ValueError('Annotation changed during fitting')
        validate_packet(study_path,require_review=False)
        for role,name in [('counts','counts.tsv'),('samples','samples.tsv'),('reference_spec','analysis.dcf')]:
            if sha256_file(inputs/name)!=sha256_file(roles[role]): raise ValueError('Original inputs changed during fitting')
        extras={'reference_results':work/'reference-fit/results.tsv','annotation':annotation_dir/'annotation.tsv',
                'annotation_provenance':annotation_dir/'annotation_provenance.json','starter_script':work/'starter_wenric.R',
                'reference_script':work/'reference_deseq2.R','reference_dds':work/'reference-fit/dds.rds',
                'reference_filter':work/'reference-fit/filter.tsv','reference_session':work/'reference-fit/sessionInfo.txt',
                'reference_summary':work/'reference-fit/fit_summary.txt','computational_checks':work/'checks.json',
                'starter_comparison':output/'starter_comparison.json','runtime_manifest':Path(runtime_path),
                'runtime_probe':Path(runtime['runtime_probe']['path']),
                'source_review':ROOT/'docs/research/wenric-reference-review.md'}
        candidate=assemble_candidate_packet(study_path,extras,output/'packet')
        stage='review_preview'
        cases=build_cases(candidate,output/'review-cases',load_protocol(ROOT/'configs/clean_rerun.json'),preview=True)
        result={**plan,'status':'candidate_ready_for_independent_review','packet_path':str(candidate),
                'packet_sha256':sha256_file(candidate),'n_preview_conditions':len(cases),
                'scientific_execution_authorized':False,'review_status':'pending'}
    except (OSError,ValueError,KeyError,RuntimeError,subprocess.SubprocessError) as exc:
        result={**plan,'status':'failed','failed_stage':stage,'error':str(exc)}
    write_new_json(output/'status.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--verify-runtime-from',type=Path,help='Recheck an existing build into the new runtime directory before fitting')
    args=parser.parse_args()
    if args.verify_runtime_from:
        if args.runtime.name!='runtime.json': parser.error('--runtime must end in runtime.json when verifying a build')
        runtime_report=prepare_runtime(args.runtime.parent,args.execute,args.verify_runtime_from)
        print(json.dumps(runtime_report,indent=2))
        if runtime_report['status']=='failed': return 2
    result=prepare(args.runtime,args.output,args.execute)
    print(json.dumps(result,indent=2))
    return 2 if result['status']=='failed' else 0

if __name__=='__main__': raise SystemExit(main())
