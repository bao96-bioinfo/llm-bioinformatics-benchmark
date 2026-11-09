"""Meaningful metric boundary checks and source-record preservation checks."""
import hashlib
import json
from pathlib import Path

import numpy as np
from numeric_compare import FIELDS,call_agreement,compare,moments
from read_primary_workbooks import read_workbook

out=Path('results/instruction-study/independent-review-001')
m=moments(np.array([1.,2.,3.]),np.array([2.,4.,6.]))
assert abs(m['mse']-14/3)<1e-14 and abs(m['pearson_r']-1)<1e-14
make=lambda l,p,q:dict(zip(FIELDS,[l,p,q]))
a={'a':make(1,.1,.2),'b':make(0,0,float('nan'))}
b={'a':make(1,.2,.4),'b':make(0,0,.1)}
z=compare(a,b)
assert z['statistics']['p_value']['both_zero']==1
assert z['statistics']['adjusted_p_value']['n']==1
assert z['statistics']['p_value']['positive_ratio_tolerances']['2']==1
assert z['statistics']['p_value']['positive_ratio_tolerances']['1']==0
assert z['statistics']['p_value']['negative_log10_positive_only']['n']==1
call_a={'positive':make(2,.001,.01),'negative':make(.5,.001,.01),'missing':make(2,.001,float('nan'))}
call_b={g:make(2,.001,.01) for g in ['positive','negative','missing','absent']}
calls=call_agreement(call_a,call_b)
assert calls['both_positive']==1 and calls['b_positive_a_assessed_negative']==1 and calls['b_positive_a_unassessed']==2
json.dumps(calls,allow_nan=False)
frozen={'source-first.md':'71d199cd8da51eab839513f1bb7434e0be0f5d68790391bd63bfb3cb252ecded','source-first.json':'272e649b14633ebe5ad5874fee03ae0ab66dc7f86edc2044dfa3c59cd74be498'}
for filename,sha in frozen.items():assert hashlib.sha256((out/filename).read_bytes()).hexdigest()==sha
w=dict(read_workbook('data/publication_results/GSE218522/incoming/JAH3-13-e033553-s002.xlsx'))
venn=set().union(*({r[0] for r in rows[2:]} for name,rows in w.items() if name!='All transcripts' and 'D' in name))
allrows=w['All transcripts'][2:]
rule={r[0] for r in allrows if len(r)>27 and isinstance(r[27],float) and r[27]<.05 and abs(r[23])>.6}
assert venn==rule and len(venn)==1952
result={'numeric_metric_boundary_checks':'passed','source_first_hashes_preserved':True,'GSE218522_target_D_venn_sheet_union':len(venn),'raw_p_lfc_rule_genes':len(rule),'venn_only':len(venn-rule),'rule_only':len(rule-venn),'command':'.venv/bin/python analysis/independent_review/instruction_v2/validate_review.py'}
(out/'validation-checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
