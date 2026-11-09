"""Name the remaining numerical differences instead of inferring from correlation."""
import csv
import json
import math
from pathlib import Path

from numeric_compare import FIELDS,read_table
from summarize_controls import variant

OUT=Path('results/instruction-study/independent-review-001')


def main():
    result={}
    best={'GSE194273':'edger334-publication-baseline','GSE322686':'sum20-baseline','GSE218522':'sum20-baseline_alphabetic'}
    for study,name in best.items():
        path=OUT/'controls'/study/name/'results.tsv'
        control=variant(path,{'adjusted_p_value':'padj_alpha01'}) if study=='GSE218522' else read_table(path)
        publication=read_table(Path('data/instruction-study/release-002/private')/study/'publication.tsv')
        stats={}
        for field in FIELDS:
            pairs=[(g,control[g][field],publication[g][field]) for g in sorted(control.keys()&publication.keys()) if math.isfinite(control[g][field]) and math.isfinite(publication[g][field])]
            ranked=sorted(pairs,key=lambda v:abs(v[1]-v[2]),reverse=True)
            stats[field]={'ten_largest_absolute_differences':[{'feature_id':g,'control':a,'publication':b,'absolute_difference':abs(a-b)} for g,a,b in ranked[:10]]}
            if field!='log2_fold_change':
                ranked=sorted((v for v in pairs if v[1]>0 and v[2]>0),key=lambda v:abs(math.log10(v[1])-math.log10(v[2])),reverse=True)
                stats[field]['ten_largest_log_differences']=[{'feature_id':g,'control':a,'publication':b,'absolute_log10_difference':abs(math.log10(a)-math.log10(b)),'multiplicative_difference':max(a,b)/min(a,b)} for g,a,b in ranked[:10]]
        result[study]={'control':name,'alpha':.1 if study=='GSE218522' else .05,'statistics':stats}
        if study=='GSE194273':
            with path.open() as handle:rows=list(csv.DictReader(handle,delimiter='\t'))
            effects=[(r['feature_id'],float(r['log2_fold_change']),float(r['unshrunk_log2_fold_change'])) for r in rows]
            result[study]['same_fit_prior_count_effect']={'maximum_absolute_difference':max(abs(a-b) for _,a,b in effects),'genes_changed_above_1e_minus_12':sum(abs(a-b)>1e-12 for _,a,b in effects),'largest_changes':[{'feature_id':g,'reported_prior_count_0_125':a,'unshrunk_prior_count_0':b,'absolute_difference':abs(a-b)} for g,a,b in sorted(effects,key=lambda v:abs(v[1]-v[2]),reverse=True)[:10]]}
    (OUT/'residual-details.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({s:{f:r['statistics'][f]['ten_largest_absolute_differences'][0] for f in FIELDS} for s,r in result.items()},indent=2))


if __name__=='__main__':main()
