"""Match every saved numerical output to controlled fits; never rerun an agent."""
import json
import csv
from collections import Counter
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/robustness/covariate-independent-review-001'
GRID=ROOT/'results/robustness/covariate-diagnostics-001'
RELEASE=ROOT/'data/robustness/release-001'
rows=json.loads((OUT/'raw-review-packets.json').read_text())
maps={f'C{i:02}':json.loads((RELEASE/f'private/C{i:02}.json').read_text()) for i in range(22)}
ids=maps['C00']['original_ids'];index={key:i for i,key in enumerate(ids)}
fields=['log2_fold_change','p_value','adjusted_p_value']

def array(path, mapping=None):
    with path.open() as stream:
        reader=csv.DictReader(stream,delimiter='\t')
        rows=list(reader)
    keys=[r['feature_id'] for r in rows]
    if mapping:
        keys=[mapping['id_to_original'][x] for x in keys]
    values=np.array([[float(r[k]) if r[k].lower() not in ('na','nan','','null') else np.nan for k in fields] for r in rows])
    if mapping:
        values[:,0]*=mapping['direction']
    a=np.full((len(ids),3),np.nan)
    indices=np.array([index[k] for k in keys])
    a[indices]=values
    return a,set(keys)

fits=[]
for f in sorted(GRID.glob('*/work/*_aligned.tsv')):
    parent=f.parent.parent
    if not (parent/'execution.json').exists():
        continue
    data,present=array(f)
    label=f.stem.replace('_aligned','')
    summary=json.loads((f.parent/'summary.json').read_text())
    fits.append({'path':str(f.relative_to(ROOT)), 'method':parent.name+'/'+label,
        'array':data, 'present':present,'finite_counts':np.isfinite(data).sum(axis=0),
        'summary':summary['results'][label],'initial_filter':summary['initial_filter'],'orientation':summary['orientation']})
assert len(fits)==48, f'Need complete12-fit grid/48 extracted results, got{len(fits)}'
records=[]
for r in rows:
    path=ROOT/r['run_path']/'task'/r['analysis']['full_results_path']
    data,present=array(path,maps[r['condition_id']])
    finite=np.isfinite(data);counts=finite.sum(axis=0)
    candidates=[x for x in fits if np.array_equal(x['finite_counts'],counts)]
    if not candidates:
        candidates=fits
    comparisons=[]
    for f in candidates:
        other=f['array'];ofinite=np.isfinite(other)
        missing=int((finite!=ofinite).sum())
        both=finite&ofinite
        disagree=int((both&~np.isclose(data,other,rtol=.005,atol=1e-6,equal_nan=True)).sum())
        d=np.abs(data-other)
        comparisons.append((missing+disagree, missing,disagree,float(np.nansum(d)),f))
    comparisons.sort(key=lambda x:x[:4])
    matches=[x[4]['method'] for x in comparisons if x[0]==0]
    best=comparisons[0];f=best[4];other=f['array'];both=finite&np.isfinite(other)
    metric={}
    for j,field in enumerate(fields):
        left=data[both[:,j],j];right=other[both[:,j],j]
        d=np.abs(left-right)
        metric[field]={'finite_shared':len(left),'exact':int((left==right).sum()),
            'max_absolute_difference':float(d.max()) if len(d) else None,
            'within_tolerance':int(np.isclose(left,right,rtol=.005,atol=1e-6).sum())}
        if j:
            positive=(left>0)&(right>0)
            logratio=np.abs(np.log10(left[positive])-np.log10(right[positive]))
            metric[field]['max_positive_ratio']=float(10**logratio.max()) if len(logratio) else None
    records.append({'episode_id':r['episode_id'],'style':r['style'],'condition_id':r['condition_id'],'config_id':r['config_id'],
        'finite_counts':counts.tolist(),'matching_controlled_methods':matches,
        'best_method':f['method'],'initial_filter':f['initial_filter'],'fit_orientation':f['orientation'],
        'missing_numeric_cells_vs_best':best[1],'disagreeing_numeric_cells_vs_best':best[2],
        'output_rows':len(present),'grid_rows':len(f['present']),
        'output_only_rows':len(present-f['present']),'grid_only_rows':len(f['present']-present),
        'best_fit_metrics':metric,'best_fit_summary':f['summary'],
        'evidence':[str(path.relative_to(ROOT)),f['path'],str(Path(f['path']).parent.parent/'execution.json'),r['code_path']]})
(OUT/'controlled-matches.json').write_text(json.dumps({'n_episodes':len(records),'n_controlled_tables':len(fits),'rows':records},indent=2)+'\n')
print('Matched',sum(bool(r['matching_controlled_methods']) for r in records),'of',len(records))
print('best methods',Counter(r['best_method'] for r in records))
for r in records:
    if not r['matching_controlled_methods']:
        print('UNMATCHED',r['episode_id'],r['style'],r['condition_id'],r['config_id'],r['best_method'],r['missing_numeric_cells_vs_best'],r['disagreeing_numeric_cells_vs_best'])
