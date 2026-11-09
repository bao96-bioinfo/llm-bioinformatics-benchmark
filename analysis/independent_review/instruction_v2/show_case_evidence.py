"""Print selected executed-code context and complete field judgments for named IDs.

This read-only display does not create review decisions. Inspect fitted objects,
numerical values and any omitted relevant code separately before recording one.
"""
import csv
import json
import re
import sys
from pathlib import Path

base=Path('results/instruction-study/independent-review-inputs-001')
for cid in sys.argv[1:]:
    case=json.loads((base/cid/'case.json').read_text())
    print('\nCASE',cid,case['study_id'],case['instruction'],case['strict_status'])
    path=base/cid/case['final_report']['analysis']['code_path']
    lines=path.read_text().splitlines();selected=set()
    for n,line in enumerate(lines):
        if re.search(r'DESeq\(|results\(|design\s*[=<-]|keep\s*<-|sizeFactor|condition.*factor|relevel|rowSums|saveRDS|nbinomWald|replaceOutliers',line):
            selected.update(range(max(0,n-1),min(len(lines),n+3)))
    print('\n'.join(f'{n+1}: {lines[n]}'for n in sorted(selected)))
    if case['instruction']=='specific_covariate':
        rows=list(csv.DictReader((base/cid/'work/covariate_audit.tsv').open(),delimiter='\t'))
        print('COV:',[{k:r[k]for k in r if k in ['field','include_in_primary','reason']}for r in rows])
        audit=json.loads((base/cid/'work/design_audit.json').read_text())
        print('DESIGN:',{k:v for k,v in audit.items()if k in ['chosen_primary_design','rank','n_columns','residual_df','independent_units','unavailable_covariates','diagnostics','limitations']})
