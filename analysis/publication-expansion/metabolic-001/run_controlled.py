"""Run a named, immutable source-informed calculation in the pinned runtime."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from ai4de.artifacts import utc_now, sha256_file, write_new_json
from ai4de.runtime import load_verified_runtime
from instruction_study.qualification import execute_once
from instruction_study.numerics import read_table, compare_tables, calls

OUT=ROOT/'results/publication-expansion/gap-review-metabolic-001'
CODE=ROOT/'analysis/publication-expansion/metabolic-001'
SCREEN=ROOT/'data/publication-expansion/screening-metabolic-001'
RUN=ROOT/'runs/publication-expansion/primary-001'
RUNTIME=ROOT/'data/runtime/evaluation-001/runtime.json'

def copy(source,target):
    if not target.exists():shutil.copyfile(source,target)
    if sha256_file(source)!=sha256_file(target):raise ValueError('Source changed: '+str(source))

def run(study,variant,mode='refit',family='all',normalization='ratio',beta_prior=False,target_only=False,normal_shrink=False):
    screen=SCREEN/study
    ep=RUN/'episodes'/(study+'__specific_covariate__opus-xhigh__r01')
    if not (ep/'result.json').is_file():raise RuntimeError('Blind episode is not terminal')
    result=json.loads((ep/'result.json').read_text())
    if result['status']!='completed':raise RuntimeError('No completed blind result; preserve failure and review separately')
    dest=OUT/study/'controlled'/variant;inputs=dest/'input';work=dest/'work'
    inputs.mkdir(parents=True,exist_ok=True);work.mkdir(exist_ok=True)
    spec=json.loads((screen/'spec.json').read_text())
    settings=dict(study_id=study,variant=variant,mode=mode,family=family,normalization=normalization,beta_prior=beta_prior,target_only=target_only,normal_shrink=normal_shrink,condition_a=spec['condition_a'],condition_b=spec['condition_b'],extractions=[
        dict(name='alpha05_if_cooks',alpha=.05,independent_filtering=True,cooks=True),
        dict(name='alpha10_if_cooks',alpha=.1,independent_filtering=True,cooks=True),
        dict(name='alpha05_noif_cooks',alpha=.05,independent_filtering=False,cooks=True),
        dict(name='alpha05_if_nocooks',alpha=.05,independent_filtering=True,cooks=False),
        dict(name='alpha05_noif_nocooks',alpha=.05,independent_filtering=False,cooks=False)])
    for name in ('counts.tsv','samples.tsv','publication.tsv'):copy(screen/name,inputs/name)
    source_diag=OUT/study/'source_diagnostics'
    for name in ('source_size_factors.tsv','source_normalized_feature_ids.tsv','custom_feature_ids.tsv'):
        if (source_diag/name).is_file():copy(source_diag/name,inputs/name)
    if mode=='saved':copy(ep/'task/work/primary_fit.rds',inputs/'primary_fit.rds')
    if (inputs/'settings.json').exists():assert json.loads((inputs/'settings.json').read_text())==settings
    else:write_new_json(inputs/'settings.json',settings)
    copy(CODE/'controlled_fit.R',work/'controlled_fit.R')
    binding=dict(recorded_utc=utc_now(),settings=settings,runtime_sha256=sha256_file(RUNTIME),code_sha256=sha256_file(work/'controlled_fit.R'),source_hashes={str(p.relative_to(ROOT)):sha256_file(p) for p in inputs.iterdir()},initial_hypotheses_sha256=sha256_file(OUT/study/'initial_hypotheses.json'),first_result_sha256=sha256_file(ep/'result.json'))
    if not (dest/'binding.json').exists():write_new_json(dest/'binding.json',binding)
    runtime=load_verified_runtime(RUNTIME);runtime['protocol']={'suite':'capability'}
    execute_once(inputs,work,runtime,dict(action='run_code',path='work/controlled_fit.R',args=[]),dest/'execution.json')
    paper=read_table(screen/'publication.tsv')
    analysis=result['report']['analysis']
    agentpath=ep/'task'/analysis.get('full_results_path','work/primary_results.tsv')
    agent=read_table(agentpath)
    comparisons={}
    for p in work.glob('alpha*.tsv'):
        if p.stem.endswith('_details'):continue
        table=read_table(p)
        comparisons[p.stem]=dict(paper_vs_controlled=compare_tables(paper,table),blind_vs_controlled=compare_tables(agent,table),paper_standard_DEGs=compare_tables(paper,table,calls(paper)),table_sha256=sha256_file(p))
    if not (dest/'comparisons.json').exists():write_new_json(dest/'comparisons.json',comparisons)
    print(study,variant,'completed',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('study');p.add_argument('variant');p.add_argument('--mode',default='refit',choices=['saved','refit']);p.add_argument('--family',default='all',choices=['all','common','source_normalized','source_publication','custom']);p.add_argument('--normalization',default='ratio',choices=['ratio','source','full_family']);p.add_argument('--beta-prior',action='store_true');p.add_argument('--target-only',action='store_true');p.add_argument('--normal-shrink',action='store_true');a=p.parse_args()
    run(a.study,a.variant,a.mode,a.family,a.normalization,a.beta_prior,a.target_only,a.normal_shrink)
