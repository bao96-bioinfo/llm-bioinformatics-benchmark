#!/usr/bin/env python3
"""Compare every saved final analysis with available matched publication tables."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'src')]
from ai4de.artifacts import sha256_file, utc_now
from ai4de.capability_release import load_release
from ai4de.scenarios import read_results
from analysis.capability_audit import index_rows
from analysis.manuscript_comparison import compare_publication, read_published_table, summarize_input


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', type=Path, default=ROOT/'results/capability/audit-003')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    release = load_release(ROOT/'data/capability/release-001')
    audits = [json.loads(p.read_text()) for p in sorted((args.audit/'runs').glob('*.json'))]
    expected = {e['episode_id'] for e in release['schedule']}
    if len(audits) != 780 or {r['episode_id'] for r in audits} != expected:
        raise ValueError('The full 780 unique scheduled identities are required.')
    config_path = ROOT/'registry/manuscript-comparisons-001.json'
    specification = json.loads(config_path.read_text())
    specs = {s['study_id']: s for s in specification['studies']}
    if set(specs) != {a['study_id'] for a in audits}:
        raise ValueError('All13 studies require an explicit coverage entry.')
    source_paths = [config_path, Path(__file__), ROOT/'analysis/manuscript_comparison.py',
                    ROOT/'analysis/capability_audit.py', args.audit/'summary.json']
    papers, references, inputs, coverage, dossiers = {}, {}, [], [], {}
    reference_comparisons = []
    for study, spec in specs.items():
        dossier_path = ROOT/'registry/manuscript_audit'/f'{study}.json'
        dossier = json.loads(dossier_path.read_text())
        if dossier['study_id'] != study:
            raise ValueError('Dossier identity mismatch')
        dossiers[study] = dossier
        source_paths.append(dossier_path)
        case = ROOT/'data/capability/release-001/cases'/study/'specific'
        metadata = json.loads((case/'case.json').read_text())
        references[study] = read_results(case/metadata['reference_full_results'])
        with (case/'input/counts.tsv').open() as stream:
            reader = csv.DictReader(stream, delimiter='\t')
            input_check = summarize_input(reader, reader.fieldnames[1:])
        input_check.update({'study_id': study, 'counts_sha256': sha256_file(case/'input/counts.tsv'),
                           'reference_counter_rows': [r for r in references[study] if r['feature_id'].startswith('__')]})
        inputs.append(input_check)
        if spec['path']:
            path = ROOT/spec['path']
            papers[study] = read_published_table(path)
            source_paths.append(path)
            ref_cmp = compare_publication(references[study], papers[study], spec)
            reference_comparisons.append({'study_id': study, **ref_cmp})
        coverage.append({**spec, 'n_published_rows': len(papers[study]) if study in papers else 0,
                         'n_agent_runs': 60, 'dossier': str(dossier_path.relative_to(ROOT)),
                         'paper': dossier['paper'], 'code': dossier['code']})
    comparisons, claims, checks = [], [], []
    for i, audit in enumerate(audits, 1):
        identity = {k: audit[k] for k in ('episode_id','study_id','domain','role','config_id','condition_id','repeat')}
        study = audit['study_id']
        path = Path(audit['run_path'])/'task'/audit['full_results_path']
        if sha256_file(path) != audit['artifact_evidence']['result_sha256']:
            raise ValueError('Selected result table changed after audit')
        rows = read_results(path)
        actual, ref = index_rows(rows), index_rows(references[study])
        extra = set(actual)-set(ref)
        extra_blank = bool(extra) and all(actual[f][k] is None for f in extra
                           for k in ('log2_fold_change','p_value','adjusted_p_value'))
        previous = audit['reference_comparison']
        shared_equal = previous['n_rows_with_equal_numbers'] == previous['n_shared']
        equivalent = not (set(ref)-set(actual)) and shared_equal and (not extra or extra_blank)
        category = ('exact_reference_whole_table' if previous['same_feature_universe'] and shared_equal
                    else 'same_tested_numbers_with_blank_extra_rows' if equivalent
                    else 'different_tested_family_or_values')
        checks.append({**identity, 'reference_table_category': category,
                       'extra_rows_all_numbers_missing': extra_blank,
                       'n_extra_rows': len(extra),
                       'n_fitted_summary_counters': sum(f.startswith('__') and r['log2_fold_change'] is not None for f,r in actual.items()),
                       'declared_design': audit['method_evidence']['declared_design'],
                       'uses_filterByExpr': audit['method_evidence']['uses_filterByExpr']})
        comparison = (compare_publication(rows, papers[study], specs[study]) if study in papers
                      else {'status':'not_comparable','reason':specs[study]['compatibility'],
                            'coverage':specs[study]['coverage']})
        comparisons.append({**identity, **comparison})
        claim = audit['paper_claim_comparison']
        if claim:
            published = next((r for r in papers.get(study, []) if r['feature_id']==claim['feature_id']), None)
            claims.append({**identity, **claim, 'published_table_row':published,
                           'scope':'Prespecified named-gene comparison; task thresholds and paper thresholds can differ.'})
        else:
            claims.append({**identity, 'status':'not_prespecified', 'scope':'Wenric has no prespecified named-paper claim.'})
        if i%130 == 0:
            print(f'Compared {i}/780 saved analyses', flush=True)
    by_condition = {}
    for condition in ('ordinary','specific'):
        current = [r for r in checks if r['condition_id']==condition and r['role']!='worked_example_development']
        by_condition[condition] = dict(Counter(r['reference_table_category'] for r in current))
    summary = {'created_at':utc_now(), 'post_hoc':True, 'model_calls':0, 'n_identities':len(audits),
        'n_studies':13, 'n_matched_numeric_table_studies':sum(s['compatibility']=='matched' for s in specs.values()),
        'n_direction_only_different_estimand_studies':1,
        'comparison_status_runs':dict(Counter(r['status'] for r in comparisons)),
        'main12_reference_table_categories':by_condition,
        'source_hashes':{str(p.relative_to(ROOT)):sha256_file(p) for p in source_paths},
        'scope':'Post hoc comparison, not a new score. All780 outcomes retained; no publication error inferred from disagreement alone.'}
    args.output.mkdir(parents=True, exist_ok=False)
    for filename, value in [('coverage.json',coverage), ('comparisons.json',comparisons),
                            ('reference_comparisons.json',reference_comparisons), ('claims.json',claims),
                            ('input_checks.json',inputs), ('run_checks.json',checks), ('summary.json',summary)]:
        write_json(args.output/filename,value)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
