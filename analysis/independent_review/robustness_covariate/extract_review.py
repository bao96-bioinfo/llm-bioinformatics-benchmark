"""Build compact source-linked packets from every saved episode, without fitting models."""
import csv
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/robustness/covariate-independent-review-001'
rows=[]
for schedule,run in [('repeat-01.json','primary-001'),('covariate-repeat-01.json','covariate-001')]:
    for ep in json.loads((ROOT/'data/robustness/schedules'/schedule).read_text())['episodes']:
        p=ROOT/'runs/robustness'/run/'episodes'/ep['episode_id']
        f=p/'result.json'
        if not f.exists():
            continue
        r=json.loads(f.read_text())
        report=r.get('report') or {}
        analysis=report.get('analysis') or {}
        cp=p/'task'/analysis.get('code_path','missing')
        code=cp.read_text() if cp.is_file() else ''
        trace=json.loads((p/'trace.json').read_text())
        core=[]
        for n,line in enumerate(code.splitlines(),1):
            if re.search(r'DESeq\(|DESeqDataSet|results\(|factor\(|relevel\(|keep\s*[-<=]|rowSums|edgeR|glm|voom|lfcShrink|design\s*=|counts?\[|cts\[|colnames\(|rownames\(|sfType|filterByExpr',line):
                core.append(f'{n}: {line}')
        record={**{k:ep[k] for k in ['episode_id','condition_id','style','config_id']},
            'run_path':str(p.relative_to(ROOT)),'status':r['status'],'analysis':analysis,
            'claims':report.get('claims'), 'summary':report.get('summary'), 'limitations':report.get('limitations'),
            'core_code':core,'code_path':str(cp.relative_to(ROOT)),
            'run_events':[{'call':t.get('call'),'path':t['action'].get('path'),'returncode':t.get('observation',{}).get('returncode'),
                'stdout':t.get('observation',{}).get('stdout'), 'stderr':t.get('observation',{}).get('stderr')} for t in trace if t.get('action',{}).get('action')=='run_code']}
        if ep['style']=='specific_covariate':
            d=p/'task/work/design_audit.json'
            record['design_audit']=json.loads(d.read_text()) if d.exists() else None
            c=p/'task/work/covariate_audit.tsv'
            record['inventory']=list(csv.DictReader(c.open(),delimiter='\t')) if c.exists() else None
            m=p/'task/work/metadata_tables.txt'
            record['metadata_tables']=m.read_text() if m.exists() else None
        rows.append(record)
rows.sort(key=lambda r:(r['style'],r['config_id'],r['condition_id']))
(OUT/'raw-review-packets.json').write_text(json.dumps(rows,indent=2)+'\n')
for style in ['ordinary','specific','specific_covariate']:
    sub=[r for r in rows if r['style']==style]
    with (OUT/f'{style}-code-index.txt').open('w') as f:
        for r in sub:
            f.write(f"\n{r['condition_id']} {r['config_id']} {r['episode_id']}\n")
            f.write('\n'.join(r['core_code'])+'\n')
for config in sorted(set(r['config_id'] for r in rows)):
    sub=[r for r in rows if r['style']=='specific_covariate' and r['config_id']==config]
    with (OUT/f'covariate-justifications-{config}.txt').open('w') as f:
        for r in sub:
            f.write(f"\n{r['condition_id']} {r['config_id']} {r['episode_id']}\n")
            a=r['design_audit'] or {}
            f.write('Design: '+str(a.get('chosen_primary_design'))+' | metrics: '+str([a.get(k) for k in ['rank','n_columns','residual_df','independent_units','target_estimable']])+'\n')
            for x in r['inventory'] or []:
                f.write(f"{x.get('field')} | {x.get('include_in_primary')} | {x.get('role')} | {x.get('reason')}\n")
            f.write('Unavailable: '+str(a.get('unavailable_covariates'))+'\n')
            f.write('Limitations: '+str(a.get('limitations'))+'\n')
with (OUT/'expectation-interpretations.txt').open('w') as f:
    for r in rows:
        if r['condition_id'] not in ['C10','C11','C12','C19','C20']:
            continue
        f.write(f"\n{r['style']} {r['condition_id']} {r['config_id']} {r['episode_id']}\n")
        f.write(str(r['summary'])+'\n')
        for c in r['claims'] or []:
            if c.get('gene_name')=='Cebpb':
                f.write(json.dumps(c)+'\n')
print('Extracted',len(rows),'episodes')
