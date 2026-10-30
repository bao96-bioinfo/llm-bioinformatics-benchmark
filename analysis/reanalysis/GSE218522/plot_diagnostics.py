"""Generate standalone scientific diagnostic figures from executed outputs."""
from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[3]
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.facecolor':'white','savefig.facecolor':'white'})
BLUE='#21618c';ORANGE='#cc6b35';GREEN='#23826d';GRAY='#7b8692'
def rows(path):
    with Path(path).open() as f:
        out=list(csv.DictReader(f,delimiter='\t'))
    for r in out:
        for k,v in r.items():
            if k in ['feature_id','gene_id','chromosome','gene','comparison']:continue
            try:r[k]=float(v)
            except (ValueError,TypeError):pass
    return out
def table(study,name):return {r['feature_id']:r for r in rows(ROOT/f'results/manuscript_reanalysis/{study}/{name}.tsv')}
def pubtable(study):return {r['feature_id']:r for r in rows(ROOT/f'data/manuscript_reanalysis/{study}/published_full.tsv')}
def pointpanel(ax,study,gene,models,labels,cutoff=None):
    data=[table(study,m)[gene] for m in models];ys=np.arange(len(data));x=[r['log2_fold_change'] for r in data]
    se=[r.get('lfcSE',np.nan) for r in data]
    if all(isinstance(v,float) and np.isfinite(v) for v in se):ax.errorbar(x,ys,xerr=1.96*np.array(se),fmt='o',color=BLUE,capsize=3)
    else:ax.scatter(x,ys,s=48,color=BLUE)
    ax.set_yticks(ys,labels);ax.invert_yaxis();ax.set_xlabel('log2 fold change'+ (' (95% Wald interval)' if all(np.isfinite(se)) else ''))
    if cutoff is not None:ax.axvline(cutoff,color=ORANGE,ls='--',lw=1,label='Benchmark effect cutoff');ax.legend(loc='best',frameon=False,fontsize=8)
    for i,r in enumerate(data):
        q=r.get('padj_alpha01',r['adjusted_p_value']) if study=='GSE218522' and models[i]=='twentyfour_published_family' else r['adjusted_p_value']
        ax.text(.99,i,f'q={q:.3g}',ha='right',va='center',transform=ax.get_yaxis_transform(),fontsize=8,color=GRAY)
    ax.margins(x=.35)
def scatterpanel(ax,study,baseline,reconstruction):
    pub=pubtable(study)
    for name,color,label in [(baseline,ORANGE,'Endpoint-only fit'),(reconstruction,BLUE,'Joint-cohort reconstruction')]:
        fit=table(study,name);ids=sorted(set(pub)&set(fit));xy=[]
        for g in ids:
            p=pub[g]['p_value'];q=fit[g]['p_value']
            if isinstance(p,float) and isinstance(q,float) and p>0 and q>0:xy.append((-np.log10(p),-np.log10(q)))
        a=np.array(xy);ax.scatter(a[:,0],a[:,1],s=3,alpha=.2,color=color,label=label,rasterized=True)
    lim=max(ax.get_xlim()[1],ax.get_ylim()[1]);ax.plot([0,lim],[0,lim],color=GRAY,lw=.8,ls='--');ax.set_xlim(0,lim);ax.set_ylim(0,lim)
    ax.set_xlabel('Published −log10(raw P)');ax.set_ylabel('Reconstructed −log10(raw P)');ax.legend(frameon=False,fontsize=8,loc='upper left')
def save(fig,study,caption):
    fig.subplots_adjust(left=.25,right=.98,bottom=.2,top=.82,wspace=.45)
    fig.text(.02,.025,caption,fontsize=9,color='#44505c',va='bottom',wrap=True)
    p=ROOT/f'results/manuscript_reanalysis/{study}/diagnostic_summary.png';fig.savefig(p,dpi=170);plt.close(fig)
for study,gene,models,labels,title,baseline,full,caption in [
 ('GSE218522','Myh6',['twelve_benchmark_family','twelve_published_family','twelve_published_family_full_sizefactors','twentyfour_published_family'],['12 TAC: benchmark family','12 TAC: paper family','12 TAC: paper family + 24-size factors','24 mice: paper family'],'Myh6 significance changes with the fitting cohort','twelve_published_family','twentyfour_published_family','All 19,864 published gene IDs equal total counts >20 over 24 mice. Joint fit plus alpha=.1 recovers all 2,226 published q<.05 calls.'),
 ('GSE322686','Saa1',['six_as_staged','six_benchmark_genes','six_published_family','nine_published_family'],['6 endpoints: frozen family','6 endpoints: remove counters','6 endpoints: paper family','9 mice: paper family'],'The nine-sample reconstruction reproduces the paper','six_published_family','nine_published_family','All 17,342 published genes equal biological rows with total counts >20 over nine mice. All 5,640 q<.05 calls are reproduced.')]:
    fig,ax=plt.subplots(1,2,figsize=(13,5));fig.suptitle(f'{study} · {title}',fontsize=14,y=.96)
    pointpanel(ax[0],study,gene,models,labels,1 if study=='GSE218522' else None);ax[0].set_title(gene+' · same endpoint contrast');scatterpanel(ax[1],study,baseline,full);ax[1].set_title('Complete matched published gene table');save(fig,study,caption)
study='GSE184233';fig,ax=plt.subplots(1,2,figsize=(13,5));fig.suptitle(study+' · Cldn4 is significant, but below the added effect cutoff',fontsize=14,y=.96)
models=['DESeq2_blocked_benchmark_family','DESeq2_unblocked_benchmark_family','legacy_edgeR_blocked_benchmark_family','legacy_edgeR_unblocked_benchmark_family'];labels=['DESeq2 · time adjusted','DESeq2 · unadjusted','edgeR 3.28.1 · time adjusted','edgeR 3.28.1 · unadjusted'];pointpanel(ax[0],study,'12740',models,labels,1);ax[0].set_title('Cldn4 · CIA / naive')
counts=[sum(r['adjusted_p_value']<.05 for r in table(study,m).values() if isinstance(r['adjusted_p_value'],float)) for m in models];ax[1].barh(np.arange(4),counts,color=[BLUE,BLUE,GREEN,GREEN]);ax[1].set_yticks(np.arange(4),['DESeq2 adjusted','DESeq2 unadjusted','edgeR adjusted','edgeR unadjusted']);ax[1].invert_yaxis();ax[1].set_xlabel('Genes with q < .05');ax[1].set_title('Same 16,762-gene family');save(fig,study,'All four models retain a positive Cldn4 effect with q<.05. Time and engine affect genome-wide calls; the |log2FC|≥1 reporting rule explains this marker call.')
study='GSE271603';source=json.loads((ROOT/f'registry/manuscript_audit/{study}.json').read_text());fit=table(study,'legacy_paired_limma_paper_filter');ref={r['feature_id']:r for r in rows(ROOT/f'data/capability/release-001/cases/{study}/specific/_reference/full_results.tsv')};claims=source['claims'];fig,ax=plt.subplots(1,2,figsize=(13,5.7));fig.suptitle(study+' · All ten figure callouts survive the paired limma reconstruction',fontsize=14,y=.96)
y=np.arange(len(claims));ax[0].scatter([fit[c['feature_id']]['log2_fold_change'] for c in claims],y-.12,color=BLUE,label='Paired limma-trend',s=28)
for i,c in enumerate(claims):
    if c['feature_id'] in ref:ax[0].scatter(ref[c['feature_id']]['log2_fold_change'],i+.12,color=ORANGE,s=28)
    else:ax[0].text(.1,i+.16,'not tested by frozen filter',fontsize=7,color=ORANGE)
ax[0].scatter([],[],color=ORANGE,label='Frozen DESeq2');ax[0].set_yticks(y,[c['gene'] for c in claims]);ax[0].invert_yaxis();ax[0].axvline(0,color=GRAY,lw=.8);ax[0].set_xlabel('log2FC: LYVE-1 negative / positive');ax[0].legend(frameon=False,fontsize=8);ax[0].set_title('Figure sign harmonized to task contrast')
names=['legacy_paired_limma_paper_filter','legacy_paired_limma_benchmark_filter','legacy_unpaired_limma_paper_filter'];vals=[sum(isinstance(r['adjusted_p_value'],float) and r['adjusted_p_value']<.05 and abs(r['log2_fold_change'])>=1 for r in table(study,n).values()) for n in names];ax[1].barh(np.arange(3),vals,color=[BLUE,ORANGE,GRAY]);ax[1].set_yticks(np.arange(3),['Paired · paper CPM filter','Paired · benchmark filter','Unpaired · paper CPM filter']);ax[1].invert_yaxis();ax[1].set_xlabel('Genes with q<.05 and |log2FC|≥1');ax[1].set_title('Filter and pairing controls');save(fig,study,'Il17f and Csf2 pass the paper CPM rule but fail the frozen count rule. They are unassessed in all 30 specific runs and recovered in 23/30 ordinary runs.')
study='GSE254695';fig,ax=plt.subplots(1,2,figsize=(13,5.5));fig.suptitle(study+' · Gene biotype and batch adjustment explain distinct differences',fontsize=14,y=.96)
models=['benchmark_as_staged','coding_benchmark_filter','coding_all','coding_count2_both_donor_only','coding_count2_both_without_donor52'];labels=['Frozen family · donor + batch','Coding · same count filter','All coding · donor + batch','Coding · donor only','Coding · donor 52 removed'];pointpanel(ax[0],study,'ENSG00000110090',models,labels);ax[0].set_title('CPT1A · EPA / ethanol')
pub={r['feature_id']:r for r in rows(ROOT/f'data/manuscript_reanalysis/{study}/published_selected.tsv')};errors=[];covers=[]
for m in models:
    f=table(study,m);ids=sorted(set(f)&set(pub));errors.append(np.median([abs(f[g]['log2_fold_change']-pub[g]['log2_fold_change']) for g in ids]));covers.append(len(ids))
ax[1].barh(np.arange(5),errors,color=[ORANGE,BLUE,BLUE,GRAY,GRAY]);ax[1].set_xscale('log');ax[1].set_yticks(np.arange(5),['Frozen family','Coding / same filter','All coding','Donor only','Remove donor 52']);ax[1].invert_yaxis();ax[1].set_xlabel('Median |Δ log2FC| vs published selected DEGs');ax[1].set_title('Published effects rounded to three decimals');save(fig,study,'The paper reports 1,170 selected DEGs; 1,045 have |log2FC|<1. These rows assess published-list recovery, not genome-wide specificity. Exact original filtering remains unresolved.')
if (ROOT/'results/manuscript_reanalysis/GSE96566/table_s2/comparison_summary.json').exists():
    import runpy
    runpy.run_path(str(ROOT/'analysis/reanalysis/GSE96566/plot_table_s2.py'),run_name='__main__')
else:
    study='GSE96566';r=rows(ROOT/f'results/manuscript_reanalysis/{study}/chromosome_coverage.tsv');d=json.loads((ROOT/f'results/manuscript_reanalysis/{study}/coverage_summary.json').read_text());fig,ax=plt.subplots(1,2,figsize=(12,5));fig.suptitle(study+' · The source count matrix has nonzero values only on chromosome 8',fontsize=14,y=.96)
    ax[0].bar(np.arange(len(r)),[x['n_nonzero'] for x in r],color=[ORANGE if x['chromosome']=='chr8' else GRAY for x in r]);ax[0].set_xticks(np.arange(len(r)),[x['chromosome'] for x in r],rotation=75,fontsize=8);ax[0].set_ylabel('Features with any count across 15 source samples');ax[0].set_title('All 22 deposited chromosome labels checked')
    v=[d['n_raw_features'],d['n_nonzero_any_of15'],d['n_reference_features']];ax[1].barh([0,1,2],v,color=[GRAY,ORANGE,BLUE]);ax[1].set_yticks([0,1,2],['Deposited rows','Any nonzero count','Frozen fitted family']);ax[1].invert_yaxis();ax[1].set_xscale('log');ax[1].set_xlabel('Number of loci (log scale)');ax[1].set_title('No Nppb or Ctgf expression is assessable')
    for i,value in enumerate(v):ax[1].text(value*1.05,i,f'{value:,}',va='center',fontsize=9)
    ax[1].set_xlim(100,100000);save(fig,study,'Fresh and archived bytes match; all selected counts match. The same six raw-read runs are public (27.6 GB compressed); no other-animal count substitution was made.')
print('Wrote six diagnostic_summary.png figures')
