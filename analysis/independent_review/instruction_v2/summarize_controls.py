"""Compare controls to printed publication values on explicit fixed shared genes."""
import csv
import json
from pathlib import Path

import numpy as np
from numeric_compare import FIELDS,call_agreement,call_summary,compare,de_genes,fixed_shared_sets,read_table,save_fixed_sets

OUT=Path('results/instruction-study/independent-review-001')


def variant(path,field_map):
    table=read_table(path)
    with Path(path).open() as handle:
        rows=list(csv.DictReader(handle,delimiter='\t'))
    for row in rows:
        for dest,source in field_map.items():
            try:table[row['feature_id']][dest]=float(row[source])
            except (ValueError,TypeError):table[row['feature_id']][dest]=float('nan')
    return table


def main():
    report={'role':'investigator-only controls; no episode changed; controls informed by primary publication and labeled secondary evidence','studies':{}}
    for study in ['GSE194273','GSE322686','GSE218522']:
        publication=read_table(Path('data/instruction-study/release-002/private')/study/'publication.tsv')
        controls={}
        for p in sorted((OUT/'controls'/study).glob('*/results.tsv')):
            controls[p.parent.name]={'table':read_table(p),'path':str(p),'transform':None}
            if p.parent.name.startswith('sum20-baseline') and study=='GSE218522':
                controls[p.parent.name+'-alpha01']={'table':variant(p,{'adjusted_p_value':'padj_alpha01'}),'path':str(p),'transform':'use saved padj_alpha01 from same fit; effects and raw p unchanged'}
            if p.parent.name=='edger334-publication-baseline':
                controls['edger334-publication-baseline-unshrunk']={'table':variant(p,{'log2_fold_change':'unshrunk_log2_fold_change'}),'path':str(p),'transform':'replace only reported prior-count stabilized LFC with the same fitted model at prior.count=0; p and q exactly unchanged'}
        if not controls:continue
        # Controls with deliberately omitted pairing are compared on the same
        # core baseline/author gene sets below, with their missingness explicit.
        core=[v['table'] for k,v in controls.items() if 'unpaired' not in k]
        ids=fixed_shared_sets([publication]+core)
        stats={'publication':call_summary(publication),'fixed_shared_sets':save_fixed_sets(ids,OUT/'fixed-gene-sets'/study),'controls':{}}
        original_rule={'GSE194273':'q01','GSE322686':'q05','GSE218522':'p05_lfc06'}[study]
        original=de_genes(publication,original_rule)
        for identity,value in controls.items():
            table=value['table']
            stats['controls'][identity]={'path':value['path'],'transform':value['transform'],'own_table':call_summary(table),'all_shared':compare(table,publication),'fixed_shared':compare(table,publication,fixed_ids=ids),'publication_reported_DEGs':compare(table,publication,allowed=original),'standard_calls_vs_publication':call_agreement(table,publication),'agent_standard_vs_publication_original_calls':call_agreement(table,publication,b_rule=original_rule),'original_rule':original_rule,'original_rule_calls':len(de_genes(table,original_rule))}
            stats['controls'][identity]['original_rule_calls_vs_publication']=call_agreement(table,publication,a_rule=original_rule,b_rule=original_rule)
        report['studies'][study]=stats
    (OUT/'control-metrics.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    for study,stats in report['studies'].items():
        print(study,'fixed n',{k:v['n'] for k,v in stats['fixed_shared_sets'].items()})
        for name,r in stats['controls'].items():
            m=r['fixed_shared']['statistics']
            print(name,'LFC MSE',m[FIELDS[0]]['mse'],'p -log MSE',m[FIELDS[1]]['negative_log10_positive_only']['mse'],'q -log MSE',m[FIELDS[2]]['negative_log10_positive_only']['mse'],'DEGs',r['own_table']['up']+r['own_table']['down'])


if __name__=='__main__':main()
