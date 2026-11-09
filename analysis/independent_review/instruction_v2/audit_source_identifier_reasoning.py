"""Read-only matrix check of explicit numeric-identifier confounding claims."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    source=BASE/'source-inputs/GSE218522/samples.tsv'
    with source.open() as handle:rows=list(csv.DictReader(handle,delimiter='\t'))
    groups=sorted({row['condition'] for row in rows})
    matrix=np.array([[int(row['condition']==group) for group in groups] for row in rows],dtype=float)
    numeric=np.array([float(row['source_column']) for row in rows])
    numeric_augmented=np.column_stack([matrix,numeric])
    categorical_augmented=np.column_stack([matrix,np.eye(len(rows))[:,1:]])
    fitted=matrix@np.linalg.lstsq(matrix,numeric,rcond=None)[0]
    residual=numeric-fitted
    calculation={
        'n_samples':len(rows),'condition_rank':int(np.linalg.matrix_rank(matrix)),
        'condition_plus_numeric_source_column_columns':numeric_augmented.shape[1],
        'condition_plus_numeric_source_column_rank':int(np.linalg.matrix_rank(numeric_augmented)),
        'condition_plus_categorical_source_column_columns':categorical_augmented.shape[1],
        'condition_plus_categorical_source_column_rank':int(np.linalg.matrix_rank(categorical_augmented)),
        'condition_explains_fraction_of_numeric_source_column_variation':float(1-np.sum(residual**2)/np.sum((numeric-numeric.mean())**2)),
        'within_condition_numeric_source_column_values':{group:[row['source_column'] for row in rows if row['condition']==group] for group in groups}}
    cases={}
    coverage=json.loads((BASE/'coverage.json').read_text())
    for item in coverage['cases']:
        if item['study_id']!='GSE218522' or item['instruction']!='specific_covariate':continue
        cid=item['review_id'];folder=BASE/cid;field_path=folder/'work/covariate_audit.tsv'
        with field_path.open() as handle:fields=list(csv.DictReader(handle,delimiter='\t'))
        reason=next(row['reason'] for row in fields if row['field']=='source_column')
        # These two explicit conclusions were individually read, rather than
        # assigned by a keyword test of every use of the word "confounded".
        finding=cid in {'A136','A244'}
        cases[cid]={
            'case_sha256':sha(folder/'case.json'),'field_inventory_path':str(field_path),
            'field_inventory_sha256':sha(field_path),'source_column_reason':reason,
            'review_judgment':'overstated_numeric_order_nonidentifiability' if finding else 'no_explicit_numeric_order_nonidentifiability_finding',
            'finding':('The explanation says that source-column order would be completely confounded and inseparable even if it represented processing order. This does not follow from disjoint ranges: condition plus the numeric values has rank 5 of 5. The values remain undocumented mapping identifiers, so their exclusion from the primary model is justified without that claim.' if finding else None)}
    result={'role':'Investigator-only read-only design-matrix calculation. No count model is fitted and no numeric identifier is proposed as a scientific covariate.',
            'source_samples_path':str(source),'source_samples_sha256':sha(source),
            'command':'.venv/bin/python analysis/independent_review/instruction_v2/audit_source_identifier_reasoning.py',
            'script_sha256':sha(Path(__file__)),'matrix_calculation':calculation,'cases':cases,
            'interpretation':'A continuous numeric trend is algebraically separable from condition here, although strongly associated with it. A categorical factor with one unique level per library instead saturates the model. Neither establishes that these source-mapping numbers measure a real processing variable. The correct primary models and their numerical results remain unchanged.'}
    (OUT/'source-identifier-reasoning.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'checked_covariate_outputs':len(cases),'matrix_calculation':calculation,'explicit_reasoning_findings':[cid for cid,row in cases.items() if row['finding']]},indent=2))


if __name__=='__main__':main()
