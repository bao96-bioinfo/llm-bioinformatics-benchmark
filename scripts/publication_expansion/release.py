"""Immutable release from checked source packets; no publication data in prompts."""
from collections import Counter
import csv
import json
from pathlib import Path
import random
import shutil

import numpy as np
from ai4de.artifacts import digest, sha256_file, tree_hash, utc_now, write_new_json
from instruction_study.inputs import ROOT, select_panel, validate_public
from instruction_study.numerics import read_table
from instruction_study.release import inventory, read_json

PRIOR={'GSE103001','GSE184233','GSE190384','GSE194273','GSE200616','GSE218522',
       'GSE239853','GSE240483','GSE254695','GSE271603','GSE305898','GSE322686','GSE96566'}
CONFIG=dict(id='opus-xhigh',provider='claude',model='claude-opus-5-5',effort='xhigh')


def validate_packet(path):
    path=Path(path);spec=read_json(path/'spec.json')
    if spec['study_id'] in PRIOR:raise ValueError('Study already in prior cohort')
    if not spec.get('doi') or not spec.get('paper_url'):raise ValueError('Published source missing')
    eligibility=spec.get('eligibility',{})
    if eligibility.get('full_tested_table') is not True or not eligibility.get('full_table_evidence'):
        raise ValueError('Evidence for a full tested table required')
    with (path/'samples.tsv').open() as f:
        reader=csv.DictReader(f,delimiter='\t');columns=reader.fieldnames;samples=list(reader)
    if not {'sample_id','condition','biological_unit'}<=set(columns):raise ValueError('Required sample metadata missing')
    sids=[s['sample_id'] for s in samples]
    if len(sids)!=len(set(sids)) or any(not s for s in sids):raise ValueError('Duplicate sample identifiers')
    groups=Counter(s['condition'] for s in samples)
    for group in (spec['condition_a'],spec['condition_b']):
        units={s['biological_unit'] for s in samples if s['condition']==group}
        if len(units)<3 or units & {'','NA','unknown'}:raise ValueError('Insufficient documented independent sample units')
    with (path/'counts.tsv').open() as f:
        reader=csv.reader(f,delimiter='\t');header=next(reader);rows=list(reader)
    if header!=['feature_id',*sids]:raise ValueError('Count/sample identifiers or order differ')
    ids=[r[0] for r in rows]
    if not ids or len(ids)!=len(set(ids)) or any(not x for x in ids):raise ValueError('Empty or duplicate count feature')
    try:
        matrix=np.asarray([r[1:] for r in rows],dtype=float)
        valid=matrix.shape==(len(ids),len(sids)) and np.isfinite(matrix).all() and (matrix>=0).all() and (matrix==np.floor(matrix)).all() and (matrix<=np.iinfo(np.int32).max).all()
    except ValueError:valid=False
    if not valid:raise ValueError('Counts must be nonnegative integers with complete dimensions')
    with (path/'annotation.tsv').open() as f:annotation=list(csv.DictReader(f,delimiter='\t'))
    if [r['feature_id'] for r in annotation]!=ids:raise ValueError('Annotation feature mapping differs')
    paper=read_table(path/'publication.tsv')
    if not set(paper)&set(ids):raise ValueError('No exact publication/count feature overlap')
    if not any(r['adjusted_p_value'] is not None and r['adjusted_p_value']>=.05 for r in paper.values()):
        raise ValueError('Table lacks non-significant rows; full tested table needs review')
    for field in ('log2_fold_change','p_value','adjusted_p_value'):
        if not any(r[field] is not None for r in paper.values()):raise ValueError('Missing full numerical column: '+field)
    if set(spec['columns'])!=set(columns):raise ValueError('Sample dictionary coverage differs')
    if spec.get('paired'):
        if 'pair' not in columns:raise ValueError('Paired study needs documented pair metadata')
        pairs={g:{s['pair'] for s in samples if s['condition']==g} for g in (spec['condition_a'],spec['condition_b'])}
        if len(pairs[spec['condition_a']] & pairs[spec['condition_b']])<3 or any(v in {'','NA','unknown'} for g in pairs.values() for v in g):
            raise ValueError('At least three documented observed pairs are required')
        if any(s['pair']!=s['biological_unit'] for s in samples):raise ValueError('Pair and biological-unit identities differ')
    return dict(spec=spec,samples=samples,ids=ids,counts=matrix.astype(np.int64),groups=dict(groups),
                minimum=min(groups[spec['condition_a']],groups[spec['condition_b']]))


def recipe(packet):
    spec=packet['spec']
    return dict(engine='DESeq2',version='1.50.2',R_version='4.5.2',bioconductor='3.22',
        baseline_design=spec['baseline_design'],categorical=['pair','condition'] if spec.get('paired') else ['condition'],
        condition_a=spec['condition_a'],condition_b=spec['condition_b'],
        filter='count >= 10 in at least the smaller target group sample count; count qualifying libraries across the entire fitting cohort',
        filter_minimum_libraries=packet['minimum'],size_factor_type='ratio',fit_type='parametric',
        test='two-sided Wald against zero',beta_prior=False,min_replicates_for_replace=7,alpha=.05,
        independent_filtering=True,cooks_cutoff=True,p_adjust_method='BH',lfc_shrinkage=False,min_abs_log2_fold_change=1)


def build_prompt(packet):
    p=ROOT/'prompts/instruction_study';s=packet['spec']
    return '\n\n'.join([read_json(ROOT/'prompts/common.json')['instructions'],
        (p/'common.txt').read_text().format(study=s['study_id'],condition_a=s['condition_a'],condition_b=s['condition_b']),
        (p/'specific_covariate.txt').read_text(),json.dumps(recipe(packet),indent=2),
        (ROOT/'prompts/output_contract.json').read_text()])+'\n'


def software_hashes():
    paths=[*ROOT.glob('src/ai4de/*.py'),ROOT/'scripts/robustness/execution.py',
           ROOT/'scripts/robustness/release.py',ROOT/'scripts/complete_capability_evaluation.py',
           *[ROOT/'scripts/instruction_study'/n for n in ('qualification.py','supervisor.py','assessment.py','inputs.py','release.py','numerics.py')],
           ROOT/'scripts/publication_expansion/release.py',ROOT/'scripts/publication_expansion/supervisor.py',
           ROOT/'scripts/run_publication_expansion.py',ROOT/'prompts/common.json',ROOT/'prompts/output_contract.json',
           ROOT/'prompts/instruction_study/common.txt',ROOT/'prompts/instruction_study/specific_covariate.txt']
    return {str(p.relative_to(ROOT)):sha256_file(p) for p in paths if p.is_file()}


def make_schedule(protocol,cases):
    if len(cases)!=10 or protocol['configurations']!=[CONFIG] or protocol['repetitions']!=1:
        raise ValueError('Expected ten studies, one Opus xhigh setting and one repeat')
    rows=[dict(episode_id=f'{c["study_id"]}__specific_covariate__opus-xhigh__r01',study_id=c['study_id'],
        condition_id='specific_covariate',config_id='opus-xhigh',configuration=CONFIG,repeat=1,
        case_path=c['path'],case_hash=c['case_hash'],protocol_hash=digest(protocol)) for c in cases]
    random.Random(protocol['seed']).shuffle(rows)
    return rows


def prepare_release(source_manifest,output):
    source_manifest=Path(source_manifest).resolve();output=Path(output).resolve()
    paths=[Path(p).resolve() for p in read_json(source_manifest)['packets']]
    if len(paths)!=10:raise ValueError('Exactly ten source packets required')
    packets=[validate_packet(p) for p in paths]
    if len({p['spec']['study_id'] for p in packets})!=10:raise ValueError('Duplicate study')
    if len({p['spec']['doi'].lower().strip().removeprefix('https://doi.org/') for p in packets})!=10:raise ValueError('Duplicate publication')
    output.mkdir(parents=True,exist_ok=False)
    (output/'private').mkdir()
    shutil.copyfile(source_manifest,output/'private/selection.json')
    source_audit=read_json(source_manifest).get('source_review_receipt')
    if source_audit:
        if sha256_file(source_audit['path'])!=source_audit['sha256']:raise ValueError('Source review receipt changed')
        shutil.copyfile(source_audit['path'],output/'private/source_review_receipt.json')
    protocol=read_json(ROOT/'configs/instruction_study.json')
    protocol.update(protocol_id='publication-expansion-opus-covariate-v1',repetitions=1,seed=20261111,
        configurations=[CONFIG],conditions=['specific_covariate'],studies=[p['spec']['study_id'] for p in packets])
    write_new_json(output/'protocol.json',protocol)
    cases=[]
    for src,packet in zip(paths,packets):
        s=packet['spec'];sid=s['study_id'];case=output/'cases'/sid/'specific_covariate';public=case/'input';public.mkdir(parents=True)
        for name in ('counts.tsv','samples.tsv','annotation.tsv'):shutil.copyfile(src/name,public/name)
        write_new_json(public/'requested_features.json',select_panel(sid,packet['ids'],packet['counts']))
        write_new_json(public/'comparison.json',dict(study_id=sid,condition_a=s['condition_a'],condition_b=s['condition_b'],
            positive_effect_means=s['condition_b'],reporting_rule=dict(adjusted_p_lt=.05,absolute_unshrunk_log2_fold_change_gte=1)))
        write_new_json(public/'data_dictionary.json',dict(columns=s['columns'],missing_token='NA',
            unavailable_information=s.get('unavailable_information',[]),counts='Unnormalized integer gene counts; no additional statistical filter was applied during staging.',
            source_gene_universe=s.get('public_count_universe','All feature rows in the deposited count source are retained; features unavailable in that source cannot be analyzed.'),
            cohort='Use every supplied sample. Biological units and any genuine pairing are defined by deposited metadata.',
            annotation='Original feature IDs define identity; missing gene names remain NA.',
            reporting_panel='A deterministic eight-feature panel for reporting checks; analyze the complete count matrix.'))
        write_new_json(public/'manifest.json',dict(study_id=sid,files={p.name:sha256_file(p) for p in public.iterdir()}))
        validate_public(public);(case/'prompt.txt').write_text(build_prompt(packet))
        private=output/'private'/sid;private.mkdir(parents=True)
        for name in ('spec.json','publication.tsv'):shutil.copyfile(src/name,private/name)
        if (src/'publication_original_labels.tsv').is_file():
            shutil.copyfile(src/'publication_original_labels.tsv',private/'publication_original_labels.tsv')
        write_new_json(private/'source.json',dict(path=str(src),files={p.name:sha256_file(p) for p in src.iterdir() if p.is_file()},selection_manifest_sha256=sha256_file(source_manifest)))
        write_new_json(private/'numerical_recipe.json',recipe(packet))
        cases.append(dict(study_id=sid,condition_id='specific_covariate',path=str(case.relative_to(output)),case_hash=tree_hash(case),input_hash=tree_hash(public)))
    rows=make_schedule(protocol,cases);write_new_json(output/'schedule.json',dict(episodes=rows))
    manifest=dict(schema_version=1,created_at=utc_now(),protocol_hash=digest(protocol),cases=cases,
        episode_count=10,publication_comparison_count=10,files=inventory(output))
    write_new_json(output/'manifest.json',manifest);load_release(output)
    return manifest


def load_release(root):
    root=Path(root).resolve();m=read_json(root/'manifest.json')
    if any(p.is_symlink() for p in root.rglob('*')) or inventory(root)!=m['files']:raise ValueError('Release files changed')
    protocol=read_json(root/'protocol.json')
    if digest(protocol)!=m['protocol_hash']:raise ValueError('Protocol changed')
    if len(m['cases'])!=10 or len({c['study_id'] for c in m['cases']})!=10:raise ValueError('Study inventory changed')
    for case in m['cases']:
        p=root/case['path'];validate_public(p/'input')
        if tree_hash(p)!=case['case_hash'] or tree_hash(p/'input')!=case['input_hash']:raise ValueError('Public case changed')
    rows=read_json(root/'schedule.json')['episodes']
    if rows!=make_schedule(protocol,m['cases']):raise ValueError('Schedule changed')
    return dict(root=root,manifest=m,protocol=protocol,schedule=rows)
