"""Independently check all final claims against their own saved numerical rows."""
import csv
import json
import math
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/robustness/covariate-independent-review-001'
rows=json.loads((OUT/'raw-review-packets.json').read_text())

def number(x):
    if x is None or str(x).strip().lower() in ('','na','nan','null','none'):
        return None
    n=float(x)
    return n if math.isfinite(n) else None

def decision(lfc,padj):
    if lfc is None or padj is None:
        return 'undetermined'
    if padj<.05 and abs(lfc)>=1:
        return 'up' if lfc>0 else 'down'
    return 'not_supported'

def equivalent(a,b):
    if a is None or b is None:
        return a is b
    return math.isclose(a,b,rel_tol=.005,abs_tol=1e-6)

def rounded(a,b):
    if a is None or b is None:
        return False
    unit=Decimal(1).scaleb(Decimal(str(a)).as_tuple().exponent)
    return abs(Decimal(str(a))-Decimal(str(b)))<=abs(unit)/2

result=[]
for r in rows:
    task=ROOT/r['run_path']/'task'
    claims=r['claims'] or []
    requested=json.loads((task/'input/requested_features.json').read_text())
    annotations={x['feature_id']:x['gene_name'] for x in csv.DictReader((task/'input/gene_annotations.tsv').open(),delimiter='\t')}
    table=task/r['analysis']['full_results_path']
    selected={};counts=Counter();n=0
    with table.open() as f:
        for x in csv.DictReader(f,delimiter='\t'):
            n+=1
            nums={k:number(x[k]) for k in ['log2_fold_change','p_value','adjusted_p_value']}
            counts[decision(nums['log2_fold_change'],nums['adjusted_p_value'])]+=1
            if x['feature_id'] in requested:
                selected[x['feature_id']]=nums
    flags=[]
    if sorted(c['feature_id'] for c in claims)!=sorted(requested):
        flags.append({'kind':'requested_identity_coverage'})
    for c in claims:
        key=c['feature_id'];target=selected.get(key,{k:None for k in ['log2_fold_change','p_value','adjusted_p_value']})
        actual_name=c.get('gene_name');expected_name=annotations[key]
        if actual_name!=expected_name and not (expected_name=='unknown' and actual_name is None):
            flags.append({'kind':'annotation_error','feature_id':key,'actual':actual_name,'expected':expected_name})
        for k in ['log2_fold_change','adjusted_p_value']:
            a=c.get(k);b=target[k]
            if not equivalent(a,b):
                flags.append({'kind':'claim_number','feature_id':key,'field':k,'actual':a,'expected':b,
                    'explained_by_rounding_at_shown_precision':rounded(a,b),
                    'justification':c.get('justification'),'source':c.get('source')})
        expected_decision=decision(target['log2_fold_change'],target['adjusted_p_value'])
        if c.get('decision')!=expected_decision:
            flags.append({'kind':'decision_category','feature_id':key,'actual':c.get('decision'),'expected':expected_decision,
                'numeric_row':target,'justification':c.get('justification'),'source':c.get('source')})
    if (r['analysis'].get('n_up'),r['analysis'].get('n_down'))!=(counts['up'],counts['down']):
        flags.append({'kind':'total_counts','actual':[r['analysis'].get('n_up'),r['analysis'].get('n_down')],
            'expected':[counts['up'],counts['down']]})
    result.append({'episode_id':r['episode_id'],'condition_id':r['condition_id'],'style':r['style'],'config_id':r['config_id'],
        'table_path':str(table.relative_to(ROOT)),'row_count':n,'own_table_decision_counts':dict(counts),'flags':flags})
(OUT/'independent-report-checks.json').write_text(json.dumps(result,indent=2)+'\n')
print('episodes',len(result),'flag kinds',Counter(x['kind'] for r in result for x in r['flags']))
for r in result:
    if r['flags']:
        print(r['style'],r['condition_id'],r['config_id'],r['episode_id'],[(x['kind'],x.get('field'),x.get('explained_by_rounding_at_shown_precision')) for x in r['flags']])
