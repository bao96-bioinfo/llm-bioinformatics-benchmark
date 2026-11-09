"""Publication-facing diagnostic plots from investigator-only fixed-gene controls."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

OUT=Path('results/instruction-study/independent-review-001')
data=json.loads((OUT/'control-metrics.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10,'axes.titlesize':11,'figure.dpi':140,'savefig.dpi':200,'pdf.fonttype':42})
orders={
 'GSE194273':[
  ('recipe-baseline','DESeq2\nspecified gene filter'),
  ('publication-baseline','DESeq2\npublished gene set'),
  ('edger334-recipe-baseline','edgeR 3.34\nspecified gene filter'),
  ('edger334-publication-baseline','edgeR 3.34\npublished gene set'),
  ('edger_current-publication-baseline','edgeR 4.8\npublished gene set'),
  ('edger334-publication-unpaired','edgeR 3.34\nomit mouse pairs')],
 'GSE322686':[
  ('recipe-baseline','Specified\ngene filter'),
  ('sum20-baseline','Full-cohort\ntotal count >20')],
 'GSE218522':[
  ('recipe-baseline','Specified\ngene filter'),
  ('sum20-baseline','Total >20\nfiltering target α=.05'),
  ('sum20-baseline-alpha01','Total >20\nfiltering target α=.10'),
  ('sum20-baseline_alphabetic-alpha01','Same four groups\nnew reference group')]
}
fields=['log2_fold_change','p_value','adjusted_p_value']
titles=['Signed log2 fold change','Raw p-value on −log10 scale','Adjusted p-value on −log10 scale']
figures={}
row_changes={
 'GSE194273':'Rows show these calculation choices: the first is DESeq2 with the specified gene filter; the second uses the published gene set with DESeq2; the third uses the author edgeR 3.34 method with the specified filter; the fourth combines edgeR 3.34 with the published set; the fifth changes edgeR to version 4.8 while retaining that set; the last uses edgeR 3.34 and the published set but omits the real mouse pairs. edgeR and DESeq2 are different RNA-seq analysis packages.',
 'GSE322686':'Both rows use the same nine samples, three age groups and DESeq2 comparison. The first requires at least 10 reads in at least three libraries. The second keeps genes whose total count across all nine libraries exceeds 20.',
 'GSE218522':'The first row requires at least 10 reads in at least six libraries. The second changes to total count >20 across all 24 libraries, retaining independent-filtering target alpha=.05. The third changes that target to .10 when extracting results from the same fit. Alpha selects which very low-expression genes receive multiple-testing correction; it is separate from the final .05 reporting cutoff. The last row also uses Hypoxia_Sham as the reference group used to express the same four group means.'}
findings={
 'GSE194273':'On 15,533 fixed effects and p-values, the prescribed DESeq2 calculation has effect MSE 0.00287 and log-p MSE 0.0929; edgeR 3.34 on the published gene set reduces these to 1.74×10⁻⁹ and 7.72×10⁻⁸. On 11,888 fixed adjusted p-values, log-q MSE falls from 0.0887 to 1.00×10⁻⁷. Omitting genuine mouse pairs worsens agreement.',
 'GSE322686':'On 15,827 fixed effects and 15,826 fixed probabilities, changing the gene filter to full-nine-library total count >20 reduces effect MSE from 5.21×10⁻⁵ to 5.87×10⁻²³, log-p MSE from 0.0244 to 6.28×10⁻¹⁵ and log-q MSE from 0.0216 to 9.35×10⁻¹⁵. The biological model and target contrast are unchanged.',
 'GSE218522':'On 15,196 fixed effects, 15,194 fixed raw p-values and 14,604 fixed adjusted p-values, the prescribed calculation has MSEs 1.32×10⁻⁶, 3.66×10⁻⁴ and 9.60×10⁻⁴. Total count >20, alpha .10 and an equivalent reference coding reduce them to 7.36×10⁻²², 7.51×10⁻¹⁶ and 7.19×10⁻¹⁶. Alpha changes adjusted p-values through independent filtering; the reference coding preserves the biological model.'}
for study,order in orders.items():
 s=data['studies'][study]
 order=[(identity,label) for identity,label in order if identity in s['controls']]
 fig,axes=plt.subplots(1,3,figsize=(15.4,3.0 if study=='GSE322686' else 4.7),layout='constrained')
 for ax,field,title in zip(axes,fields,titles):
  vals=[]
  for identity,_ in order:
   metric=s['controls'][identity]['fixed_shared']['statistics'][field]
   if field!='log2_fold_change':metric=metric['negative_log10_positive_only']
   vals.append(metric['mse'])
  y=list(range(len(order)))
  ax.scatter(vals,y,s=58,color=['#3d6d92' if i==0 else '#22917b' for i in y],zorder=3)
  ax.set_xscale('log');ax.invert_yaxis()
  ax.set_yticks(y,[label for _,label in order])
  ax.set_title(f'{title}\nFixed shared genes: {s["fixed_shared_sets"][field]["n"]:,}')
  ax.set_xlabel('Mean squared error versus publication (log axis)')
  ax.grid(axis='x',alpha=.25)
  lo=min(vals);hi=max(vals)
  ax.set_xlim(lo*.16,hi*30)
  for value,yy in zip(vals,y):ax.annotate(f'{value:.2g}',(value,yy),xytext=(5,0),textcoords='offset points',va='center',fontsize=8)
 fig.suptitle(f'{study}: Why did the numbers differ? Same samples and comparison',fontsize=13)
 path=OUT/f'{study}-control-agreement.png';fig.savefig(path);fig.savefig(path.with_suffix('.pdf'));plt.close(fig)
 figures[study]=[{'path':str(path),'pdf_path':str(path.with_suffix('.pdf')),'experiment':f'This investigator-only diagnostic compares controlled calculations with the original {study} numerical table. Every calculation uses the full supplied set of samples and the requested direction of comparison. Each panel uses the same shared genes across its control rows. The published-gene and total-count choices were informed by the publication and do not count as blind-agent successes.','explanation':'**x-axis**: Mean squared numerical error on a logarithmic scale; farther left means closer agreement. **y-axis**: The calculation used for each control row. **Each point** is one controlled calculation compared with the publication on the fixed shared genes named above the panel. The left panel compares signed log2 effects, the middle compares −log10 raw p-values, and the right compares −log10 adjusted p-values. Missing or zero probabilities are never replaced by a small artificial value. '+row_changes[study]+' '+findings[study]+' Exact matches, tolerance counts and coverage are recorded separately in control-metrics.json.'}]
(OUT/'diagnostic-figure-index.json').write_text(json.dumps(figures,indent=2)+'\n')
print(json.dumps({s:[v['path'] for v in f] for s,f in figures.items()}))
