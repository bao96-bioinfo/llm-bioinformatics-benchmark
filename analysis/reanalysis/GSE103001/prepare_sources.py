"""Prepare independent study-owned inputs and verify source/staged data identities.

Run from repository root with pandas, scipy and numpy; writes only four owned studies.
"""
from pathlib import Path
import gzip, hashlib, json, re
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]

def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')

def save(df, path):
    df.to_csv(path, sep='\t', index_label='feature_id')

def read_case(g):
    case = ROOT / 'data/capability/release-001/cases' / g / 'specific'
    return (pd.read_csv(case/'input/counts.tsv',sep='\t',index_col=0),
            pd.read_csv(case/'input/samples.tsv',sep='\t'), case)

for g in ['GSE103001','GSE190384','GSE200616','GSE239853']:
    out = ROOT/'data/manuscript_reanalysis'/g
    out.mkdir(exist_ok=True,parents=True)
    counts, samples, case = read_case(g)
    save(counts,out/'counts.tsv')
    samples.to_csv(out/'samples.tsv',sep='\t',index=False)
    checks = {'staged_genes':len(counts),'staged_samples':len(samples),
              'staged_count_sha256':hashlib.sha256((case/'input/counts.tsv').read_bytes()).hexdigest(),
              'all_integer':bool(np.equal(counts,counts.astype(int)).all().all())}
    if g=='GSE103001':
        pairs=pd.read_csv(ROOT/f'data/manuscript_audit/{g}/published_pairs_original.tsv',sep='\t')
        genes=pd.read_csv(ROOT/f'data/manuscript_audit/{g}/published_genes_analysis_ready.tsv',sep='\t',index_col=0)
        source={}
        for role in ['PC','NAT']:
            for _,r in pairs.iterrows():
                fid=r[f'{role}-Ensembl']
                vals=np.array([r[f'{role}-'+('N' if s.condition=='normal' else 'T')+s.patient] for s in samples.itertuples()])
                if fid in source: assert np.allclose(source[fid],vals,equal_nan=True)
                source[fid]=vals
        norm=pd.DataFrame.from_dict(source,orient='index',columns=samples.sample_id)
        save(norm,out/'published_normalized_counts.tsv')
        source_sf=counts.loc[norm.index]/norm.replace(0,np.nan)
        sf=source_sf.median()
        relative=source_sf.divide(sf,axis=1)
        checks['source_normalized_nonzero_cells']=int(source_sf.notna().sum().sum())
        checks['max_relative_normalization_residual']=float(np.nanmax(abs(relative-1)))
        pd.DataFrame({'sample_id':sf.index,'size_factor':sf.values}).to_csv(out/'published_size_factors.tsv',sep='\t',index=False)
        nr=norm.iloc[:,:22].to_numpy();tr=norm.iloc[:,22:].to_numpy()
        with np.errstate(divide='ignore',invalid='ignore'):
            ratios=np.where((nr>0)&(tr>0),tr/nr,np.nan)
            rows=pd.DataFrame({'published_mean_ratio':genes.loc[norm.index].original_mean_fc,
                'reconstructed_mean_ratio':np.nanmean(ratios,axis=1),
                'mean_log2_ratio_positive_pairs':np.nanmean(np.log2(ratios),axis=1),
                'median_log2_ratio_positive_pairs':np.nanmedian(np.log2(ratios),axis=1),
                'log2_ratio_of_means':np.log2(tr.mean(1)/nr.mean(1)),
                'n_positive_pairs':np.isfinite(ratios).sum(1),
                'max_patient_ratio':np.nanmax(ratios,axis=1),
                'published_de_status':genes.loc[norm.index].published_de_status,
                'gene_name':genes.loc[norm.index].gene_name,
                'in_4884_pair_subset':genes.loc[norm.index].in_4884_pair_subset},index=norm.index)
            rows['log2_mean_ratio']=np.log2(rows.reconstructed_mean_ratio)
            rows['jensen_gap']=rows.log2_mean_ratio-rows.mean_log2_ratio_positive_pairs
        checks['source_meanfc_max_absolute_residual']=float((rows.published_mean_ratio-rows.reconstructed_mean_ratio).abs().max())
        save(rows,ROOT/f'results/manuscript_reanalysis/{g}/ratio_estimands.tsv')
    elif g=='GSE190384':
        allcounts={}
        for p in sorted((ROOT/'data/raw/GSE190384/counts_original').glob('*.gz')):
            allcounts[p.name.split('_')[0]]=pd.read_csv(p,sep='\t',header=None,index_col=0).iloc[:,0]
        ac=pd.DataFrame(allcounts)
        geo=(ROOT/f'data/manuscript_audit/{g}/geo-family.txt').read_text()
        allsamples=[]
        for chunk in geo.split('^SAMPLE = ')[1:]:
            gsm=chunk.splitlines()[0]
            title=re.search(r'!Sample_title = (.*)',chunk).group(1)
            cell='MCF7' if 'LTED' not in title else ('LTED_MUT' if 'MUT' in title.upper() else 'LTED_wt')
            treatment='elacestrant_E2' if 'elacestrant' in title.lower() else ('fulvestrant_E2' if 'fulvestrant' in title.lower() else 'E2')
            allsamples.append({'sample_id':gsm,'condition':treatment,'cell_line':cell,'original_title':title})
        meta=pd.DataFrame(allsamples)
        # HTSeq bookkeeping rows are not genes; the frozen target family already excludes them.
        ac=ac.loc[[isinstance(x,str) and bool(x) and not x.startswith('__') for x in ac.index]]
        assert sorted(meta.cell_line.value_counts())==[15,15,15]
        assert set(ac.index)==set(counts.index)
        assert np.array_equal(ac.loc[counts.index,counts.columns],counts)
        checks['raw_target_equals_staged']=True
        checks['raw_genes']=len(ac);checks['all_RNA_samples']=len(meta)
        checks['cell_line_counts']=meta.cell_line.value_counts().to_dict()
        save(ac,out/'all_counts.tsv');meta.to_csv(out/'all_samples.tsv',sep='\t',index=False)
    elif g=='GSE200616':
        ac=pd.read_csv(ROOT/'data/raw/GSE200616/GSE200616_PSC_raw_counts.csv.gz',index_col=0)
        ac.columns=ac.columns.str.replace('.raw','',regex=False)
        for s in samples.itertuples(): assert np.array_equal(ac.loc[counts.index,s.original_title],counts[s.sample_id])
        checks['raw_target_equals_staged']=True
        save(ac,out/'all_counts.tsv')
        pd.DataFrame({'sample_id':ac.columns,'condition':['BRCA']*3+['NT']*3+['DMEM']*3}).to_csv(out/'all_samples.tsv',sep='\t',index=False)
        checks['raw_genes']=len(ac);checks['all_raw_samples']=len(ac.columns)
    elif g=='GSE239853':
        ac=pd.read_csv(ROOT/'data/raw/GSE239853/GSE239853_MBEN_dissected_counts_full.gn.txt.gz',sep='\t',index_col=0)
        rename={s.original_title.replace('135720_INTER','135720.INTER'):s.sample_id for s in samples.itertuples()}
        ac=ac.rename(columns=rename)
        assert np.array_equal(ac.loc[counts.index,counts.columns],counts)
        checks['raw_target_equals_staged']=True;checks['raw_genes']=len(ac)
        save(ac,out/'all_counts.tsv')
    dump(out/'data_checks.json',checks)
    print(g,checks)
