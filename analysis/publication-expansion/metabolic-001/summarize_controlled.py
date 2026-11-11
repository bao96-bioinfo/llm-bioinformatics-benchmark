"""Compare every retained controlled table with full source and fixed blind support."""
from pathlib import Path
import csv,json,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from instruction_study.numerics import read_table,compare_tables,calls,FIELDS
from ai4de.artifacts import sha256_file

def main(study):
    base=ROOT/'results/publication-expansion/gap-review-metabolic-001'/study
    first=json.loads((base/'first_result.json').read_text())
    ep=ROOT/'runs/publication-expansion/primary-001/episodes'/(study+'__specific_covariate__opus-xhigh__r01')
    agentpath=ep/'task'/first['report']['analysis'].get('full_results_path','work/primary_results.tsv')
    agent=read_table(agentpath)
    paper=read_table(ROOT/'data/publication-expansion/screening-metabolic-001'/study/'publication.tsv')
    tables={'blind':agentpath}
    for p in sorted((base/'controlled').glob('*/work/alpha*.tsv')):
        if not p.stem.endswith('_details'):
            tables[p.parent.parent.name+'/'+p.stem]=p
    result={};rows=[];fixed_rows=[]
    for name,p in tables.items():
        table=read_table(p)
        scopes={'all_available':compare_tables(paper,table),'blind_features':compare_tables(paper,table,set(agent)),'publication_standard_DEGs':compare_tables(paper,table,calls(paper))}
        fixed={}
        for field in FIELDS:
            ids={k for k in set(paper)&set(agent)&set(table) if paper[k][field] is not None and agent[k][field] is not None and table[k][field] is not None}
            before=compare_tables(paper,agent,ids)[field]
            after=compare_tables(paper,table,ids)[field]
            fixed[field]={'n':len(ids),'before':before,'after':after}
            fixed_rows.append([name,field,len(ids),before['original']['mse'],after['original']['mse'],before['original']['pearson_r'],after['original']['pearson_r'],before['original']['spearman_rho'],after['original']['spearman_rho'],before['original']['median_absolute_difference'],after['original']['median_absolute_difference'],before.get('negative_log10',{}).get('mse'),after.get('negative_log10',{}).get('mse')])
        result[name]={'table_path':str(p.relative_to(ROOT)),'sha256':sha256_file(p),'scopes':scopes,'fixed_finite':fixed}
        for scope,c in scopes.items():
            for field in FIELDS:
                v=c[field]['original']; sr=c['standard_rule']
                rows.append([name,scope,field,c['first_rows'],c['second_rows'],c['shared_rows'],v['n'],v['mse'],v['pearson_r'],v['spearman_rho'],v['exact'],v['median_absolute_difference'],v['max_absolute_difference'],c[field]['missing_first'],c[field]['missing_second'],sr['first_DEGs'],sr['second_DEGs'],sr['overlap'],sr['first_positive_unassessed_in_second'],c[field].get('ratios',{}).get('median'),c[field].get('negative_log10',{}).get('mse')])
    (base/'controlled_metrics.json').write_text(json.dumps(result,indent=2)+'\n')
    with (base/'controlled_metrics.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['variant','scope','field','publication_rows','controlled_rows','shared_rows','paired_values','mse','pearson_r','spearman_rho','exact','median_abs_difference','max_abs_difference','missing_publication','missing_controlled','publication_DEGs','controlled_DEGs','overlap','publication_DEGs_unassessed','median_p_ratio','negative_log10_mse']);w.writerows(rows)
    with (base/'fixed_denominator_metrics.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['variant','field','n_finite_in_publication_blind_control','before_mse','after_mse','before_pearson_r','after_pearson_r','before_spearman_rho','after_spearman_rho','before_median_abs_difference','after_median_abs_difference','before_negative_log10_mse','after_negative_log10_mse']);w.writerows(fixed_rows)
    for name,r in result.items():
        if name=='blind' or 'alpha05_if_cooks' in name or 'alpha10_if_cooks' in name or 'alpha05_noif_nocooks' in name:
            c=r['scopes']['blind_features'];print(study,name,'MSE',*[round(c[f]['original']['mse'],10) if c[f]['original']['mse'] is not None else None for f in FIELDS],'rule',c['standard_rule'],flush=True)

if __name__=='__main__':main(sys.argv[1])
