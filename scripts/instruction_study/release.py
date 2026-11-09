"""Immutable, source-blind three-instruction release and exact schedule."""
import json
from pathlib import Path
import random
import shutil

from ai4de.artifacts import digest, sha256_file, tree_hash, utc_now, write_new_json
from .inputs import ROOT, STUDIES, build_inputs, validate_public

ARMS=('general','specific','specific_covariate')
PUBLICATIONS={'GSE194273':'published_selp_high_vs_low.tsv',
              'GSE322686':'published_comparison.tsv','GSE218522':'published_comparison.tsv'}


def read_json(path):return json.loads(Path(path).read_text())


def numerical_recipe(study):
    s=STUDIES[study]
    return dict(engine='DESeq2',version='1.50.2',R_version='4.5.2',bioconductor='3.22',
        baseline_design=s['baseline_design'],categorical=['pair','condition'] if s['paired'] else ['condition'],
        condition_a=s['condition_a'],condition_b=s['condition_b'],
        filter='count >= 10 in at least the smaller target group sample count; count qualifying libraries across the entire fitting cohort',
        filter_minimum_libraries={'GSE194273':4,'GSE322686':3,'GSE218522':6}[study],
        size_factor_type='ratio',fit_type='parametric',test='two-sided Wald against zero',beta_prior=False,
        min_replicates_for_replace=7,alpha=.05,independent_filtering=True,cooks_cutoff=True,
        p_adjust_method='BH',lfc_shrinkage=False,min_abs_log2_fold_change=1)


def build_prompt(study,arm):
    if arm not in ARMS:raise ValueError('Unknown instruction condition')
    p=ROOT/'prompts/instruction_study';s=STUDIES[study]
    pieces=[read_json(ROOT/'prompts/common.json')['instructions'],
            (p/'common.txt').read_text().format(study=study,**s),(p/(arm+'.txt')).read_text()]
    if arm!='general':pieces.append(json.dumps(numerical_recipe(study),indent=2))
    pieces.append((ROOT/'prompts/output_contract.json').read_text())
    return '\n\n'.join(pieces)+'\n'


def make_schedule(protocol,cases):
    if protocol['repetitions']!=5 or len(protocol['configurations'])!=6:
        raise ValueError('Schedule must preserve the approved five repeats and six configurations')
    if len({c['id'] for c in protocol['configurations']})!=6:raise ValueError('Duplicate configuration')
    rows=[]
    for study in STUDIES:
        for arm in ARMS:
            case=cases[study,arm]
            for config in protocol['configurations']:
                for repeat in range(1,6):
                    rows.append(dict(episode_id=f'{study}__{arm}__{config["id"]}__r{repeat:02d}',
                        study_id=study,condition_id=arm,config_id=config['id'],configuration=config,repeat=repeat,
                        case_path=case['path'],case_hash=case['case_hash'],protocol_hash=digest(protocol)))
    random.Random(protocol['seed']).shuffle(rows)
    return rows


def inventory(root):
    # Only the root manifest is excluded; input manifests are part of the release.
    return {p.relative_to(root).as_posix():sha256_file(p) for p in sorted(Path(root).rglob('*'))
            if p.is_file() and p!=Path(root)/'manifest.json'}


def design_ledger(audits):
    shared=dict(no_sample_dropping=True,full_fitting_cohort=True,
        unique_sample_ids_are_not_covariates=True,constant_fields_not_estimable=True,
        arbitrary_labels_not_nuisance_factors=True,unavailable_values_must_not_be_invented=True,
        design_rank_required='full column rank with positive residual degrees of freedom',
        design_difference_alone_is_error=False)
    return dict(created_before_model_calls=True,common=shared,studies={
        'GSE194273':dict(audits['GSE194273'],known_dependence='Four mice each contribute low and high populations.',
            required_structure='Preserve within-mouse dependence: pair (or equivalent biological_unit) plus target condition.',
            independent_units=4,constant_fields=['sex','strain','cell_type','age_category','instrument'],
            redundant_fields={'biological_unit':'pair'},unavailable=['individual numeric age','technical batch']),
        'GSE322686':dict(audits['GSE322686'],known_dependence='Nine distinct terminal mice; repeated ordinal labels do not establish pairing.',
            required_structure='Retain 10, 20 and 30 week groups; compare 30 against 10 weeks.',independent_units=9,
            constant_fields=['tissue','instrument'],redundant_fields={'age_weeks':'condition'},
            unavailable=['sex','complete sequencing batch','repeated measurements'],
            caution='Only one sample has a recorded sequencing_run; it cannot justify an adjusted full-cohort batch model.'),
        'GSE218522':dict(audits['GSE218522'],known_dependence='24 distinct terminal mice in four oxygen/surgery groups.',
            required_structure='Preserve four-group flexibility, e.g. condition or oxygen*surgery; target hypoxia versus normoxia within TAC.',
            independent_units=24,constant_fields=['tissue','genotype','instrument'],
            redundant_fields={'geo_cell_line':'oxygen','condition':'oxygen and surgery interaction'},
            unavailable=['sex','individual age','technical batch'],
            caution='Adding oxygen/surgery to the saturated condition factor is redundant; an additive model imposes a new interaction assumption.')})


def prepare_release(output):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    protocol=read_json(ROOT/'configs/instruction_study.json')
    write_new_json(output/'protocol.json',protocol)
    cases=[];audits={}
    for study in STUDIES:
        first=output/'cases'/study/'general';audits[study]=build_inputs(study,first/'input')
        for arm in ARMS:
            case=output/'cases'/study/arm
            if arm!='general':shutil.copytree(first/'input',case/'input')
            (case/'prompt.txt').write_text(build_prompt(study,arm))
            validate_public(case/'input')
            cases.append(dict(study_id=study,condition_id=arm,path=case.relative_to(output).as_posix(),
                              case_hash=tree_hash(case),input_hash=tree_hash(case/'input')))
        private=output/'private'/study;private.mkdir(parents=True)
        source=ROOT/'data/manuscript_audit'/study/PUBLICATIONS[study]
        shutil.copyfile(source,private/'publication.tsv')
        write_new_json(private/'source.json',dict(path=str(source.relative_to(ROOT)),sha256=sha256_file(source),
            note='Previously audited extraction of original publication values; never exposed to the evaluation agents.'))
        write_new_json(private/'numerical_recipe.json',numerical_recipe(study))
    write_new_json(output/'private/design_ledger.json',design_ledger(audits))
    rows=make_schedule(protocol,{(c['study_id'],c['condition_id']):c for c in cases})
    write_new_json(output/'schedule.json',dict(episodes=rows))
    manifest=dict(schema_version=1,created_at=utc_now(),protocol_hash=digest(protocol),cases=cases,
                  episode_count=len(rows),publication_comparison_count=90,files=inventory(output))
    write_new_json(output/'manifest.json',manifest)
    load_release(output)
    return manifest


def load_release(root):
    root=Path(root).resolve();manifest=read_json(root/'manifest.json')
    if any(p.is_symlink() for p in root.rglob('*')):raise ValueError('Symlink in release')
    if inventory(root)!=manifest['files']:raise ValueError('Release files changed')
    protocol=read_json(root/'protocol.json')
    if digest(protocol)!=manifest['protocol_hash']:raise ValueError('Protocol changed')
    cases={(c['study_id'],c['condition_id']):c for c in manifest['cases']}
    if set(cases)!={(s,a) for s in STUDIES for a in ARMS}:raise ValueError('Case inventory changed')
    for s in STUDIES:
        if len({cases[s,a]['input_hash'] for a in ARMS})!=1:raise ValueError('Arms have unequal inputs')
        for a in ARMS:
            case=cases[s,a];path=root/case['path'];validate_public(path/'input')
            if tree_hash(path)!=case['case_hash'] or tree_hash(path/'input')!=case['input_hash']:
                raise ValueError('Public case changed')
    rows=read_json(root/'schedule.json')['episodes']
    if rows!=make_schedule(protocol,cases):raise ValueError('Schedule changed')
    return dict(root=root,manifest=manifest,protocol=protocol,schedule=rows)


def software_hashes():
    paths=[*ROOT.glob('src/ai4de/*.py'),*ROOT.glob('scripts/instruction_study/*.py'),
           *ROOT.glob('scripts/instruction_study/*.R'),ROOT/'scripts/run_instruction_study.py',
           ROOT/'scripts/robustness/execution.py',ROOT/'scripts/robustness/release.py',
           ROOT/'scripts/complete_capability_evaluation.py',ROOT/'configs/instruction_study.json',
           ROOT/'prompts/output_contract.json',*ROOT.glob('prompts/instruction_study/*.txt')]
    # Presentation code does not participate in agent execution or scoring.
    return {p.relative_to(ROOT).as_posix():sha256_file(p) for p in sorted(set(paths))
            if p.is_file() and p.name!='notebooks.py'}
