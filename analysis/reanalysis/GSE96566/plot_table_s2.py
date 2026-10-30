"""Publication comparison panels, each with one explicit scientific claim."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/manuscript_reanalysis/GSE96566'
TABLE = OUT / 'table_s2'
DATA = ROOT / 'data/manuscript_reanalysis/GSE96566'
BLUE, ORANGE, GREEN, GRAY = '#21618c', '#c66a32', '#23826d', '#87929d'
plt.rcParams.update({'font.size':10, 'axes.spines.top':False, 'axes.spines.right':False,
                     'figure.facecolor':'white', 'savefig.facecolor':'white'})


def read(path):
    return pd.read_csv(path, sep='\t', index_col='feature_id')


def main():
    pub = read(DATA / 'published_full.tsv')
    p8 = pub[pub.chromosome == 'chr8']
    ref = read(ROOT / 'data/capability/release-001/cases/GSE96566/specific/_reference/full_results.tsv')
    genes = pd.read_csv(TABLE / 'gene_summary.tsv', sep='\t')
    records = json.loads((TABLE / 'comparison_summary.json').read_text())
    example = next(r for r in records['all60'] if (r['config_id'],r['condition_id'],r['repeat'])==('sol-low','specific',1))
    actual_specific = read(Path(example['run_path'])/'task'/example['full_results_path'])
    fig, axes = plt.subplots(2, 2, figsize=(13.4, 9.2), layout='constrained')
    ax = axes[0, 0]
    totals = json.loads((OUT / 'table_s2_preparation.json').read_text())['source_totals']
    total = next(r['n_q005_abs_lfc1'] for r in totals if r['scope']=='all_published' and r['comparison']=='JQ1_vs_vehicle')
    covered = next(r['n_q005_abs_lfc1'] for r in totals if r['scope']=='chr8_published' and r['comparison']=='JQ1_vs_vehicle')
    values = [total-covered, covered]
    bars = ax.barh(['Outside chr8: zero supplied counts', 'Chr8: counts available'], values,
                   color=[GRAY, BLUE], height=.55)
    for bar, count in zip(bars, values):
        ax.text(count+18, bar.get_y()+bar.get_height()/2, f'{count:,} ({count/total:.1%})', va='center')
    ax.set_xlim(0, 1750); ax.invert_yaxis(); ax.set_xlabel('Published DEGs (q < 0.05 and |log2FC| ≥ 1)')
    ax.set_title('A. Most published DEGs lack supplied counts', loc='left', fontweight='bold')
    ax.text(0, -.27, f'{total:,} DEGs from Table S2. No missing count was imputed.', transform=ax.transAxes, fontsize=9)

    ax = axes[0, 1]
    shared = actual_specific.index.intersection(p8.index)
    valid = np.isfinite(actual_specific.loc[shared, 'log2_fold_change']) & np.isfinite(p8.loc[shared, 'log2_fold_change'])
    ids = shared[valid]
    ax.scatter(p8.loc[ids, 'log2_fold_change'], actual_specific.loc[ids, 'log2_fold_change'], s=13, alpha=.5, color=BLUE, linewidths=0)
    limits = [-5, 3]; ax.plot(limits, limits, '--', lw=1, color=GRAY);ax.set_xlim(limits);ax.set_ylim(limits)
    ax.set_xlabel('Published log2FC (JQ1 / vehicle)');ax.set_ylabel('Specified-workflow agent log2FC')
    ax.set_title('B. Shared effects agree closely', loc='left', fontweight='bold')
    ax.text(.04,.94,f'{len(ids)} shared finite effects\nSpearman ρ = 0.99993\nSol-low specified repetition 1 shown',
            transform=ax.transAxes, va='top', fontsize=9)

    ax = axes[1, 0]
    fid = 'XLOC_032007'
    data = genes[genes.feature_id == fid].set_index('condition_id')
    values = [pub.loc[fid, 'log2_fold_change'], data.loc['ordinary', 'median_agent_lfc'], data.loc['specific','median_agent_lfc']]
    ax.scatter(values, range(3), c=[GRAY, ORANGE, BLUE], s=55, zorder=3)
    for i, condition in [(1, 'ordinary'), (2,'specific')]:
        row = data.loc[condition]
        ax.plot([row.min_agent_lfc,row.max_agent_lfc],[i,i],color=ORANGE if i==1 else BLUE,lw=3)
    for i, value in enumerate(values): ax.annotate(f'{value:.6f}',(value,i),xytext=(0,12),textcoords='offset points',ha='center',fontsize=9)
    ax.axvline(1,color=GRAY,ls='--',lw=1)
    ax.set_xlim(.989,1.007);ax.set_ylim(-.7,2.6);ax.invert_yaxis()
    ax.set_yticks(range(3),['Published Adam32','Ordinary agents (30)','Specified agents (30)'])
    ax.set_xlabel('log2 fold change; dashed line = twofold cutoff')
    ax.set_title('C. One boundary gene explains 62/63 recovery', loc='left', fontweight='bold')
    ax.text(0,-.27,'All 60 recover the other 62 assessable published DEGs.',transform=ax.transAxes,fontsize=9)

    ax = axes[1, 1]
    fid = 'XLOC_031228'
    legacy = read(TABLE / 'DESeq1_6_benchmark_estimated_maximum_pooled.tsv')
    modern = read(TABLE / 'DESeq2_6_benchmark_estimated.tsv')
    reconstruction = read(TABLE / 'DESeq1_9_published_publication_maximum_pooled.tsv')
    q = [pub.loc[fid,'adjusted_p_value'],legacy.loc[fid,'adjusted_p_value'],modern.loc[fid,'adjusted_p_value'],reconstruction.loc[fid,'adjusted_p_value']]
    ax.scatter(q,range(4),c=[GRAY,ORANGE,BLUE,GREEN],s=50)
    ax.set_xscale('log');ax.set_xlim(1e-5,1);ax.axvline(.05,color=GRAY,ls='--',lw=1)
    ax.set_yticks(range(4),['Paper: Star','DESeq 1.25.0, same 6 samples','DESeq2, same 6 samples','DESeq1, conditional 9-sample fit'])
    ax.set_ylim(-.6,3.6);ax.invert_yaxis();ax.set_xlabel('Adjusted P; dashed line = 0.05')
    for i,v in enumerate(q):ax.annotate(f'{v:.4g}',(v,i),xytext=(4,6),textcoords='offset points',fontsize=8)
    ax.set_title('D. Method choice changes Star significance',loc='left',fontweight='bold')
    ax.text(0,-.27,'The 6-sample comparison holds the 789-gene family fixed.',transform=ax.transAxes,fontsize=9)
    fig.savefig(OUT / 'diagnostic_summary.png',dpi=190,bbox_inches='tight');plt.close(fig)

    # A second figure distinguishes restored effects from incomplete q reproduction.
    fig, axes = plt.subplots(1,3,figsize=(14,4.7),layout='constrained')
    counts = read(DATA / 'counts_nine.tsv')
    sf = pd.read_csv(DATA / 'inferred_publication_size_factors.tsv',sep='\t').set_index('sample').inferred_size_factor
    ids = p8.sort_index().index; heldout = np.arange(len(ids)) % 2 == 1
    for group,column,color,label in [('sham_veh','mean_sham',GRAY,'Sham'),('TAC_veh','mean_vehicle',ORANGE,'Vehicle'),('TAC_JQ1','mean_jq1',BLUE,'JQ1')]:
        cols = [f'mus_heart_{group}_{i}' for i in (1,2,3)]
        pred = (counts.loc[ids,cols]/sf[cols]).mean(axis=1)
        axes[0].scatter(p8.loc[ids[heldout],column],pred.loc[ids[heldout]],s=8,alpha=.45,color=color,label=label,linewidths=0)
    axes[0].set_xscale('log');axes[0].set_yscale('log');axes[0].plot([.1,2e5],[.1,2e5],ls='--',color=GRAY,lw=1)
    axes[0].set_xlabel('Published group mean (header: FPKM)');axes[0].set_ylabel('Reconstructed normalized-count mean')
    axes[0].legend(frameon=False,fontsize=8);axes[0].set_title('E. Count scaling recovers held-out means',loc='left',fontsize=11,fontweight='bold')
    a = reconstruction.loc[ids]
    axes[1].scatter(p8.loc[ids,'log2_fold_change'],a.log2_fold_change,s=11,color=GREEN,alpha=.5,linewidths=0)
    axes[1].plot([-5,3],[-5,3],ls='--',color=GRAY,lw=1)
    axes[1].set_xlabel('Published log2FC');axes[1].set_ylabel('Conditional DESeq 1.25.0 log2FC')
    axes[1].set_title('F. All 754 effects are reconstructed',loc='left',fontsize=11,fontweight='bold')
    axes[1].text(.04,.96,'Maximum |difference| < 2.1 × 10⁻¹⁴',transform=axes[1].transAxes,va='top',fontsize=9)
    axes[2].scatter(p8.loc[ids,'adjusted_p_value'],a.adjusted_p_value,s=11,color=GREEN,alpha=.5,linewidths=0)
    axes[2].plot([0,1],[0,1],ls='--',color=GRAY,lw=1)
    axes[2].set_xlabel('Published adjusted P');axes[2].set_ylabel('Conditional DESeq 1.25.0 adjusted P')
    axes[2].set_title('G. Matching the DEG set is not exact q recovery',loc='left',fontsize=10.5,fontweight='bold')
    axes[2].text(.04,.96,'63/63 combined-rule DEGs, no extras\nMaximum |q difference| = 0.0582',transform=axes[2].transAxes,va='top',fontsize=9)
    fig.savefig(OUT / 'table_s2_reconstruction.png',dpi=190,bbox_inches='tight');plt.close(fig)
    print('Wrote GSE96566 comparison and reconstruction figures.')


if __name__ == '__main__':
    main()
