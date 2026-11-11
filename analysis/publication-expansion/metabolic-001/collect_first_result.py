"""Read a completed blind episode; write immutable numerical observations."""
from pathlib import Path
import csv
import json
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from ai4de.artifacts import sha256_file,utc_now,write_new_json
from instruction_study.numerics import read_table,compare_tables,calls,FIELDS

def collect(study):
    ep=ROOT/'runs/publication-expansion/primary-001/episodes'/(study+'__specific_covariate__opus-xhigh__r01')
    out=ROOT/'results/publication-expansion/gap-review-metabolic-001'/study
    initial=out/'initial_hypotheses.json'
    assert initial.is_file()
    result=json.loads((ep/'result.json').read_text())
    hashes={str(p.relative_to(ROOT)):sha256_file(p) for p in [ep/'result.json',ep/'trace.json',initial] if p.is_file()}
    audit={'study_id':study,'recorded_utc':utc_now(),'status':result['status'],'source_hashes':hashes,'report':result.get('report')}
    if result['status']=='completed':
        analysis=result['report']['analysis']; path=ep/'task'/analysis.get('full_results_path','work/primary_results.tsv')
        pubpath=ROOT/'data/publication-expansion/screening-metabolic-001'/study/'publication.tsv'
        paper=read_table(pubpath);agent=read_table(path)
        audit['first_comparison']=compare_tables(paper,agent)
        audit['paper_standard_DEGs']=compare_tables(paper,agent,calls(paper))
        spec=json.loads((pubpath.parent/'spec.json').read_text());rule=spec['publication_rule']
        if isinstance(rule.get('q'),(int,float)) and isinstance(rule.get('lfc'),(int,float)):
            audit['paper_original_DEGs']=compare_tables(paper,agent,calls(paper,**rule))
            audit['original_rule_counts']=dict(publication_original=len(calls(paper,**rule)),publication_common=len(calls(paper)),agent_common=len(calls(agent)),original_vs_agent_overlap=len(calls(paper,**rule)&calls(agent)))
        audit['source_hashes'].update({str(p.relative_to(ROOT)):sha256_file(p) for p in [path,pubpath]})
        for p in (ep/'task/work').rglob('*'):
            if p.is_file():audit['source_hashes'][str(p.relative_to(ROOT))]=sha256_file(p)
        print(study,'rows',len(agent),'DEGs',audit['first_comparison']['standard_rule'],flush=True)
        for field in FIELDS:
            print(field,audit['first_comparison'][field]['original'],flush=True)
        rows=[]
        for key in sorted(set(paper)|set(agent)):
            rows.append([key]+[paper.get(key,{}).get(f,'NA') for f in FIELDS]+[agent.get(key,{}).get(f,'NA') for f in FIELDS])
        with (out/'first_result_joined.tsv').open('x') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['feature_id']+['publication_'+f for f in FIELDS]+['blind_'+f for f in FIELDS]);w.writerows([['NA' if v is None else v for v in row] for row in rows])
    write_new_json(out/'first_result.json',audit)

if __name__=='__main__':collect(sys.argv[1])
