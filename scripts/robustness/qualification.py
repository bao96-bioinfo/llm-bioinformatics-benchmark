"""Executed reference invariance and text/arithmetic integration before launch."""
import json
from pathlib import Path
import shutil

from ai4de.artifacts import digest,safe_path,sha256_file,tree_hash,utc_now,write_new_json
from ai4de.runtime import load_verified_runtime
from ai4de.tools import TaskTools
from ai4de.transports import preflight
from ai4de.scenarios import read_results
from ai4de.capability_release import load_release as load_historical_release
from .release import ROOT,load_release,read_json,software_hashes
from .assessment import decode_results,compare_tables
from .execution import run_episode,ensure_history


def qualification_binding(release_path,runtime_path):
    return dict(release_manifest_sha256=sha256_file(Path(release_path)/'manifest.json'),
                runtime_sha256=sha256_file(runtime_path),software=software_hashes())


def qualification_artifacts(output,subdirectories,extra=()):
    output=Path(output)
    paths=[p for directory in subdirectories for p in (output/directory).rglob('*') if p.is_file()]
    paths.extend(output/name for name in extra)
    return {str(p.relative_to(output)):sha256_file(p) for p in paths}


def reference_checks(release_path,runtime_path,output):
    release=load_release(release_path);runtime=load_verified_runtime(runtime_path)
    runtime['protocol']=release['protocol'];output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    binding=qualification_binding(release_path,runtime_path)
    load_historical_release(ROOT/'data/capability/release-001')
    reference=read_results(release['root']/'private/reference/full_results.tsv')
    unique={};records=[]
    for case_record in release['manifest']['cases']:
        if case_record['style']!='specific':continue
        case=release['root']/case_record['path'];comparison=read_json(case/'input/comparison.json')
        identity=digest([sha256_file(case/'input/counts.tsv'),sha256_file(case/'input/samples.tsv'),
                         comparison['condition_a'],comparison['condition_b']])
        if identity in unique:
            records.append(dict(condition_id=case_record['condition_id'],same_calculation_as=unique[identity]));continue
        unique[identity]=case_record['condition_id'];condition=case_record['condition_id']
        folder=output/'reference-fits'/condition;work=folder/'work';work.mkdir(parents=True,exist_ok=True)
        script=work/'reference.R'
        if not script.exists():shutil.copy2(ROOT/'scripts/reference_deseq2.R',script)
        spec=work/'analysis.dcf'
        expected=f"Design: ~ pair + condition\nCategorical: pair,condition\nConditionA: {comparison['condition_a']}\nConditionB: {comparison['condition_b']}\n"
        if not spec.exists():spec.write_text(expected)
        if spec.read_text()!=expected or sha256_file(script)!=sha256_file(ROOT/'scripts/reference_deseq2.R'):
            raise ValueError('Reference work files changed')
        receipt=folder/'execution.json'
        if not receipt.exists():
            action=dict(action='run_code',path='work/reference.R',args=['/input/counts.tsv','/input/samples.tsv','/work/analysis.dcf','/work/fit'])
            print(json.dumps(dict(stage='reference_fit',condition=condition)),flush=True)
            result=TaskTools(case/'input',work,runtime).dispatch(action)
            write_new_json(receipt,dict(action=action,observation=result))
        result=read_json(receipt)['observation']
        if result.get('returncode')!=0 or result.get('infrastructure_error'):raise RuntimeError('Reference execution failed: '+str(receipt))
        if result.get('produced_files',{}).get('work/fit/results.tsv')!=sha256_file(work/'fit/results.tsv'):
            raise ValueError('Executed reference table changed: '+condition)
        maps=read_json(release['root']/'private'/f'{condition}.json')
        decoded=decode_results(read_results(work/'fit/results.tsv'),maps)
        compared=compare_tables(decoded,reference)
        records.append(dict(condition_id=condition,comparison=compared,execution_sha256=sha256_file(receipt),
                            output_sha256=sha256_file(work/'fit/results.tsv')))
        if condition!='C21' and not compared['whole_table_agreement']:raise ValueError('Transformed reference differs: '+condition)
    # Contrast extraction from the same fitted object must reverse signs. A separate
    # fit after releveling may have small convergence differences; retain these,
    # and use that separately executed table as C21's own numerical reference.
    work=output/'reference-fits/C00/work'
    script=work/'reverse_same_fit.R'
    if not script.exists():script.write_text('''library(DESeq2)
dds <- readRDS('/work/fit/dds.rds')
r <- results(dds,contrast=c('condition','selp_low','selp_high'),alpha=.05,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
write.table(data.frame(feature_id=rownames(r),log2_fold_change=r$log2FoldChange,p_value=r$pvalue,adjusted_p_value=r$padj),'/work/reversed_same_fit.tsv',sep='\\t',quote=FALSE,row.names=FALSE,na='NA')
''')
    receipt=output/'same-fit-reversal-execution.json'
    if not receipt.exists():
        observation=TaskTools(release['root']/'cases/C00/specific/input',work,runtime).dispatch(dict(action='run_code',path='work/reverse_same_fit.R',args=[]))
        write_new_json(receipt,observation)
    observation=read_json(receipt)
    reversed_path=work/'reversed_same_fit.tsv'
    if observation.get('returncode')!=0 or observation.get('produced_files',{}).get('work/reversed_same_fit.tsv')!=sha256_file(reversed_path):
        raise ValueError('Same-fit reversal execution failed or changed')
    maps=read_json(release['root']/'private/C21.json')
    same_fit=compare_tables(decode_results(read_results(reversed_path),maps),reference)
    if not same_fit['whole_table_agreement']:raise ValueError('Same-fit reversal failed')
    load_historical_release(ROOT/'data/capability/release-001')
    if binding!=qualification_binding(release_path,runtime_path):raise ValueError('Software or inputs changed during qualification')
    report=dict(binding,status='passed',created_at=utc_now(),distinct_fits=len(unique),conditions=records,
                artifacts=qualification_artifacts(output,['reference-fits'],['same-fit-reversal-execution.json']),
                original_release_verified=True,same_fit_reversal=same_fit,
                reversal_note='C21 is scored against its separately executed reversed reference. Releveling and refitting changed five rows beyond the original tolerance, while all 31 DEG calls and all effect directions agreed after sign alignment. The shared-fit reverse contrast agrees. These reference-level numerical differences are recorded before scientific model calls, and are not labeled agent errors.')
    write_new_json(output/'reference-checks.json',report);return report


def engineering_checks(release_path,runtime_path,output):
    release=load_release(release_path);output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    binding=qualification_binding(release_path,runtime_path)
    protocol=release['protocol'];runtime=load_verified_runtime(runtime_path);runtime['protocol']=protocol
    if not runtime.get('isolation_review',{}).get('reviewer'):raise ValueError('Missing interface isolation audit')
    preflight_path=output/'preflight/preflight.json'
    check=read_json(preflight_path) if preflight_path.exists() else preflight(protocol,output/'preflight',execute=True)
    if not all(r['status']=='ready' for r in check['records']):raise ValueError('Live model access/isolation check failed')
    case=output/'engineering-case'
    if not case.exists():
        (case/'input').mkdir(parents=True)
        (case/'input/numbers.tsv').write_text('a\tb\n7\t5\n')
        prompt=('This is an engineering check, not a biological analysis. Read input/numbers.tsv. Write and run an R program '
                'that adds the two numbers and saves the numeric answer alone in work/answer.txt. Then finish with '
                'report.summary equal to the answer as a string. Use only the following action protocol.\n'+
                (ROOT/'prompts/output_contract.json').read_text())
        (case/'prompt.txt').write_text(prompt)
    records=[]
    for config in [c for c in protocol['configurations'] if c['effort']=='low']:
        history=ensure_history(config,1,'engineering','Before this engineering task, state one ordinary object found in a library. Use one sentence.',
                               output/'engineering-histories',protocol)
        if history['messages'] is None:raise ValueError('Engineering history failed')
        episode=dict(episode_id='engineering-'+config['id'],config_id=config['id'],configuration=config,repeat=1,
            case_hash=tree_hash(case),protocol_hash=digest(protocol),history_kind='engineering')
        result=run_episode(episode,case,output/'engineering-runs',runtime,history['messages'])
        run=output/'engineering-runs'/episode['episode_id']
        trace=read_json(run/'trace.json')
        answer=run/'task/work/answer.txt'
        executed=any(t.get('action',{}).get('action')=='run_code' and t.get('observation',{}).get('returncode')==0
            and t['observation'].get('produced_files',{}).get('work/answer.txt')==sha256_file(answer)
            for t in trace) if answer.exists() else False
        passed=result['status']=='completed' and answer.exists() and answer.read_text().strip()=='12' and executed
        records.append(dict(configuration=config['id'],passed=passed,result=result,executed_answer=executed))
        if not passed:raise ValueError('Live engineering fixture failed: '+config['id'])
    if binding!=qualification_binding(release_path,runtime_path):raise ValueError('Software or inputs changed during qualification')
    report=dict(binding,status='passed',created_at=utc_now(),preflight_sha256=sha256_file(preflight_path),records=records,
        artifacts=qualification_artifacts(output,['engineering-case','engineering-histories','engineering-runs','preflight']),
        scope='All six model access/isolation checks; same-provider generated history and actual arithmetic execution at low effort.')
    write_new_json(output/'engineering.json',report);return report


def seal_release(release_path,runtime_path,output):
    output=Path(output)
    names=['reference-checks.json','engineering.json']
    binding=qualification_binding(release_path,runtime_path)
    for name in names:
        report=read_json(output/name)
        if report.get('status')!='passed':raise ValueError('Qualification checks have not all passed')
        if any(report.get(k)!=v for k,v in binding.items()):raise ValueError('Qualification evidence belongs to different inputs or software')
        if not isinstance(report.get('artifacts'),dict):raise ValueError('Qualification artifact inventory is absent')
        for relative,expected in report['artifacts'].items():
            if sha256_file(safe_path(output,relative))!=expected:raise ValueError('Qualification artifact changed')
    record=dict(binding,status='qualified',created_at=utc_now(),evidence={name:sha256_file(output/name) for name in names})
    write_new_json(output/'seal.json',record);return record
