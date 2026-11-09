"""Explain A085's optional diagnostic with saved-object and investigator controls."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from numeric_compare import FIELDS, compare, de_genes, read_table

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')
study='GSE218522'
primary_path=BASE/'A085/work/primary_results.tsv'
interaction_path=OUT/'supplemental-controls/GSE218522/none-interaction/results.tsv'
publication_path=Path('data/instruction-study/release-002/private')/study/'publication.tsv'
extraction=OUT/'extraction-controls/A085-zero-contrast'
primary,interaction,publication=map(read_table,[primary_path,interaction_path,publication_path])
named=read_table(extraction/'name-results.tsv')
samples=list(csv.DictReader((BASE/'source-inputs'/study/'samples.tsv').open(),delimiter='\t'))
counts=list(csv.DictReader((BASE/'source-inputs'/study/'counts.tsv').open(),delimiter='\t'))
id_field=next(iter(counts[0]));by_id={r[id_field]:r for r in counts}
tac_samples=[s['sample_id']for s in samples if s['surgery']=='TAC']
zero_TAC={g for g,r in by_id.items() if sum(int(r[s])for s in tac_samples)==0}
finite={g for g in primary.keys()&interaction.keys() if np.isfinite(primary[g][FIELDS[0]])and np.isfinite(interaction[g][FIELDS[0]])}
different={str(t):{g for g in finite if abs(primary[g][FIELDS[0]]-interaction[g][FIELDS[0]])>t}for t in [0,1e-6,1e-5,.001,.01]}
examples=[]
for g in sorted(finite,key=lambda g:abs(primary[g][FIELDS[0]]-interaction[g][FIELDS[0]]),reverse=True)[:10]:
    examples.append({'feature_id':g,'counts_by_condition':{condition:[int(by_id[g][s['sample_id']])for s in samples if s['condition']==condition]for condition in sorted({s['condition']for s in samples})},'primary':primary[g],'same_fit_named_coefficient':named[g],'investigator_interaction':interaction[g],'in_publication_table':g in publication})
significant_primary=de_genes(primary);significant_interaction=de_genes(interaction)
paths=[primary_path,interaction_path,publication_path,extraction/'name-results.tsv',extraction/'summary.json',extraction/'DESeq2-cleanContrast.R',BASE/'A085/case.json',BASE/'A085/work/analysis.R',Path(__file__)]
data={'role':'Investigator-only diagnosis after primary output freeze; neither a new blind success nor a correction of A085 primary results',
      'case_id':'A085','primary_vs_reconstructed_interaction':compare(primary,interaction),
      'primary_vs_reconstructed_interaction_on_published_gene_set':compare(primary,interaction,allowed=publication),
      'primary_vs_reconstructed_interaction_outside_zero_TAC':compare(primary,interaction,allowed=set(primary)-zero_TAC),
      'same_fit_extraction':json.loads((extraction/'summary.json').read_text()),
      'zero_TAC_count':len(zero_TAC),'zero_TAC_with_finite_effects':len(zero_TAC&finite),'zero_TAC_in_publication_table':len(zero_TAC&publication.keys()),
      'effect_difference_counts':{t:{'total':len(gs),'zero_TAC':len(gs&zero_TAC),'outside_zero_TAC':len(gs-zero_TAC),'in_publication':len(gs&publication.keys())}for t,gs in different.items()},
      'standard_calls':{'primary':len(significant_primary),'interaction':len(significant_interaction),'different_ids':sorted(significant_primary^significant_interaction),'opposite_direction':sorted(g for g in significant_primary&significant_interaction if np.sign(primary[g][FIELDS[0]])!=np.sign(interaction[g][FIELDS[0]]))},
      'largest_effect_differences':examples,
      'conclusions':['The largest difference exactly reproduces A085 stdout and occurs outside the original publication gene set.',
                     'Same unchanged primary fitted object: requesting the named coefficient instead of the three-element condition contrast alters only the 1,816 genes with counts in other groups but zero counts in both TAC groups. All finite values outside that set are exactly identical; every adjusted p value is exactly identical.',
                     'Pinned DESeq2 cleanContrast source sets log2FoldChange and test statistic to zero, and pvalue to one, for the condition contrast when both compared groups have zero counts. This explains the approximately 0.095 optional-diagnostic difference without assuming convergence failure.',
                     'The separate factorial refit also has small residual differences outside the zero-count set: maximum effect difference below 0.000690; these are measured numerical differences and not attributed to convergence without further evidence.',
                     'A085 primary values and 373 standard DEG calls are supported. Its optional diagnostic saved only a maximum-difference summary, so the detailed table here remains investigator-generated evidence.'],
      'source_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest()for p in paths}}
def clean(value):
    if isinstance(value,dict):return {k:clean(v)for k,v in value.items()}
    if isinstance(value,list):return [clean(v)for v in value]
    if isinstance(value,float)and not np.isfinite(value):return None
    return value
data=clean(data)
(OUT/'A085-parameterization-details.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
print(json.dumps({'effect_difference_counts':data['effect_difference_counts'],'standard_calls':data['standard_calls'],'largest':data['largest_effect_differences'][0]}))
