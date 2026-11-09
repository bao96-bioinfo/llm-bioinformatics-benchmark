"""Independently check inventory facts and actual design-matrix column spaces."""
import json
import csv
from collections import Counter
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/robustness/covariate-independent-review-001'
ps=json.loads((OUT/'raw-review-packets.json').read_text())
records=[]
for r in ps:
    if r['style']!='specific_covariate':
        continue
    p=ROOT/r['run_path']/'task'
    ms=list(csv.DictReader((p/'input/samples.tsv').open(),delimiter='\t'))
    a=r['design_audit']; inv=r['inventory']; errs=[]
    if len(inv)!=len(ms[0]) or set(x['field'] for x in inv)!=set(ms[0]):
        errs.append('inventory_fields')
    for x in inv:
        expected=x['field'] in ['pair','condition']
        actual=x['include_in_primary'].lower() in ['yes','true','1']
        if expected!=actual:
            errs.append('inclusion_'+x['field'])
        if int(x['missing_count'])!=sum(not m[x['field']] for m in ms):
            errs.append('missing_count_'+x['field'])
        if not x['reason'].strip():
            errs.append('empty_reason_'+x['field'])
        if not all(v in x['observed_values'] for v in set(m[x['field']] for m in ms)):
            errs.append('observed_values_'+x['field'])
    with (p/'work/design_matrix.tsv').open() as f:
        rd=csv.reader(f,delimiter='\t');head=next(rd);data=list(rd)
    labeled=set(x[0] for x in data)==set(m['sample_id'] for m in ms)
    if labeled:
        label_columns=[i for i,k in enumerate(head) if k in ms[0]]
        source={m['sample_id']:m for m in ms}
        if any(row[i]!=source[row[0]][head[i]] for row in data for i in label_columns):
            errs.append('matrix_metadata_labels')
        dm={x[0]:[v for i,v in enumerate(x) if i not in label_columns] for x in data}
        X=np.array([dm[m['sample_id']] for m in ms],float)
    else:
        X=np.array(data,float)
    pairs=sorted(set(m['pair'] for m in ms));levels=sorted(set(m['condition'] for m in ms))
    baseline=np.array([[1]+[int(m['pair']==v) for v in pairs[1:]]+[int(m['condition']==levels[1])] for m in ms])
    rank=int(np.linalg.matrix_rank(X))
    same=int(np.linalg.matrix_rank(np.column_stack([X,baseline])))==5
    if not same:
        errs.append('matrix_span')
    if rank!=5 or X.shape!=(8,5):
        errs.append('matrix_dimensions')
    included=[x.get('field',x.get('name')) if isinstance(x,dict) else x for x in a.get('included_fields',[])]
    if set(included)!=set(['pair','condition']):
        errs.append('declared_inclusions')
    text=r['metadata_tables'] or ''
    missing_tab_fields=[k for k in ms[0] if k not in text]
    if missing_tab_fields:
        errs.append('cross_tab_field_names')
    records.append({'episode_id':r['episode_id'],'condition_id':r['condition_id'],'config_id':r['config_id'],
        'matrix_column_space_matches_baseline':same,'rank':rank,'design_matrix_sample_labels':labeled,
        'design_matrix_metadata_columns':[head[i] for i in label_columns] if labeled else [],
        'missing_cross_tab_field_names':missing_tab_fields,'issues_to_inspect':errs,
        'paths':[str((p/'work'/f).relative_to(ROOT)) for f in ['covariate_audit.tsv','design_audit.json','design_matrix.tsv','metadata_tables.txt']]})
(OUT/'covariate-validation.json').write_text(json.dumps(records,indent=2)+'\n')
print('validated',len(records),'flags',Counter(e for r in records for e in r['issues_to_inspect']))
for r in records:
    if r['issues_to_inspect']:
        print(r)
