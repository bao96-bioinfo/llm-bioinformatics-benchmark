"""Create compact plot data, figures and notebook-facing narratives from verified summaries."""
from pathlib import Path
import json,sys,platform,re,hashlib,argparse
import numpy as np
import pandas as pd
import scipy,openpyxl
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[3]
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':140})
BLUE='#0072B2';ORANGE='#D55E00';GREY='#777777';GREEN='#009E73'
def read(p):return pd.read_csv(p,sep='\t',index_col=0)
def savefig(fig,g):
 fig.savefig(ROOT/f'results/manuscript_reanalysis/{g}/diagnostic_summary.png',bbox_inches='tight')
 fig.savefig(ROOT/f'results/manuscript_reanalysis/{g}/diagnostic_summary.pdf',bbox_inches='tight')
 plt.close(fig)
def line(ax,x,y):
 low=min(x.min(),y.min());high=max(x.max(),y.max());ax.plot([low,high],[low,high],c=GREY,lw=.8,ls='--')
def write(g,d,nb,body):
 def spacing(s):
  s=re.sub(r'\b(all|All|in|In|of|Of|with|from|the|The|exact|source|Source|original|current|historical|limma|R|figure|Figure|case|patient|paired|df|across|per|only|Only|every|at|vs|versus|median|error|maximum|minimum|family|libraries|hypotheses|samples|genes|gives|requires|uses|equals|recovers|recover|between|contains|has|produces|versus|than|within|to)(?=\d)',r'\1 ',s)
  s=re.sub(r'(?<=\d)(nM|µM)\b',r' \1',s)
  return s
 body=spacing(body)
 for k in ['source_question','comparison_status','author_facing_takeaway']:nb[k]=spacing(nb[k])
 nb['responsibility_attribution']={k:spacing(v) for k,v in nb['responsibility_attribution'].items()}
 d['conclusions']=[spacing(x) for x in d['conclusions']]
 nb.update(figure=f'results/manuscript_reanalysis/{g}/diagnostic_summary.png',
           plot_data=f'results/manuscript_reanalysis/{g}/plot_data.tsv',
           full_dossier=f'registry/manuscript_reanalysis/{g}.json')
 d['notebook_summary']=nb
 pycmd='uv run --no-project '+' '.join('--with '+name+'=='+mod.__version__ for name,mod in [('numpy',np),('pandas',pd),('scipy',scipy),('openpyxl',openpyxl),('matplotlib',matplotlib)])+' python'
 baseimage='sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc'
 image='sha256:f70202dc51fa515ef0576e0e5fb3bc073c3ac663cb57f4f78ccd73e5f52b5806' if g=='GSE239853' else baseimage
 commands=[pycmd+' analysis/reanalysis/GSE103001/prepare_sources.py']
 if g=='GSE239853':commands.append(pycmd+' analysis/reanalysis/GSE239853/reconstruct_expression.py')
 commands.append(f'python analysis/reanalysis/GSE103001/run_fits.py {g} --image {image}')
 if g=='GSE200616':commands.append(f'python analysis/reanalysis/GSE103001/run_fits.py {g} --image {image} --script reconstruct_multicontrast.R --output-name multicontrast')
 if g=='GSE239853':
  commands.append(f'python analysis/reanalysis/GSE103001/run_fits.py {g} --image {image} --script fit_historical_limma.R --output-name historical_limma')
  commands.append(pycmd+' analysis/reanalysis/GSE239853/variance_diagnostic.py')
 commands.extend([pycmd+f' analysis/reanalysis/GSE103001/summarize.py {g}',pycmd+f' analysis/reanalysis/GSE103001/package_notebook.py {g}'])
 nb['reproduction_commands']=commands
 nb['reproduction_scope']='Run from ai4de with existing original downloads, frozen cases, saved final agent runs and locally available pinned Docker images. Preparation checks all four owned study inputs; no model calls or frozen-output mutations.'
 guides={
  'GSE103001':['Left: arithmetic mean patient-ratio effect on x versus fitted paired effect on y; orange points disagree in sign. All6,576 shared genes are retained.',
    'Middle: same genes/counts, replacing arithmetic ratio with mean log ratio. Reduction from804 to93 sign mismatches isolates the effect-definition difference.',
    'Right: source-positive labels and recovered positives under q-only or q-plus-magnitude reporting. These bars use the same6,576-gene intersection.'],
  'GSE200616':['Left: source oriented target effects versus independently reconstructed pairwise Wald effects; diagonal denotes equality over1,317 finite rows.',
    'Middle: source−log10(q) versus reconstructed−log10(q); blue uses all36,381 finite tests pooled across three contrasts, orange adjusts the target contrast separately.',
    'Right: full-input selected-gene counts under written versus numerically verified thresholds; the last set matches all1,320 source identifiers with no extras. Threshold discovery is posthoc.'],
  'GSE190384':['Left: reconstructed elacestrant/fulvestrant effects in10-,15-,45-library fits. Negative means lower with elacestrant. TFF1 is prespecified; other genes are posthoc/contextual.',
    'Right: corresponding reconstructed−log10(q), with dashed q=.05 boundary. These are deposited-RNA reconstructions, not extracted published p/q values.'],
  'GSE239853':['Left: source effects versus independent log2(RPKM+1) reconstruction for466 matchable rows; two symbol/copy outliers are retained and labelled.',
    'Middle: source−log10(p) versus paired or patient-removed/unpaired reconstruction. The latter matches source closely; the comparison holds expression and testing family fixed.',
    'Right: TRIM9 q across source, two-step reconstruction and paired reconstruction. The source30-profile formula diagnostic identifies total df only; source-code attribution remains an inference.']}
 nb['figure_reading_guide']=[spacing(x) for x in guides[g]]
 claim_gene={'GSE200616':'Clu','GSE190384':'TFF1','GSE239853':'TRIM9'}.get(g)
 if claim_gene:
  values=[]
  for ap in (ROOT/'results/capability/audit-003/runs').glob('*.json'):
   au=json.loads(ap.read_text())
   if au['study_id']==g:
    pc=au.get('paper_claim_comparison') or {};r=pc.get('table_row') or {}
    if r:values.append(r)
  v=pd.DataFrame(values);direction=-1 if g=='GSE190384' else 1
  metrics={'feature_id':claim_gene,'n_available':len(v),'direction_agrees':int((v.log2_fold_change*direction>0).sum()),
   'q05_and_source_direction':int(((v.adjusted_p_value<.05)&(v.log2_fold_change*direction>0)).sum()),
   'task_rule_and_source_direction':int(((v.adjusted_p_value<.05)&(v.log2_fold_change*direction>=1)).sum()),
   'effect_min':float(v.log2_fold_change.min()),'effect_max':float(v.log2_fold_change.max()),
   'q_min':float(v.adjusted_p_value.min()),'q_max':float(v.adjusted_p_value.max())}
  assert metrics['n_available']==60
  nb['claim_level_metrics']=metrics
  nb['claim_level_conclusion']=f"{claim_gene}: {metrics['direction_agrees']}/60 saved agents agree with the source direction; {metrics['task_rule_and_source_direction']}/60 satisfy q<.05 and |LFC|≥1 in that direction. Direction, significance and magnitude are separate claims."
 else:
  nb['claim_level_conclusion']='No individual paper-gene claim was frozen for this study. The PC/NAT source table is assessed through its actual ratio estimand and DE-status labels; no posthoc gene is presented as prespecified.'
 script_files=set((ROOT/f'analysis/reanalysis/{g}').glob('*.py'))|set((ROOT/f'analysis/reanalysis/{g}').glob('*.R'))
 script_files|={ROOT/'analysis/reanalysis/GSE103001'/x for x in ['prepare_sources.py','run_fits.py','summarize.py','package_notebook.py']}
 d['provenance']['scripts']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(script_files)}
 d['provenance']['python_environment']=f'results/manuscript_reanalysis/{g}/python_environment.json'
 for p in [ROOT/f'registry/manuscript_reanalysis/{g}.json',ROOT/f'results/manuscript_reanalysis/{g}/summary.json']:
  p.write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
 (ROOT/f'docs/research/manuscript-reanalysis/{g}.md').write_text(body)

def wenric():
 g='GSE103001';out=ROOT/f'results/manuscript_reanalysis/{g}';d=json.loads((out/'summary.json').read_text())
 ratios=read(out/'ratio_estimands.tsv');ref=read(ROOT/f'data/capability/release-001/cases/{g}/specific/_reference/full_results.tsv')
 z=ratios.join(ref[['log2_fold_change']],how='inner')
 z[['log2_mean_ratio','mean_log2_ratio_positive_pairs','log2_fold_change','n_positive_pairs','published_de_status']].to_csv(out/'plot_data.tsv',sep='\t',index_label='feature_id')
 fig,ax=plt.subplots(1,3,figsize=(13,3.7),layout='constrained')
 for a,col,title in [(ax[0],'log2_mean_ratio','Arithmetic mean of patient ratios'),(ax[1],'mean_log2_ratio_positive_pairs','Mean of patient log ratios')]:
  mismatch=np.sign(z[col])!=np.sign(z.log2_fold_change)
  a.scatter(z[col],z.log2_fold_change,c=np.where(mismatch,ORANGE,BLUE),s=4,alpha=.3,rasterized=True)
  line(a,z[col],z.log2_fold_change);a.set(xlabel='Published-count descriptive effect (log2)',ylabel='Paired DESeq2 coefficient',title=title)
  a.text(.03,.97,f'{int(mismatch.sum())}/{len(z)} directions differ',transform=a.transAxes,va='top',fontsize=9)
 vals=[2950,2908,1114];ax[2].bar(['Source DE\nlabel','q < .05','q < .05\n& |LFC| ≥ 1'],vals,color=[GREY,BLUE,GREEN])
 ax[2].set(ylabel='Genes within fixed 6,576-gene intersection',title='Status recovery depends on reporting rule')
 for i,v in enumerate(vals):ax[2].text(i,v+35,str(v),ha='center')
 fig.suptitle('GSE103001: the same data, different effect definitions',fontsize=13)
 savefig(fig,g)
 nb={'title':'Natural antisense transcription in breast cancer','source_question':'Tumor versus matched normal breast tissue in22 patients; source emphasizes PC/NAT pairs.',
  'comparison_status':'Source normalization and ratio estimand reconstructed exactly; original DESeq2 status only partially reconstructed.',
  'key_numbers':{'source_pair_gene_family':15373,'finite_source_ratios':13619,'fixed_reference_shared_genes':6576,
      'nonzero_normalized_cells_reproduced':452112,'mean_ratio_sign_disagreements_fixed_family':804,'mean_log_ratio_sign_disagreements_fixed_family':93,
      'source_positive_labels_fixed_family':2950,'recovered_q05':2908,'recovered_q05_lfc1':1114,'saved_agents':60},
  'responsibility_attribution':{'input':'Raw counts/cohort/normalization match.','method':'Arithmetic mean ratios versus paired coefficients; sparse positive-pair conditioning; feature filtering.',
    'reporting':'Source status has no full p/q values; source noDiffExp is not always confirmed nonsignificance.','version':'Original1.10.1 environment unavailable; current beta-prior sensitivity reduces but does not eliminate status differences.'},
  'author_facing_takeaway':'Agents preserve paired analysis and recover source DE labels broadly. A lower raw direction score against MeanFC would conflate a descriptive ratio with a fitted effect, especially for sparse genes.'}
 body=f'''# {g}: same counts, different effect definitions

The [Wenric paper](https://doi.org/10.1038/s41598-017-17811-2) studies tumor versus normal tissue in22 paired patients. The original 9,632-pair supplement represents15,373 unique genes;13,619 have finite MeanFC. It is not a transcriptome-wide fitted-coefficient table. Original DEG code was not located in the documented search. All60 saved final agent tables were inspected.

The new reconstruction checks the actual data, not just the column labels. Each of452,112 nonzero published normalized counts equals its deposited raw count divided by a sample-specific factor, with maximum relative residual5.56×10⁻¹⁵. The source factors equal current DESeq2 full-family factors within3.78×10⁻¹⁵. The arithmetic mean of positive tumor/normal patient ratios reproduces every finite MeanFC within5×10⁻¹¹. The cohort and normalization therefore do not explain the apparent effect disagreement.

On the fixed6,576-gene source/reference intersection,804 arithmetic-ratio directions disagree with fitted DESeq2 effects, all arithmetic-up/model-down. Holding the counts, patients, normalization and gene set fixed but averaging patient **log ratios** reduces this to93. Spearman correlation rises from.9151 to.99685. These are distinct estimands, not804 fitting errors. The median Jensen gap across finite source genes is.3238 log2 units.

Sparse genes require a separate explanation. Among5,833 genes positive in all22 pairs, arithmetic versus full-family fitted effects disagree638 times, versus75 for mean log ratios. Among3,790 genes with only1–6 positive pairs, the corresponding counts are1,725 and1,755. Positive-pair summaries omit zero-containing pairs, whereas the count model uses all44 libraries. Extending the comparison to these sparse genes changes the estimand and information content; the6576-gene result must not be generalized by hiding these additional genes.

Within the fixed intersection,2,950 genes carry a source `diffExp` label. All30 specific-request agents recover2,908 at q<.05; adding their requested |LFC|≥1 rule leaves1,114. Ordinary agents cover6,576–15,373 source genes and recover2,908–3,252 source-positive labels at q<.05. A table-wide nonsignificance/specificity estimate is unavailable because `noDiffExp` can also reflect unassessed q-values. Full-family source-normalizer fits, beta-prior sensitivity, and a fixed33% expression-filter calculation are retained; none is mislabelled as original DESeq2 1.10.1 execution.

**Attribution:** the main direction discrepancy is a mathematical estimand difference; sparse-gene coverage and reporting thresholds explain additional apparent disagreement. The unresolved item is the original fit/script/full p-q output needed to identify residual source-status differences. The reanalysis supports agent capability in paired analysis and faithful reporting without treating one descriptive source column as universal ground truth.

Reproduction: run `prepare_sources.py`, the isolated `fit.R` via `run_fits.py GSE103001`, then `summarize.py` and `package_notebook.py`. [Dossier](../../../registry/manuscript_reanalysis/GSE103001.json); local outputs are under `results/manuscript_reanalysis/GSE103001/`. The compact `plot_data.tsv` uses a fixed gene family, and `positive_pair_strata.tsv` preserves sparse-gene denominators.
'''
 write(g,d,nb,body)

def psc():
 g='GSE200616';out=ROOT/f'results/manuscript_reanalysis/{g}';d=json.loads((out/'summary.json').read_text())
 src=read(ROOT/f'data/manuscript_audit/{g}/published_deg_analysis_ready.tsv');pair=read(out/'fits/pair6_wald.tsv');glob=read(out/'pooled_BH_reconstruction.tsv')
 z=src[['log2_fold_change','adjusted_p_value']].rename(columns={'log2_fold_change':'published_effect','adjusted_p_value':'published_q'})
 z=z.join(pair[['log2_fold_change','adjusted_p_value']].rename(columns={'log2_fold_change':'wald_effect','adjusted_p_value':'per_comparison_q'}))
 z['pooled_q']=glob.adjusted_p_value;z.to_csv(out/'plot_data.tsv',sep='\t',index_label='feature_id')
 fig,ax=plt.subplots(1,3,figsize=(13,3.7),layout='constrained');zz=z.dropna(subset=['published_effect','wald_effect'])
 ax[0].scatter(zz.published_effect,zz.wald_effect,s=6,color=BLUE,alpha=.45);line(ax[0],zz.published_effect,zz.wald_effect)
 ax[0].set(xlabel='Published oriented log2FC',ylabel='Reconstructed Wald log2FC',title='1,317 finite target effects')
 for col,label,c in [('per_comparison_q','Per-comparison BH',ORANGE),('pooled_q','Pooled three-contrast BH',BLUE)]:
  zz=z[(z.published_q>0)&(z[col]>0)].copy();ax[1].scatter(-np.log10(zz.published_q),-np.log10(zz[col]),s=5,alpha=.4,c=c,label=label)
 ax[1].plot([0,40],[0,40],c=GREY,ls='--',lw=.8);ax[1].set(xlabel='Published −log10 q',ylabel='Reconstructed −log10 q',title='Adjustment family explains q');ax[1].legend(fontsize=8)
 vals=[1320,4171,1320];ax[2].bar(['Published\nselected set','Written rule\n.1 / .5','Verified rule\n.05 / 1.5'],vals,color=[GREY,ORANGE,BLUE]);ax[2].set(ylabel='Genes in three-comparison union',title='Exact list recovered without using its IDs')
 for i,v in enumerate(vals):ax[2].text(i,v+40,str(v),ha='center')
 fig.suptitle('GSE200616: reconstructing test, multiple-testing family and actual selection',fontsize=13);savefig(fig,g)
 nb={'title':'BRCA-deficient cancer conditioned medium and pancreatic stellate cells',
  'source_question':'KPC-shBrca2 conditioned medium versus shControl in three independent PSC domes per group, with two growth-medium controls in source analyses.',
  'comparison_status':'Exact selected1320-gene family independently recovered; Wald/pooling/threshold recipe identified numerically, not retrieved author code.',
  'key_numbers':{'source_selected_genes':1320,'finite_source_target_results':1317,'pooled_finite_hypotheses':36381,
   'source_list_recovered':1320,'reconstruction_extra_genes':0,'written_rule_union_genes':4171,'source_Postn_q':.0366087575678752,
   'reconstructed_pooled_Postn_q':.03660188059655774,'per_comparison_Postn_q':.140889985941069,'saved_agents':60,
   'specific_agent_shared_genes':924,'specific_agent_source_q05_overlap':135,'source_target_q05_in_selected_table':191},
  'responsibility_attribution':{'input':'Frozen six target columns equal deposited counts; source uses two of three raw DMEM columns.',
   'method':'Source statistics identify pairwise Wald and pooled three-contrast BH; agent task uses per-contrast adjustment and often stronger count filtering.',
   'reporting':'Exact source list requiresq<.05, |LFC|>1.5, baseMean>5; prose says.1/.5. Source effect labels require explicit sign handling.',
   'version':'Small residual numerical differences remain; exact original package release unavailable.'},
  'author_facing_takeaway':'All-source reconstruction explains very close agent effects but different q/DEG calls and identifies two publication-method descriptions that do not match supplied numerical results.'}
 body='''# GSE200616: the source recipe is numerically identifiable

The [paper](https://doi.org/10.1038/s41467-022-34081-3) compares pancreatic stellate cells exposed to KPC-shBrca2 or shControl conditioned medium, with three independent domes per target condition and two published growth-medium controls. The deposited nine-column matrix contains an extra DMEM3 with no published/GEO sample counterpart; all source reconstructions here use DMEM1–2. Every frozen target count equals the deposited value. No original study-specific DEG script was located; the following is an independently implemented reconstruction, not execution of author code.

Pairwise DESeq2 Wald fits without another prefilter reconstruct the target1,317 finite source effects with median absolute error1.136×10⁻⁶ (maximum3.301×10⁻⁵), and raw p-values with median absolute log10 error1.400×10⁻⁶. The same-count LRT changes that median log-p error to.001896; for Clu, source p≈2.71054×10⁻⁴² matches Wald≈2.71048×10⁻⁴², versus LRT≈1.94172×10⁻³⁹. NT/DMEM effects independently match to about10⁻¹¹. The source numbers support pairwise Wald fitting despite methods naming LRT. Pairwise basemeans match directly; fitting all eight libraries jointly is a tested alternative, not the observed source recipe.

The q discrepancy is also resolved. Reconstructing the two growth-medium comparisons produces exactly36,381 finite p-values across all three contrasts. One global BH correction reproduces target source q-values with median absolute log10 error1.693×10⁻⁶. Postn keeps essentially the same effect, +1.36325, but q changes from.14089 under per-comparison BH to.0366019 under pooled BH, matching source.0366088. Pooling does not always increase q: many strongly affected growth-medium comparisons change the global p-value rank distribution. The implementation does not use source-selected IDs to construct this testing family.

| Selection rule applied to full reconstructed results | Genes | Shared with source | Extra | Missing source |
|---|---:|---:|---:|---:|
| Written q<.1, |LFC|>.5, baseMean>5, any same contrast |4,171|1,320|2,851|0|
| Numerically verified q<.05, |LFC|>1.5, baseMean>5, any same contrast |1,320|1,320|0|0|

The stricter rule was inferred from source boundaries and then confirmed against the entire independently reconstructed gene family. It is not an independently prespecified hypothesis and is not claimed to be recovered author code. It does, however, identify the exact published list and a concrete mismatch between prose and supplied list scope.

All60 saved final agent tables were compared. All30 specific-request agents overlap924 source rows, have effect Spearman.999978 and median effect difference.02616, and recover135 of191 source q<.05 positives from the selected table. Ordinary agents overlap924–1,320 rows, typically recover the1,317 finite effects almost exactly, and recover132–137 source q<.05 positives. Under the common task rule q<.05 and |LFC|≥1, specific agents share110 positive calls and have shared-family Jaccard.7971; observed-union Jaccard is.6548. Neither number estimates transcriptome-wide specificity against a selected source table. Clu remains up throughout. Exact sign handling is retained: BRCA_NT and BRCA_DMEM are reversed to BRCA numerator, while NT_DMEM is direct.

**Attribution:** effect shifts are largely count-family/normalization choices; q shifts are largely the identified multi-comparison adjustment family; source-list mismatch is a reporting-threshold difference; the test description disagrees with source numerical p-values. The exact software release and small residual numerical differences, especially in extreme BRCA/DMEM p-values, remain unresolved. These differences should not turn valid standardized agent analyses into errors merely because they differ from the source recipe.

Reproduction scripts are `fit.R`, `reconstruct_multicontrast.R`, and the shared oncology `summarize.py`; commands and hashes are recorded under `results/manuscript_reanalysis/GSE200616/`. [Dossier](../../../registry/manuscript_reanalysis/GSE200616.json). `reconstructed_selected_1320.tsv` and all three `reconstructed_*_pooledBH.tsv` tables preserve the full reconstruction.
'''
 # Escape literal vertical bars in table cells.
 body=body.replace('| Written q<.1, |LFC|>.5,','| Written q<.1, abs(LFC)>.5,').replace('| Numerically verified q<.05, |LFC|>1.5,','| Numerically verified q<.05, abs(LFC)>1.5,')
 write(g,d,nb,body)

def elacestrant():
 g='GSE190384';out=ROOT/f'results/manuscript_reanalysis/{g}';d=json.loads((out/'summary.json').read_text())
 panel=pd.read_csv(out/'rna_panel_reconstruction.tsv',sep='\t');panel.to_csv(out/'plot_data.tsv',sep='\t',index=False)
 genes=['TFF1','TFF3','PGR','PDZK1','GREB1','ESR1'];fig,ax=plt.subplots(1,2,figsize=(11,4),layout='constrained')
 for i,(fit,label,c) in enumerate([('pair10_allgenes','10 target libraries',BLUE),('parental15_allgenes','15 parental libraries',GREEN),('all45_ninegroups','45 libraries /9 groups',ORANGE)]):
  z=panel[panel.fit==fit].set_index('feature_id').loc[genes];x=np.arange(6)+(i-1)*.23
  ax[0].bar(x,z.log2_fold_change,.22,color=c,label=label);ax[1].plot(genes,-np.log10(z.adjusted_p_value),marker='o',c=c,label=label)
 ax[0].axhline(0,c=GREY,lw=.7);ax[0].set(xticks=np.arange(6),xticklabels=genes,ylabel='Elacestrant / fulvestrant log2FC',title='Source-named directions persist across fits')
 ax[1].axhline(-np.log10(.05),c=GREY,ls='--',lw=.8);ax[1].set(ylabel='Reconstructed −log10 q',title='Cohort changes uncertainty');ax[1].legend(fontsize=8)
 fig.suptitle('GSE190384: deposited RNA supports named directions; full published RNA table unavailable',fontsize=12);savefig(fig,g)
 nb={'title':'Elacestrant versus fulvestrant in parental MCF7',
  'source_question':'Elacestrant+E2 versus fulvestrant+E2, five independent parental MCF7 cultures per group.',
  'comparison_status':'All deposited RNA reconstructed; five named directions confirmed. No published full RNA DEG table located; protein supplements excluded.',
  'key_numbers':{'deposited_RNA_samples':45,'parental_RNA_samples':15,'target_RNA_samples':10,'saved_agents':60,
     'agents_TFF1_down_task_rule':60,'five_gene_direction_checks_passed':300,'TFF3_agent_q05_support':0,'full_published_RNA_DEG_coverage':None},
  'responsibility_attribution':{'input':'Target counts and treatment identities verified; source dose metadata conflict remains.',
    'method':'Cohort inclusion and feature-family choices alter q, not the five named effect directions.',
    'reporting':'Source named directional claims are narrower than full significant-DEG claims; retrieved supplementary tables are proteomics/RIME.',
    'version':'Printed DESeq2 V2.2 does not identify an executable original environment.'},
  'author_facing_takeaway':'All60 agents recover the prespecified TFF1 direction and task call; an RNA reconstruction also validates the broader named-gene directions while showing why TFF3 should not be reported as significant.'}
 rows=[]
 for fit in ['pair10_allgenes','parental15_allgenes','all45_ninegroups']:
  z=panel[panel.fit==fit].set_index('feature_id')
  rows.append(f"|{fit}|{z.loc['TFF1','log2_fold_change']:.4f}|{z.loc['TFF1','adjusted_p_value']:.3g}|{z.loc['TFF3','log2_fold_change']:.4f}|{z.loc['TFF3','adjusted_p_value']:.3g}|")
 body='''# GSE190384: a complete RNA reconstruction with limited published endpoints

The [paper](https://doi.org/10.1038/s41523-022-00483-1) compares elacestrant and fulvestrant across parental MCF7 and two LTED models. All45 deposited RNA libraries were inspected. The benchmark's ten parental treatment libraries match the corresponding original gene counts exactly. The new reanalysis fits the same target contrast with10 target samples,15 parental samples including E2-only, or45 samples in nine separate cell-line/treatment groups. The nine-group model is explicitly saturated for condition means; it does not assume a common drug effect across cell lines.

Figure3A and the main text name TFF1, TFF3, PGR, PDZK1 and GREB1 as lower with elacestrant. All five directions agree in all three reconstructions. TFF1 is the frozen prespecified claim; the other named genes are an explicitly posthoc expansion. ESR1 is a contextual check: the source's claim about either drug versus E2 is not identical to the benchmark's direct drug comparison.

| Fit |TFF1 log2FC|TFF1 q|TFF3 log2FC|TFF3 q|
|---|---:|---:|---:|---:|
'''+ '\n'.join(rows)+'''

All60 final agents also give negative effects for all five named estrogen targets (300/300 available direction checks); all60 call TFF1, PGR, PDZK1 and GREB1 down under the requested q<.05 plus |LFC|≥1 rule. TFF3 is lower but none of the60 agents call it significant at q<.05. A source directional statement should not be upgraded into a significance assertion. The reconstructions quantify how cohort normalization and dispersion estimation change uncertainty while preserving the direction conclusion.

The three retrieved XLSX files were inspected again in light of the RNA question: they are global proteomics/RIME/resistant-cell proteomics, not RNA DEG tables. Original article/GEO/source searches did not locate a full RNA DE table or original executable RNA analysis code. No protein-name match is counted as an RNA DEG match. Therefore complete transcriptome-wide *agent versus published RNA DEG* overlap is specifically unavailable, while the original deposited RNA data, computational method sensitivity, and named-gene claim agreement have been tested quantitatively.

Figure3A describes1nM E2,100nM elacestrant and10nM fulvestrant; GEO's treatment protocol gives0.1nM E2,1µM elacestrant and100nM fulvestrant. The conflict concerns source dosing metadata, not an agent-invented treatment. Exact figure reproduction requires the original RNA script/table/figure numeric source and a resolution of that dose conflict. The printed DESeq2 “V2.2” release is also unresolved. These concrete missing inputs do not prevent the completed deposited-RNA reconstruction.

**Attribution:** five-gene effect direction is stable and all60 agents recover the prespecified claim; q varies with cohort/family choices; figure/proteomic coverage and dose/version metadata limit exact publication-level numerical assessment. [Dossier](../../../registry/manuscript_reanalysis/GSE190384.json). `rna_panel_reconstruction.tsv`, `agent_rna_panel.tsv`, and full isolated fit outputs are under `results/manuscript_reanalysis/GSE190384/`.
'''
 write(g,d,nb,body)

def mben():
 g='GSE239853';out=ROOT/f'results/manuscript_reanalysis/{g}';d=json.loads((out/'summary.json').read_text())
 source=read(ROOT/f'data/manuscript_audit/{g}/published_deg_analysis_ready.tsv');paired=read(out/'fits/rpkm_paired_full.tsv');two=read(out/'fits/rpkm_patient_removed_then_unpaired.tsv')
 z=source[['log2_fold_change','p_value']].rename(columns={'log2_fold_change':'published_effect','p_value':'published_p'})
 z=z.join(paired[['log2_fold_change','p_value']].rename(columns={'log2_fold_change':'rpkm_effect','p_value':'paired_p'}));z['two_step_p']=two.p_value;z.to_csv(out/'plot_data.tsv',sep='\t',index_label='feature_id')
 fig,ax=plt.subplots(1,3,figsize=(13,3.8),layout='constrained');zz=z.dropna()
 ax[0].scatter(zz.published_effect,zz.rpkm_effect,s=8,c=BLUE,alpha=.5);line(ax[0],zz.published_effect,zz.rpkm_effect)
 for gene in ['SNORA70','SNORD41']:
  ax[0].annotate(gene,(zz.loc[gene,'published_effect'],zz.loc[gene,'rpkm_effect']),xytext=(5,7),textcoords='offset points',fontsize=8)
 ax[0].set(xlabel='Published logFC',ylabel='Reconstructed log2(RPKM+1) effect',title='Effects closely reproduced (466 genes)')
 for col,label,c in [('paired_p','Patient in design',BLUE),('two_step_p','Patient removal → unpaired',ORANGE)]:
  ax[1].scatter(-np.log10(zz.published_p),-np.log10(zz[col]),s=8,c=c,alpha=.45,label=label)
 ax[1].plot([0,10],[0,10],c=GREY,ls='--',lw=.7);ax[1].set(xlabel='Published −log10 p',ylabel='Reconstructed −log10 p',title='Variance model explains p discrepancy');ax[1].legend(fontsize=7.5)
 vals=[source.loc['TRIM9','adjusted_p_value'],two.loc['TRIM9','adjusted_p_value'],paired.loc['TRIM9','adjusted_p_value']]
 ax[2].bar(['Published','Remove patient\nthen unpaired','Paired\nfull family'],-np.log10(vals),color=[GREY,ORANGE,BLUE]);ax[2].axhline(-np.log10(.05),c=GREY,ls='--',lw=.7)
 ax[2].set(ylabel='TRIM9 −log10 q',title='Same biological direction, different evidence')
 for i,v in enumerate(vals):ax[2].text(i,-np.log10(v)+.035,f'q={v:.4f}',ha='center',fontsize=9)
 fig.suptitle('GSE239853: source variance estimates closely match a two-step model',fontsize=13);savefig(fig,g)
 nb={'title':'Microdissected nodular versus internodular medulloblastoma',
  'source_question':'Nodular versus internodular compartments from13 paired patients (26 libraries).',
  'comparison_status':'Effects and testing family reconstructed; source variance closely matches patient removal followed by unpaired testing. Strong inference, not author-code execution.',
  'key_numbers':{'patients':13,'libraries':26,'full_BH_family':55765,'source_selected_genes':467,'matchable_genes':466,
   'rpkm_effect_median_absolute_difference':.0003470707304379303,'paired_median_absolute_log10_p_error':1.7190557912247957,
   'two_step_median_absolute_log10_p_error':.005922455348245315,'source_TRIM9_q':.0302091,
   'two_step_TRIM9_q':float(two.loc['TRIM9','adjusted_p_value']),'paired_TRIM9_q':float(paired.loc['TRIM9','adjusted_p_value']),
   'source_formula_total_df':24.37307566583854,'limma_version_max_p_difference':5.1958437552457326e-14,'saved_agents':60,
   'specific_source_shared_genes':353,'specific_source_q05_overlap':4,'source_rows_below_stated_lfc05':399,'reconstructed_source_q05_overlap':460,'source_symbol_outliers':2},
  'responsibility_attribution':{'input':'Independent GENCODE19 RPKM scale matches closely; source sample-pair sums verify patient removal. One Excel-damaged identifier remains unmatched.',
   'method':'Strong evidence for source two-step patient removal/unpaired variance calculation; agent paired count models preserve patient independence.',
   'reporting':'467-row q-only list conflicts with stated LFC≥.5 rule;13-patient/26-library wording reconciled.',
   'version':'Historical limma3.50.3 versus3.66.0 does not explain the numerical difference; historical dependencies not fully recreated.'},
  'author_facing_takeaway':'All agents agree with the source effect directions on evaluable shared genes, yet very few source q calls persist. Controlled reconstruction locates the discrepancy in source variance modeling and testing-family effects rather than equating low DEG overlap with agent failure.'}
 body='''# GSE239853: effect agreement and a specific source-variance concern

The [paper](https://doi.org/10.1038/s41467-023-44117-x) compares microdissected nodular and internodular compartments. GEO sample identities and the figure source establish13 paired patients/26 libraries. The paper-linked repository at commit `faa271947ae6ee236c2491000e19de638578e48f` was inspected: it contains single-cell/spatial analyses, not the bulk limma fit. We reconstructed bulk methods independently and kept this distinction explicit.

The complete55,765-gene raw matrix equals frozen target counts. Independent GENCODEv19 exon-union lengths allow RPKM and log2(RPKM+1) reconstruction. Removing each patient intercept reproduces780 source-expression cells with RMSE.003916; alternative end-minus-start length/rounding conventions reduce this to.001087 but do not establish exact upstream processing. All30 source genes have constant within-patient sums after correction, to about10⁻¹⁴, directly identifying patient-effect removal. Source and reconstructed effects agree closely across466 matchable genes: median absolute difference.000347. The source's467 adjusted p-values exactly equal BH adjustment with55,765 hypotheses (maximum absolute residual1.39×10⁻¹⁶).

Holding the expression matrix, contrast and full testing family fixed changes the conclusion sharply when the variance model changes:

| Fit | Residual df | Median absolute log10 p error vs source | Genes q<.05 | TRIM9 q |
|---|---:|---:|---:|---:|
| Patient in limma design |12|1.71906|0|.983008|
| Patient removal followed by unpaired limma |24|.005922|464|.030793|
| Published source |not reported|—|467|.030209|

The two fits have identical effects. The two-step reconstruction recovers460 of467 source q-positive rows, with4 additional q-positive genes; the unmatched identifier and source-specific input discrepancies remain visible. Removing patient effects and then retaining24 residual degrees of freedom treats the corrected libraries as though the12 patient coefficients had not been estimated. The corresponding paired model has12 residual degrees of freedom. This is a concrete variance-estimation concern, far more explanatory than a generic DESeq2-versus-limma label. The full-family paired q is also sensitive to the55,765-gene family: applying the benchmark family to the same RPKM/paired method gives TRIM9 q≈.49017; neither matches source. DESeq2's reference TRIM9 effect +.58447/q.13965 is a separate count-model result.

An independent diagnostic using only the **exact30 published expression profiles and p-values** reconstructs source p-values to maximum8.8×10⁻¹⁴ log10 error with total degrees of freedom24.3730757 and prior-variance contribution≈3.760×10⁻⁶. The independent full-family unpaired fit estimates residual df24 plus prior df≈.3732; the paired fit estimates residual df12 plus prior df≈.3738. A mathematical caveat matters: source p-values alone identify total df and prior-df×variance, so residual df12 plus an assumed prior df12.373 is algebraically equivalent. That much larger prior is not produced by the independently reconstructed full-family fit. The evidence strongly supports the two-step explanation, but without the bulk script/fit object it is an inference, not proof of the authors' exact code or intent.

Historical limma3.50.3 and current3.66.0 were executed on the same reconstructed data. Their p-values differ by at most5.2×10⁻¹⁴. The tested package-version change therefore does not explain the discrepancy. Historical limma ran under modern R4.5.2 and dependencies, not a fully historical environment. Full raw matrices, gene lengths and source-normalized profiles remain separate; no fit conditions preprocessing on the published tested IDs.

Two effect outliers are retained rather than hidden. SNORA70 has published logFC+.540557 but its deposited symbol row is zero in all26 libraries, so that source effect cannot come from that row. SNORD41 has only3 total reads, source logFC−.798742, and reconstructed effect−.169959. GENCODE19 maps both symbols to multiple gene IDs (SNORD41 has2), making symbol-to-copy mapping a concrete input limitation. `source_identifier_diagnostics.tsv` preserves all source rows, copy counts and raw totals. The inspected single-nucleus `convToRpkm` helper rounds RPKM to3 decimals and uses a private `hg19_genes.length` file; that helper is not evidence of an executed bulk limma pipeline. The required original gene-ID count/mapping and length sidecar are named explicitly rather than replacing these genes with guessed aliases.

All60 saved agents agree with the source direction on every evaluable shared gene. All30 specific-request agents share353 source rows and recover4 of467 source q<.05 calls (3 under the extra |LFC|≥1 task rule); ordinary agents cover353–466 source rows and recover4–6 source q<.05 calls. These low DEG overlaps coexist with100% shared direction agreement and the tested source-variance explanation. The source list itself contains399/467 effects below its stated.5 cutoff. Numeric Excel identifier36951 is retained as unmatched rather than silently changed to a plausible MARCH1 label.

**Attribution:** direction is stable; RPKM/count scale changes effect magnitudes modestly; source uncertainty strongly reflects a different two-step variance model; broad multiple-testing family changes q; tested limma version is not the cause. Definitive source-code attribution needs the original bulk script/fit object and unrounded RPKM intermediate. [Dossier](../../../registry/manuscript_reanalysis/GSE239853.json); detailed comparison, historical-version, exact-source variance, and compact plot tables are under `results/manuscript_reanalysis/GSE239853/`.
'''
 write(g,d,nb,body)

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('studies',nargs='*',default=['GSE103001','GSE200616','GSE190384','GSE239853']);args=parser.parse_args()
 for g in args.studies:{'GSE103001':wenric,'GSE200616':psc,'GSE190384':elacestrant,'GSE239853':mben}[g]()
 env={'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'pandas':pd.__version__,'numpy':np.__version__,'matplotlib':matplotlib.__version__,'scipy':scipy.__version__,'openpyxl':openpyxl.__version__}
 for g in args.studies:(ROOT/f'results/manuscript_reanalysis/{g}/python_environment.json').write_text(json.dumps(env,indent=2)+'\n')
