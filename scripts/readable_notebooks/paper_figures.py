"""Replay only existing plotting statements and clarify their labels.

No R/model execution or source-table rewriting occurs. Numerical artists are
fingerprinted before and after label changes. Historical figure files stay intact.
Run with the recorded analysis Python environment, which includes pandas.
"""
import ast
import hashlib
import json
import re
import textwrap
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.text import Text

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/research/readable-figures'
OUT.mkdir(parents=True,exist_ok=True)
ORIGINAL_SAVE=plt.Figure.savefig
RECORDS={}

EXACT={
 'Gene counts depend on the reporting rule':'Recovery of published positive labels',
 'Status recovery depends on reporting rule':'Recovery of published positive labels',
 'Genes within fixed 6,576-gene intersection':'Published positive labels recovered (shared genes only)',
 'q < .05\n& |LFC| ≥ 1':'Adjusted p < 0.05\nand twofold change',
 'Paired\nfull family':'Patient matching;\nall included genes',
 'Pairwise Wald':'Test the two selected groups',
 '4-condition LRT':'Test all four groups together',
 'Count≥10 in≥3':'At least 10 counts\nin at least 3 samples',
 'No prefilter':'No initial count filter',
 'Total count≥10':'At least 10 counts\nin total',
 '12 TAC: benchmark family':'12 operated mice; our gene list',
 '12 TAC: paper family':'12 operated mice; published gene list',
 '12 TAC: paper family + 24-size factors':'12 operated mice; published genes;\nnormalization uses all 24 mice',
 '24 mice: paper family':'All 24 mice; published gene list',
 '6 endpoints: frozen family':'6 mice in compared groups; our genes',
 '6 endpoints: remove counters':'6 mice; remove non-gene counters',
 '6 endpoints: paper family':'6 mice; published gene list',
 '9 mice: paper family':'All 9 mice; published gene list',
 '3.34: published':'Older edgeR;\npublished genes',
 '4.8: published':'Current edgeR;\npublished genes',
 '3.34: unpaired':'Older edgeR;\nomit mouse matching',
 '3.34: reference':'Older edgeR;\nour gene list',
 '3.34: nonzero':'Older edgeR;\nall nonzero genes',
 'Author procedure':'Reconstructed author procedure',
 'Author procedure; unpaired':'Author procedure without mouse matching',
 'DESeq2 reference':'Our DESeq2 comparison',
 'All coding':'All protein-coding genes',
 'Coding / same filter':'Protein-coding genes; same filter',
 'Coding · same count filter':'Protein-coding genes; same count filter',
 'Coding · donor only':'Protein-coding genes; donor adjustment only',
 'All coding · donor + batch':'All protein-coding genes; donor and batch',
 'Coding · donor 52 removed':'Protein-coding genes; donor 52 removed',
 '15 HUVEC samples; mapped published family\nSource labels: PC1 31%, PC2 12%':'15 samples; reconstructed sample differences',
 'Same mapped family and 15-library cohort\nLRT is a reconstruction, not known author code':'Including all 15 samples better explains published p-values',
 'Visible Fig4d genes: reconstructed log2(count+1) row z-scores\nGroup order fixed; original full heatmap matrix/clustering unavailable':'Reconstructed expression patterns for the 28 visible genes',
 'Paired DESeq2 coefficient':'Estimated log2 fold change',
 'Published-count descriptive effect (log2)':'Effect calculated from published counts (log2)',
 'Arithmetic mean of patient ratios':'Average ratios across patients',
 'Mean of patient log ratios':'Average log2 ratios across patients',
 'Source DE\nlabel':'Published\npositive label',
 'Published oriented log2FC':'Published log2 fold change',
 'Reconstructed Wald log2FC':'Recalculated log2 fold change',
 'Adjustment family explains q':'Including all three comparisons explains adjusted values',
 'Per-comparison BH':'Adjust each comparison separately',
 'Pooled three-contrast BH':'Adjust all three comparisons together',
 'Genes in three-comparison union':'Genes selected in any of the three comparisons',
 'Elacestrant / fulvestrant log2FC':'Log2 fold change: elacestrant / fulvestrant',
 'Source-named directions persist across fits':'Named genes keep the same directions',
 'Cohort changes uncertainty':'The samples included affect adjusted p-values',
 'Published logFC':'Published log2 effect',
 'Reconstructed log2(RPKM+1) effect':'Recalculated effect on the published expression scale',
 'Variance model explains p discrepancy':'Accounting for patients changes p-values',
 'Patient in design':'Account for patients in the model',
 'Patient removal → unpaired':'Remove patient effects, then use unpaired test',
 'Conditional edgeR 3.34 reconstruction':'Recalculated effect using the published gene list',
 'BH < .01; no effect-size threshold':'Genes with adjusted p < 0.01; no size cutoff',
 'Direction agrees; |LFC| ≥ 1 fails':'Decrease is smaller than twofold',
 'Frozen DESeq2':'Our DESeq2 comparison',
 'Figure sign harmonized to task contrast':'Both calculations use the same group order',
 'Filter and pairing controls':'Gene filtering and sample matching change the list',
 'Median |Δ log2FC| vs published selected DEGs':'Median absolute log2-effect difference from published genes',
 'Same 16,762-gene family':'The same 16,762 genes are tested',
 'Paired · paper CPM filter':'Matched mice; published count filter',
 'Paired · benchmark filter':'Matched mice; our count filter',
 'Unpaired · paper CPM filter':'Matching omitted; published count filter',
 'Paired limma-trend':'Reconstructed method with mouse matching',
 'Independent filtering':'Exclude low-count genes during adjustment',
 'Full finite-p BH':'Adjust all genes with a p-value',
 'Pairwise Wald':'Test the two selected groups',
 '4-condition LRT':'Test for any difference across four groups',
 'Median |Δ log10 p| versus source':'Median absolute log10 p-value difference from paper',
 'Within-gene z-score':'Expression relative to each gene’s mean (standard deviations)',
 'Size factors: file named Norm_count':'Scaling divisors from “Norm_count”',
 'Size factors: file named Raw_count':'Scaling divisors from “Raw_count”',
 'No prefilter; full BH':'All genes; adjust all p-values',
 'No prefilter; IF':'All genes; low-count adjustment filter',
 'Count ≥10 in ≥3; IF':'Counts ≥10 in ≥3 samples; adjustment filter',
 'Total count ≥10; IF':'Total counts ≥10; adjustment filter',
 'Frozen input':'Original supplied input',
 'DEGs: BH < .05 and |LFC| ≥ 1':'Genes passing adjusted p < 0.05 and twofold change',
}


def words(text):
    if text in EXACT:return EXACT[text]
    if text.startswith('15 HUVEC samples;'):return 'Reconstructed differences among 15 samples'
    if text.startswith('All 373,752 cells reconstruct'):return 'All 373,752 table values confirm the normalization relationship'
    flattened=' '.join(text.split())
    for old,new in EXACT.items():
        if flattened==' '.join(old.split()):return new
    replacements=[('Published −log10(raw P)','Published −log10 p-value'),
      ('Reconstructed −log10(raw P)','Recalculated −log10 p-value'),
      ('Published −log10 q','Published −log10 adjusted p-value'),
      ('Reconstructed −log10 q','Recalculated −log10 adjusted p-value'),
      ('Reconstructed −log10 p','Recalculated −log10 p-value'),
      ('Published −log10 p','Published −log10 p-value'),
      ('Frozen family','Our gene list'),('frozen family','our gene list'),
      ('benchmark family','our gene list'),('paper family','published gene list'),
      ('same family','same genes'),('reference family','our gene list'),
      ('source family','published gene list'),('Joint-cohort reconstruction','Include all original sample groups'),
      ('Endpoint-only fit','Use only the two compared groups'),
      ('joint cohort','all sample groups'),('fitting cohort','samples used to estimate the model'),
      ('Ordinary agents','General-request agents'),('Specified agents','Detailed-instruction agents'),
      ('Sol-low specified repetition 1 shown','GPT Sol low; detailed instructions; repeat 1'),
      ('Spearman ρ','Rank-order agreement'),('shared finite effects','genes with comparable effects'),
      ('No missing count was imputed.','Unavailable counts were not filled in.'),
      ('Outside chr8','Outside chromosome 8'),('Chr8','Chromosome 8'),
      ('held-out means','means for genes not used to estimate scaling'),
      ('exact q recovery','exact adjusted-value agreement'),
      ('Benchmark effect cutoff','Twofold-change threshold'),
      ('same endpoint contrast','same requested group comparison'),
      ('not tested by frozen filter','excluded by our count filter'),
      ('Four ordinary calls','Four general-request results'),
      ('15-library cohort','all 15 samples'),('24-size factors','normalization from 24 samples'),
      ('time adjusted','adjusted for collection time'),
      ('DESeq2 adjusted','DESeq2; adjust for time'),('edgeR adjusted','edgeR; adjust for time'),
      ('unadjusted','without time adjustment'),
      ('Specified-workflow agent','Agent with detailed instructions'),
      ('conditional 9-sample fit','source-informed 9-sample calculation'),
      ('Conditional DESeq','Source-informed DESeq'),('Conditional edgeR','Source-informed edgeR'),
      ('95% Wald interval','95% interval'),('q < .05','adjusted p < 0.05'),
      ('q<.05','adjusted p < 0.05'),('q=.05','adjusted p = 0.05'),
      ('log2FC','log2 fold change'),('size factors','scaling divisors'),
      ('size factor','scaling divisor'),('libraries','samples'),('family','gene list')]
    for a,b in replacements:text=text.replace(a,b)
    return text.replace('p-value-value','p-value')


def data_hash(fig):
    digest=hashlib.sha256()
    for ax in fig.axes:
        digest.update(repr((ax.get_xlim(),ax.get_ylim(),ax.get_xscale(),ax.get_yscale())).encode())
        for line in ax.lines:
            digest.update(repr((list(line.get_xdata()),list(line.get_ydata()))).encode())
        for collection in ax.collections:
            digest.update(np.asarray(collection.get_offsets()).tobytes())
            if hasattr(collection,'get_segments'):
                for segment in collection.get_segments():digest.update(np.asarray(segment).tobytes())
        for patch in ax.patches:
            if hasattr(patch,'get_xy'):digest.update(repr(patch.get_xy()).encode())
            if hasattr(patch,'get_width'):digest.update(repr((patch.get_width(),patch.get_height())).encode())
        for im in ax.images:digest.update(np.asarray(im.get_array()).tobytes())
    return digest.hexdigest()


def save_clean(fig, sid, kind='main'):
    key=sid+('_additional' if kind=='additional' else '')
    if key in RECORDS:return
    before=data_hash(fig)
    # Tick formatters otherwise overwrite direct Text edits on the next draw.
    fig.canvas.draw()
    for ax in fig.axes:
        for name in ('x','y'):
            ticks=getattr(ax,'get_'+name+'ticks')()
            old=[t.get_text() for t in getattr(ax,'get_'+name+'ticklabels')()]
            new=[words(t) for t in old]
            if new!=old:
                limits=getattr(ax,'get_'+name+'lim')()
                getattr(ax,'set_'+name+'ticks')(ticks,labels=new)
                getattr(ax,'set_'+name+'lim')(limits)
    # Remove dense captions below historical figures; their full content is explained in the notebook.
    for text in list(fig.texts):
        if text is not getattr(fig,'_suptitle',None):text.remove()
    if getattr(fig,'_suptitle',None):fig._suptitle.remove();fig._suptitle=None
    for item in fig.findobj(Text):item.set_text(words(item.get_text()))
    width,height=fig.get_size_inches();fig.set_size_inches(width*1.18,height*1.20)
    for ax in fig.axes:
        ax.set_title('\n'.join(textwrap.wrap(ax.get_title(),48,break_long_words=False)),fontsize=11)
        ax.set_xlabel('\n'.join(textwrap.wrap(ax.get_xlabel(),50,break_long_words=False)),fontsize=10)
        ax.set_ylabel('\n'.join(textwrap.wrap(ax.get_ylabel(),48,break_long_words=False)),fontsize=10)
        ax.tick_params(labelsize=9)
    if any(getattr(ax,'_colorbar',None) is not None for ax in fig.axes):
        fig.tight_layout()
    else:
        fig.set_layout_engine('constrained')
    after=data_hash(fig);assert after==before
    paths=[]
    for ext in ('png','svg','pdf'):
        path=OUT/(key+'.'+ext);ORIGINAL_SAVE(fig,path,dpi=180,bbox_inches='tight');paths.append(str(path.relative_to(ROOT)))
    RECORDS[key]={'study_id':sid,'kind':kind,'paths':paths,'numerical_artists_sha256':before,
                  'data_unchanged_by_label_edit':True,'png_sha256':hashlib.sha256((OUT/(key+'.png')).read_bytes()).hexdigest()}


def intercepted(fig, filename, *args, **kwargs):
    path=Path(filename)
    sid=next(part for part in path.parts if re.fullmatch(r'GSE\d+',part))
    kind='additional' if 'Fig4d_labelled' in path.name or 'reconstruction' in path.name else 'main'
    save_clean(fig,sid,kind)


class NoTableWrites(ast.NodeTransformer):
    def visit_Expr(self,node):
        if isinstance(node.value,ast.Call) and isinstance(node.value.func,ast.Attribute) and node.value.func.attr in {'to_csv','write_text','write_bytes'}:
            return None
        return self.generic_visit(node)


def plotting_nodes(path, first, last, namespace):
    tree=ast.parse(path.read_text())
    tree.body=[node for node in tree.body if first<=node.lineno<=last]
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),namespace)


def main():
    plt.Figure.savefig=intercepted
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    ns=dict(ROOT=ROOT,pd=pd,np=np,plt=plt,json=json,BLUE='#0072B2',ORANGE='#D55E00',GREY='#777777',GREEN='#009E73')
    ns['read']=lambda p:pd.read_csv(p,sep='\t',index_col=0)
    ns['savefig']=lambda fig,sid:(save_clean(fig,sid),plt.close(fig))
    def line(ax,x,y):
        low=min(x.min(),y.min());high=max(x.max(),y.max());ax.plot([low,high],[low,high],c='#777777',lw=.8,ls='--')
    ns['line']=line
    path=ROOT/'analysis/reanalysis/GSE103001/package_notebook.py'
    for node in ast.parse(path.read_text()).body:
        if isinstance(node,ast.FunctionDef) and node.name in ['wenric','elacestrant','psc','mben']:
            body=[]
            for statement in node.body:
                body.append(statement)
                if any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='savefig' for x in ast.walk(statement)):break
            else:raise RuntimeError('Missing plot boundary')
            node.body=body
            module=NoTableWrites().visit(ast.Module(body=[node],type_ignores=[]))
            exec(compile(ast.fix_missing_locations(module),str(path),'exec'),ns)
            ns[node.name]()
    # This existing module contains only plotting and reads. Stop before its GSE96566 dispatch.
    path=ROOT/'analysis/reanalysis/GSE218522/plot_diagnostics.py'
    tree=ast.parse(path.read_text());tree.body=[x for x in tree.body if x.lineno<68 and not (isinstance(x,ast.FunctionDef) and x.name=='save')]
    middle={'__file__':str(path),'__name__':'plot_replay','save':lambda fig,sid,caption:(save_clean(fig,sid),plt.close(fig))}
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),middle)
    # The remaining figures use cached numerical comparison tables, not the summarizers' write paths.
    for sid,start,end in [('GSE194273',38,40),('GSE305898',25,37),('GSE240483',21,31)]:
        out=ROOT/'results/manuscript_reanalysis'/sid;dat=ROOT/'data/manuscript_reanalysis'/sid
        local=dict(ns,out=out,dat=dat,study=sid)
        if sid=='GSE194273':
            base='edgeR_edgeR334_published_family_paired'
            local.update(base=base,pub=ns['read'](ROOT/'data/manuscript_audit/GSE194273/published_selp_high_vs_low.tsv'),
                fit=ns['read'](out/base/'results.tsv'),modelrows=pd.read_csv(out/'model_comparisons.tsv',sep='\t').to_dict('records'))
        elif sid=='GSE305898':
            cmp=pd.read_csv(out/'earlylate_model_comparisons.tsv',sep='\t');key='HUVEC15_joint_unpaired_expandedfamily'
            local.update(pca=pd.read_csv(out/'PCA_recipe_sensitivity.tsv',sep='\t'),
                samples=pd.read_csv(dat/'samples.tsv',sep='\t',index_col=0),
                row=cmp[(cmp.model==key)&(cmp.output=='results_LRT_ashr_shrinkage.tsv')].iloc[0],
                wald=cmp[(cmp.model==key)&(cmp.output=='results.tsv')].iloc[0],
                adjust=pd.read_csv(out/'CD44_fixed_model_adjustment_controls.tsv',sep='\t').to_dict('records'))
        else:
            local.update(agents=json.loads((out/'agent_corrected_input_summary.json').read_text()),
                scale=pd.read_csv(out/'deposit_scaling_diagnostics.tsv',sep='\t'))
        plotting_nodes(ROOT/f'analysis/reanalysis/{sid}/summarize.py',start,end,local)
    path=ROOT/'analysis/reanalysis/GSE96566/plot_table_s2.py'
    import runpy
    runpy.run_path(str(path),run_name='__main__')
    assert len(RECORDS)==15,len(RECORDS)
    (ROOT/'registry/readable-paper-figures-001.json').write_text(json.dumps(RECORDS,indent=2)+'\n')
    print('Saved 15 figures with clearer labels; plotted numerical data unchanged.')


if __name__=='__main__':main()
