"""Generic immutable candidate fits, with explicit incomplete-batch status."""
import json
from pathlib import Path
import shutil

from .artifacts import sha256_file, write_new_json, utc_now
from .reference import assemble_candidate_packet, compare_reference_tables
from .runtime import load_verified_runtime
from .studies import validate_packet, files_by_role
from .tools import TaskTools

ROOT=Path(__file__).resolve().parents[2]


def render_starter(contract):
    script=(ROOT/'scripts/starter_generic.R.in').read_text()
    factors='\n'.join(f'sample_data${t["name"]} <- factor(sample_data${t["name"]})'
                      for t in contract['covariates'] if t['kind']=='categorical' and t['name']!='condition')
    for key,value in {'A':json.dumps(contract['condition_a']),'B':json.dumps(contract['condition_b']),
                      'DESIGN':contract['design'],'FACTORS':factors}.items():
        script=script.replace('@@'+key+'@@',value)
    return script


def batch_status(expected_studies, reports):
    missing=[sid for sid in expected_studies if sid not in reports]
    failed=[sid for sid,r in reports.items() if r.get('status')!='candidate_ready_for_independent_review']
    return {'status':'candidates_ready_for_independent_review' if not missing and not failed and expected_studies else 'incomplete',
            'missing':missing,'not_ready':failed,'reports':reports,'scientific_approval':False}


def prepare_reference(packet_path, runtime_path, output, execute=False):
    packet_path,output=Path(packet_path).resolve(),Path(output).resolve()
    packet=validate_packet(packet_path,require_review=False);roles=files_by_role(packet,packet_path.parent)
    required={'counts','samples','reference_spec','analysis_contract','annotation'}
    if not required<=roles.keys():raise ValueError('Candidate lacks required staged inputs')
    plan={'study_id':packet['study_id'],'status':'dry_run','created_at':utc_now(),
          'source_packet_sha256':sha256_file(packet_path),'runtime':str(runtime_path),
          'purpose':'candidate_reference_not_human_approval','scientific_execution_authorized':False}
    if not execute:return plan
    runtime=load_verified_runtime(runtime_path)
    output.mkdir(parents=True,exist_ok=False);write_new_json(output/'plan.json',plan)
    stage='snapshot'
    try:
        inputs=output/'input';work=output/'work';inputs.mkdir();work.mkdir()
        for role,name in [('counts','counts.tsv'),('samples','samples.tsv'),('reference_spec','analysis.dcf')]:
            shutil.copyfile(roles[role],inputs/name)
            if sha256_file(inputs/name)!=sha256_file(roles[role]):raise ValueError('Source changed while copying')
        for name in ('reference_deseq2.R','check_generic_reference.R'):shutil.copyfile(ROOT/'scripts'/name,work/name)
        (work/'starter.R').write_text(render_starter(json.loads(roles['analysis_contract'].read_text())))
        write_new_json(output/'source_hashes.json',{'packet':plan['source_packet_sha256'],
            'inputs':{p.name:sha256_file(p) for p in inputs.iterdir()},'scripts':{p.name:sha256_file(p) for p in work.iterdir()},
            'runtime_manifest':sha256_file(runtime_path)})
        engine=TaskTools(inputs,work,{**runtime,'code_timeout_seconds':3600})
        jobs=[('reference_fit','reference_deseq2.R',['/input/counts.tsv','/input/samples.tsv','/input/analysis.dcf','/work/reference-fit']),
              ('starter_fit','starter.R',['/input/counts.tsv','/input/samples.tsv','/work/starter-fit']),
              ('checks','check_generic_reference.R',['/input/counts.tsv','/input/samples.tsv','/input/analysis.dcf','/work/reference-fit','/work/checks.json'])]
        for stage,script,args in jobs:
            print(f'{packet["study_id"]}: {stage} (unapproved candidate)',flush=True)
            log=output/'logs'/stage;log.mkdir(parents=True)
            action={'action':'run_code','path':'work/'+script,'args':args};write_new_json(log/'request.json',action)
            response=engine.dispatch(action);write_new_json(log/'response.json',response)
            (log/'stdout.txt').write_text(response.get('stdout',''));(log/'stderr.txt').write_text(response.get('stderr',''))
            if response.get('returncode')!=0 or response.get('infrastructure_error'):raise RuntimeError(f'{stage} failed; see {log}')
        stage='compare'
        comparison=compare_reference_tables(work/'reference-fit/results.tsv',work/'starter-fit/results.tsv')
        write_new_json(output/'starter_comparison.json',comparison)
        if not comparison['pass']:raise ValueError('Standalone starter/reference disagreement')
        if sha256_file(packet_path)!=plan['source_packet_sha256']:raise ValueError('Packet changed during execution')
        validate_packet(packet_path,require_review=False)
        # A portable copy of verified evidence; the original runtime record remains untouched.
        shutil.copyfile(runtime['runtime_probe']['path'],output/'runtime_probe.json')
        portable={**runtime,'runtime_probe':{**runtime['runtime_probe'],'path':'runtime_probe.json'}}
        write_new_json(output/'runtime_manifest.json',portable)
        extras={'reference_results':work/'reference-fit/results.tsv','reference_filter':work/'reference-fit/filter.tsv',
                'reference_session':work/'reference-fit/sessionInfo.txt','reference_summary':work/'reference-fit/fit_summary.txt',
                'starter_script':work/'starter.R','reference_script':work/'reference_deseq2.R',
                'computational_check_script':work/'check_generic_reference.R','computational_checks':work/'checks.json',
                'starter_comparison':output/'starter_comparison.json','runtime_manifest':output/'runtime_manifest.json',
                'runtime_probe':output/'runtime_probe.json'}
        candidate=assemble_candidate_packet(packet_path,extras,output/'packet')
        result={**plan,'status':'candidate_ready_for_independent_review','packet_path':str(candidate),
                'packet_sha256':sha256_file(candidate),'review_status':'pending'}
    except (OSError,ValueError,KeyError,RuntimeError) as exc:
        result={**plan,'status':'failed','failed_stage':stage,'error':str(exc)}
    write_new_json(output/'status.json',result)
    return result
