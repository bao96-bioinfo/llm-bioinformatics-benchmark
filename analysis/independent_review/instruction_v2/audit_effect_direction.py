"""Inspect opposite signs, their magnitudes and inference status without refitting."""
import json
import math
from pathlib import Path

import numpy as np
from numeric_compare import FIELDS,de_genes,read_table

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')
RULES={'GSE194273':'q01','GSE322686':'q05','GSE218522':'p05_lfc06'}


def audit(a,b,original_rule):
    finite=[g for g in sorted(a.keys()&b.keys()) if math.isfinite(a[g][FIELDS[0]]) and math.isfinite(b[g][FIELDS[0]])]
    reversed_ids=[g for g in finite if (a[g][FIELDS[0]]<0<b[g][FIELDS[0]]) or (b[g][FIELDS[0]]<0<a[g][FIELDS[0]])]
    zero_boundary=[g for g in finite if (a[g][FIELDS[0]]==0)!=(b[g][FIELDS[0]]==0)]
    ast,bstd=de_genes(a),de_genes(b);aorig,borig=de_genes(a,original_rule),de_genes(b,original_rule)
    rows=[]
    for g in reversed_ids:
        rows.append({'feature_id':g,'agent_effect':a[g][FIELDS[0]],'publication_effect':b[g][FIELDS[0]],
                     'agent_p':a[g][FIELDS[1]] if math.isfinite(a[g][FIELDS[1]]) else None,
                     'publication_p':b[g][FIELDS[1]] if math.isfinite(b[g][FIELDS[1]]) else None,
                     'agent_q':a[g][FIELDS[2]] if math.isfinite(a[g][FIELDS[2]]) else None,
                     'publication_q':b[g][FIELDS[2]] if math.isfinite(b[g][FIELDS[2]]) else None,
                     'agent_standard_positive':g in ast,'publication_standard_positive':g in bstd,
                     'agent_original_rule_positive':g in aorig,'publication_original_rule_positive':g in borig})
    values=np.array([[abs(a[g][FIELDS[0]]),abs(b[g][FIELDS[0]])] for g in reversed_ids])
    summary={'finite_shared_effects':len(finite),'strict_sign_reversals':len(reversed_ids),'one_zero_boundary':len(zero_boundary),'zero_boundary_ids':zero_boundary,'original_rule':original_rule,
             'reversed_agent_standard_positive':len(set(reversed_ids)&ast),'reversed_publication_standard_positive':len(set(reversed_ids)&bstd),'reversed_agent_original_rule_positive':len(set(reversed_ids)&aorig),'reversed_publication_original_rule_positive':len(set(reversed_ids)&borig)}
    if len(rows):
        summary.update(
            agent_absolute_effect_median=float(np.median(values[:,0])),
            publication_absolute_effect_median=float(np.median(values[:,1])),
            agent_absolute_effect_max=float(values[:,0].max()),
            publication_absolute_effect_max=float(values[:,1].max()),
            both_absolute_effect_below={str(t):int(np.all(values<t,axis=1).sum()) for t in [.01,.05,.1,.5,1.]},
            minimum_agent_q=min((r['agent_q'] for r in rows if r['agent_q'] is not None),default=None),
            minimum_publication_q=min((r['publication_q'] for r in rows if r['publication_q'] is not None),default=None),
            minimum_publication_p=min((r['publication_p'] for r in rows if r['publication_p'] is not None),default=None))
    summary['reversed_genes']=sorted(rows,key=lambda r:max(abs(r['agent_effect']),abs(r['publication_effect'])),reverse=True)
    return summary


def main():
    coverage=json.loads((BASE/'coverage.json').read_text());pubs={s:read_table(Path('data/instruction-study/release-002/private')/s/'publication.tsv') for s in RULES}
    result={'role':'Read-only investigator review of frozen signed effects. Strict opposite signs are separated from zero boundaries; no scoring change.','cases':{},'controls':{}}
    for item in coverage['cases']:
        cid=item['review_id'];case=json.loads((BASE/cid/'case.json').read_text());analysis=(case.get('final_report') or {}).get('analysis') or {};path=analysis.get('full_results_path')
        if path and (BASE/cid/path).is_file():
            try:result['cases'][cid]={**item,**audit(read_table(BASE/cid/path),pubs[item['study_id']],RULES[item['study_id']])}
            except (ValueError,KeyError,UnicodeError) as error:result['cases'][cid]={**item,'unavailable':str(error)}
        else:result['cases'][cid]={**item,'unavailable':'No authoritative primary table is available.'}
    for study,name in {'GSE194273':'edger334-publication-baseline','GSE322686':'sum20-baseline','GSE218522':'sum20-baseline_alphabetic'}.items():
        # Alpha does not affect signs. The control's primary q extraction is .05;
        # use alpha .10 for the source-aligned GSE218522 conclusion flags.
        path=OUT/'controls'/study/name/'results.tsv'
        if study=='GSE218522':
            from summarize_controls import variant
            table=variant(path,{'adjusted_p_value':'padj_alpha01'})
        else:table=read_table(path)
        result['controls'][study]={'control':name,**audit(table,pubs[study],RULES[study])}
    (OUT/'effect-direction-audit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    for cid in ['A073','A172','A052','A046','A175','A210','A033']:
        r=result['cases'].get(cid,{})
        print(cid,json.dumps({k:v for k,v in r.items() if k not in ['reversed_genes','zero_boundary_ids']}))
    print('best controls',{s:r['strict_sign_reversals'] for s,r in result['controls'].items()})


if __name__=='__main__':main()
