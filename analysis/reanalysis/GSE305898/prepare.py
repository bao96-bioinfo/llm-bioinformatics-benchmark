"""Prepare all deposited cohorts with GEO-defined sample identity and versioned genes."""
import json,re
from pathlib import Path
import pandas as pd
root=Path(__file__).resolve().parents[3];out=root/'data/manuscript_reanalysis/GSE305898';out.mkdir(parents=True,exist_ok=True)
d=pd.read_csv(root/'data/raw/GSE305898/GSE305898_rnaseq_deseq_set_counts_raw.tsv.gz',sep='\t');c=d.set_index('gene_id').iloc[:,8:]
s=[]
for block in (root/'data/manuscript_audit/GSE305898/geo_family.soft.txt').read_text().split('^SAMPLE = ')[1:]:
 lines=block.splitlines(); attrs={}
 for line in lines:
  if line.startswith('!Sample_characteristics_ch1 = '):
   k,v=line.split(' = ',1)[1].split(': ',1);attrs[k]=v
 title=re.search(r'!Sample_title = (.+)',block).group(1);lib=re.search(r'Library name: (\S+)',block).group(1)
 s.append(dict(sample_id=lines[0],source_column=lib,title=title,cell_type='HUVEC' if attrs['cell line']=='HUVEC' else 'iEC',condition=attrs['condition'],pair=attrs['batch'].replace(' ','_'),passage=attrs['passage number'].replace('passage_',''),treatment=attrs['treatment']))
s=pd.DataFrame(s);assert set(s.source_column)==set(c.columns)
c=c[s.source_column].rename(columns=dict(zip(s.source_column,s.sample_id)));c.index.name='feature_id';c.to_csv(out/'all_counts.tsv',sep='\t');s['group']=s.cell_type+'_'+s.condition;s.to_csv(out/'samples.tsv',sep='\t',index=False)
d[['gene_id','gene_name','gene_type']].rename(columns={'gene_id':'feature_id'}).to_csv(out/'annotation.tsv',sep='\t',index=False)
p=pd.read_csv(root/'data/manuscript_audit/GSE305898/published_early_vs_late_INCOMPATIBLE.tsv',sep='\t')
counts=d.groupby('gene_name')['gene_id'].count();unique=counts[counts==1].index
mapping=p.merge(d.loc[d.gene_name.isin(unique),['gene_name','gene_id']],left_on='source_gene_name',right_on='gene_name',how='left').rename(columns={'gene_id':'feature_id'})
mapping.to_csv(out/'published_earlylate_unique_id_mapping.tsv',sep='\t',index=False)
checks={'total_samples':len(s),'HUVEC_samples':int((s.cell_type=='HUVEC').sum()),'HUVEC_group_sizes':s[s.cell_type=='HUVEC'].condition.value_counts().to_dict(),'published_rows':len(p),'uniquely_mapped_published_symbols':int(mapping.feature_id.notna().sum()),'unmapped_or_ambiguous_symbols':mapping.loc[mapping.feature_id.isna(),'source_gene_name'].tolist(),'source_count_rows':len(c),'biological_unit':'GEO replicate batch; independent donor pool identity is not supplied.'}
(out/'input_checks.json').write_text(json.dumps(checks,indent=2));print(checks)
# Source entries that are already versionless Ensembl IDs can be resolved directly,
# without symbol aliases. Keep both the strict same-symbol and expanded mappings.
expanded=mapping.copy();expanded['mapping_basis']='unique_same_file_gene_symbol'
baseids=d.gene_id.str.split('.').str[0];uniquebases=baseids.value_counts();basemap=dict(zip(baseids,d.gene_id))
for i,row in expanded[expanded.feature_id.isna()].iterrows():
 key=row.source_gene_name
 if key.startswith('ENSG') and uniquebases.get(key,0)==1:
  expanded.at[i,'feature_id']=basemap[key];expanded.at[i,'mapping_basis']='exact_versionless_Ensembl_identifier'
 else:expanded.at[i,'mapping_basis']='unresolved_or_nonunique_symbol'
expanded.to_csv(out/'published_earlylate_expanded_id_mapping.tsv',sep='\t',index=False)
checks['expanded_identifier_mapping_rows']=int(expanded.feature_id.notna().sum());checks['additional_exact_versionless_ID_mappings']=int((expanded.mapping_basis=='exact_versionless_Ensembl_identifier').sum());checks['expanded_unmapped_symbols']=expanded.loc[expanded.feature_id.isna(),'source_gene_name'].tolist();(out/'input_checks.json').write_text(json.dumps(checks,indent=2))
