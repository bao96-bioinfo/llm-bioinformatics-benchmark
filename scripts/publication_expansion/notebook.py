"""Append ten evidence-bound publication sections without replacing earlier work."""
import copy
import html
import inspect
import json
from pathlib import Path

import matplotlib.pyplot as plt
import nbformat as nbf
import numpy as np
import csv
from instruction_study.notebooks import rows_table
from IPython.display import display, HTML, Markdown
from nbclient import NotebookClient

from ai4de.artifacts import sha256_file, write_new_json
from instruction_study.numerics import FIELDS, read_table, compare_tables, calls
from instruction_study.assessment import verify_terminal_receipts
from .release import ROOT, read_json, load_release

TAG='publication-expansion-v1'
FIELD_LABELS={'log2_fold_change':'Log2 fold change','p_value':'Raw p-value','adjusted_p_value':'Adjusted p-value'}


def merge_extension(original,extension,preface):
    result=copy.deepcopy(original)
    preserved=[c for c in result.cells if TAG not in c.metadata.get('tags',[])]
    intro=nbf.v4.new_markdown_cell(preface,metadata={'tags':[TAG]})
    extra=copy.deepcopy(extension.cells)
    for c in extra:c.metadata['tags']=list(dict.fromkeys([*c.metadata.get('tags',[]),TAG]))
    result.cells=[intro,*preserved,*extra]
    return result


def metric_rows(comparison):
    rows=[]
    for field in FIELDS:
        scales=['original'] if field=='log2_fold_change' else ['original','negative_log10']
        for scale in scales:
            m=comparison[field][scale]
            rows.append({'Quantity':FIELD_LABELS[field],'Scale':'Original' if scale=='original' else '−log10 (positive values only)',
                'Compared genes':m['n'],'MSE':m['mse'],'Pearson r':m['pearson_r'],'Spearman rho':m['spearman_rho'],
                'Exactly equal':m['exact']})
    return rows_table(rows)


def numerical_scatter(paper,agent,study):
    shared=sorted(set(paper)&set(agent))
    fig,axes=plt.subplots(1,3,figsize=(13.2,4.4),layout='constrained')
    for ax,field in zip(axes,FIELDS):
        pairs=[(paper[k][field],agent[k][field]) for k in shared if paper[k][field] is not None and agent[k][field] is not None]
        if field!='log2_fold_change':pairs=[(a,b) for a,b in pairs if a>0 and b>0]
        xy=np.asarray(pairs,dtype=float).reshape((-1,2))
        if field!='log2_fold_change':xy=-np.log10(xy)
        if len(xy):
            lo,hi=float(xy.min()),float(xy.max());padding=max(.02,(hi-lo)*.04)
            ax.scatter(xy[:,0],xy[:,1],s=5,alpha=.22,color='#246E8F',linewidths=0,rasterized=True)
            ax.plot([lo-padding,hi+padding],[lo-padding,hi+padding],ls='--',color='#555555',lw=1)
            ax.set(xlim=(lo-padding,hi+padding),ylim=(lo-padding,hi+padding))
        suffix=' (−log10)' if field!='log2_fold_change' else ''
        ax.set(xlabel='Original publication'+suffix,ylabel='Blind agent analysis'+suffix,title=FIELD_LABELS[field])
        ax.set_box_aspect(1);ax.text(.03,.97,f'{len(xy):,} genes',transform=ax.transAxes,va='top',fontsize=9)
    fig.suptitle(study+' · Opus 5.5 xhigh · specific + covariate · first analysis',fontsize=12)
    return fig


def decision_plot(paper,agent,study):
    a,b=calls(paper),calls(agent);shared=a&b
    labels=['Publication only','Both tables','Agent only'];values=[len(a-b),len(shared),len(b-a)]
    fig,ax=plt.subplots(figsize=(6.8,3.7),layout='constrained')
    bars=ax.barh(labels,values,color=['#BC7845','#387D76','#306A9A'])
    ax.bar_label(bars,padding=4,fmt='%d');ax.invert_yaxis();ax.set(xlabel='Number of genes',title=study+' · same numerical decision rule')
    ax.set_xlim(0,max(values+[1])*1.18)
    return fig


def show_saved_episode(record,release):
    episode=Path(record['source_episode']);case=Path(release)/'cases'/record['study_id']/'specific_covariate'
    items=[('Exact prompt',(case/'prompt.txt').read_text()),('Final agent report',json.dumps(read_json(episode/'result.json').get('report'),indent=2)),
        ('Executed R program',(episode/'task/work/analysis.R').read_text() if (episode/'task/work/analysis.R').exists() else 'No program saved.')]
    for label,text in items:display(HTML('<details><summary>'+html.escape(label)+'</summary><pre>'+html.escape(text)+'</pre></details>'))


def coverage_rows(paper,agent,comparison):
    rows=[]
    for field in FIELDS:
        m=comparison[field]
        rows.append({'Quantity':FIELD_LABELS[field],'Publication non-missing':sum(v[field] is not None for v in paper.values()),
            'Agent non-missing':sum(v[field] is not None for v in agent.values()),'Paired non-missing':m['original']['n'],
            'Publication missing on shared IDs':m['missing_first'],'Agent missing on shared IDs':m['missing_second'],
            'One zero p-value':m.get('one_zero'),'Both zero p-values':m.get('both_zero')})
    return rows_table(rows)


def tolerance_rows(comparison):
    rows=[]
    for t,n in comparison['log2_fold_change']['within_absolute'].items():
        rows.append({'Quantity':'Log2 fold change','Tolerance':'Absolute difference ≤ '+t,'Within tolerance':n,'Denominator':comparison['log2_fold_change']['original']['n']})
    for field in ('p_value','adjusted_p_value'):
        m=comparison[field]['ratios']
        for t,n in m['within_factor'].items():rows.append({'Quantity':FIELD_LABELS[field],'Tolerance':'Larger / smaller ≤ '+t,'Within tolerance':n,'Denominator':m['n']})
    return rows_table(rows)


def verify_reviews(reviews,expected,root):
    if len(reviews)!=len(expected) or {r['study_id'] for r in reviews}!=set(expected):
        raise ValueError('Independent review must cover each study exactly once')
    for review in reviews:
        sources=review.get('source_hashes',{})
        if not sources or review.get('initial_hypotheses_path') not in sources:
            raise ValueError('Independent review lacks bound initial hypotheses')
        evidence=list(sources.items())+[(d['table_path'],d['sha256']) for d in review.get('diagnostics',[])]
        for rel,expected_hash in evidence:
            path=Path(root)/rel
            if not path.is_file() or sha256_file(path)!=expected_hash:
                raise ValueError('Independent review evidence changed: '+rel)


def diagnostic_kind(path):
    with Path(path).open() as stream:
        fields=csv.DictReader(stream,delimiter='\t').fieldnames or []
    return 'gene_results' if {'feature_id',*FIELDS}<=set(fields) else 'summary'


def show_review_diagnostic(path,paper):
    path=Path(path)
    if diagnostic_kind(path)=='gene_results':
        metric_rows(compare_tables(paper,read_table(path)))
        return
    with path.open() as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
    columns=list(rows[0]) if rows else []
    limit=20
    if 'log2_fold_change_mse' in columns:
        limit=len(rows)
        preferred=['variant','scope','shared_rows','log2_fold_change_n','log2_fold_change_mse',
                   'p_value_n','p_value_mse','p_value_median_ratio','adjusted_p_value_n',
                   'adjusted_p_value_mse','adjusted_p_value_median_ratio']
        columns=[c for c in preferred if c in columns]
    elif 'variant' in columns and 'mse' in columns:
        limit=len(rows)
        columns=[c for c in ['variant','scope','field','paired_values','mse','pearson_r','spearman_rho','median_p_ratio','negative_log10_mse'] if c in columns]
    elif 'variant' in columns and 'before_mse' in columns:
        limit=len(rows)
        columns=[c for c in ['variant','field','n_finite_in_publication_blind_control','before_mse','after_mse','before_pearson_r','after_pearson_r','before_spearman_rho','after_spearman_rho'] if c in columns]
    if limit==len(rows) and any('mse' in c for c in columns):
        for row in rows:
            for key in columns:
                if key in ('variant','scope','field'):continue
                try:row[key]=float(row[key])
                except (ValueError,TypeError):pass
    rows_table([{k:r[k] for k in columns} for r in rows[:limit]])
    display(Markdown(f'Showing {min(limit,len(rows)):,} of {len(rows):,} rows. The full table is linked above.'))


def first_run_text(record,review):
    if isinstance(review.get('first_run_summary'),str):return review['first_run_summary']
    c=record.get('publication_comparison')
    if not c:return 'The first run did not supply a usable numerical comparison.'
    e=c['log2_fold_change'];rule=c['standard_rule']
    fmt=lambda value:'not assessed' if value is None else f'{value:.4g}'
    return (f"**First run in numbers:** {c['first_rows']:,} publication rows and {c['second_rows']:,} agent rows; "
            f"{c['shared_rows']:,} shared gene IDs. The effect direction agrees for {e['same_direction']:,}/{e['original']['n']:,} comparable genes. "
            f"MSE is {fmt(e['original']['mse'])} for effect size, {fmt(c['p_value']['original']['mse'])} for raw p-values, "
            f"and {fmt(c['adjusted_p_value']['original']['mse'])} for adjusted p-values. "
            f"Using the same numerical cutoff, the publication table calls {rule['first_DEGs']:,} genes and the agent calls {rule['second_DEGs']:,}; "
            f"{rule['overlap']:,} genes appear in both lists.")


def verify_notebook_evidence(release,run,assessment,records):
    run=Path(run);assessment=Path(assessment);binding=read_json(assessment/'binding.json')
    if binding.get('release_manifest_sha256')!=sha256_file(release['root']/'manifest.json'):
        raise ValueError('Assessment release binding differs')
    if binding.get('completion_sha256')!=sha256_file(run/'completion.json'):
        raise ValueError('Assessment completion binding differs')
    completion=read_json(run/'completion.json');run_binding=read_json(run/'binding.json')
    if completion['binding']!=run_binding or run_binding['manifest_sha256']!=binding['release_manifest_sha256']:
        raise ValueError('Run/release binding differs')
    if completion['identities']!=sorted(r['episode_id'] for r in release['schedule']):raise ValueError('Run identities differ')
    verify_terminal_receipts(run,release['schedule'],completion['terminal_receipts'])
    for record in records:
        ep=run/'episodes'/record['episode_id']
        if Path(record['source_episode']).resolve()!=ep.resolve():raise ValueError('Episode source differs')
        if 'table_path' in record and sha256_file(record['table_path'])!=record['table_sha256']:
            raise ValueError('Agent table changed after assessment')
        current={str(p.relative_to(ep)):sha256_file(p) for p in (ep/'task/work').rglob('*') if p.is_file()}
        if record.get('artifact_hashes')!=current:raise ValueError('Agent artifacts changed after assessment')


def build_notebook(release_path,run_path,assessment_path,execute=False):
    release=load_release(release_path);run=Path(run_path);assessment=Path(assessment_path)
    for rel,h in read_json(assessment/'manifest.json').items():
        if sha256_file(assessment/rel)!=h:raise ValueError('Assessment evidence changed')
    records=read_json(assessment/'records.json');summary=read_json(assessment/'summary.json')
    expected={r['episode_id'] for r in release['schedule']}
    if len(records)!=10 or {r['episode_id'] for r in records}!=expected:raise ValueError('Notebook must retain all ten identities')
    verify_notebook_evidence(release,run,assessment,records)
    reviews_path=ROOT/'results/publication-expansion/independent-review-001/records.json'
    reviews=read_json(reviews_path);review_map={r['study_id']:r for r in reviews}
    verify_reviews(reviews,{r['study_id'] for r in records},ROOT)
    notebook_path=ROOT/'notebooks/02_published_studies.ipynb';original=nbf.read(notebook_path,as_version=4)
    old_hash=sha256_file(notebook_path);archive=ROOT/'notebooks/archive'/f'02_published_studies.before-publication-expansion-{old_hash[:12]}.ipynb'
    if not any(TAG in c.metadata.get('tags',[]) for c in original.cells) and not archive.exists():archive.write_bytes(notebook_path.read_bytes())
    nb=nbf.v4.new_notebook(metadata=copy.deepcopy(original.metadata))
    def md(text):nb.cells.append(nbf.v4.new_markdown_cell(text))
    def code(text):nb.cells.append(nbf.v4.new_code_cell(text,metadata={'jupyter':{'source_hidden':True}}))
    md('<a id="publication-expansion"></a>\n\n# Ten additional publications: one new Opus analysis per study\n\n'
       'We selected ten additional publications because the public files contained unnormalized gene counts, usable sample metadata and a complete gene-level results table with effect sizes, raw p-values and adjusted p-values. '
       'Selection and the comparison for each study were fixed before these agent runs. These studies were selected for available data and complete result tables. They are not a random sample of all RNA-seq studies.\n\n'
       '- **Agent:** Claude Opus 5.5, xhigh effort, one fresh analysis per study.\n'
       '- **Request:** the existing specific-plus-covariate prompt. It requires a metadata audit, a justified model and checks that the requested effect can be estimated.\n'
       '- **Analysis:** DESeq2 1.50.2 in the same pinned container. The numerical settings are unchanged from the preceding experiment.\n'
       '- **Blind input:** counts, sample metadata, annotation and the requested comparison. The agent could not retrieve or inspect publication methods, tables or author code. Public identifiers may still be recognizable from training.\n'
       '- **Comparison:** match the same gene identifiers and compare each original paper value with the first saved agent value. Later review calculations remain separate.\n'
       '- **Independent review:** a separate AI reviewer examined the original sources, recorded initial hypotheses, inspected the agent code and ran controlled calculations. This is computational review, not measured human-analyst performance.\n'
       '- **Limits:** one run per study cannot measure repeat stability or compare models. An accepted final report is not sufficient evidence of successful execution.')
    md('**Terms used below:**\n\n'
       '- **Gene counts:** the number of sequencing reads assigned to each gene in each sample. The agent fits a model to these counts.\n'
       '- **Log2 fold change:** the estimated difference between the requested groups. A value of +1 means twice as much expression in the first named group; −1 means half as much.\n'
       '- **Raw p-value:** the model-based test result for one gene. The adjusted p-value also accounts for testing many genes.\n'
       '- **Covariate:** another recorded sample characteristic that may need to enter the model, such as patient identity or batch. The agent must justify its inclusion. Missing information cannot be recovered by adding an invented covariate.\n'
       '- **Effect-size shrinkage:** a statistical step that moves uncertain effect estimates toward zero. An unshrunk estimate has not undergone that step. This choice can change effect sizes even when both analyses use the same samples.\n'
       '- **Filtering:** deciding which genes have enough information to analyze or to include in the adjusted-p-value calculation. A missing result is not the same as evidence of no difference.')
    code("from pathlib import Path\nimport sys, json\nimport matplotlib.pyplot as plt\nimport csv\nfrom IPython.display import display, Markdown\nEXP_ROOT=Path.cwd()\nif not (EXP_ROOT/'scripts/publication_expansion').is_dir(): EXP_ROOT=EXP_ROOT.parent\nsys.path[:0]=[str(EXP_ROOT/'src'),str(EXP_ROOT/'scripts')]\nimport numpy as np\nfrom instruction_study.notebooks import rows_table, display_figure\nfrom publication_expansion.notebook import FIELD_LABELS, numerical_scatter, decision_plot, metric_rows, coverage_rows, tolerance_rows, show_saved_episode\nfrom instruction_study.numerics import FIELDS, read_table, compare_tables, calls\nEXP_RELEASE=EXP_ROOT/"+repr(str(Path(release_path).relative_to(ROOT)))+"\nEXP_ASSESSMENT=EXP_ROOT/"+repr(str(assessment.relative_to(ROOT)))+"\nEXP_RECORDS=json.loads((EXP_ASSESSMENT/'records.json').read_text())\nEXP_BY_STUDY={r['study_id']:r for r in EXP_RECORDS}\nEXP_FIGURES=EXP_ROOT/'figures/publication-expansion-001'\nEXP_FIGURES.mkdir(parents=True,exist_ok=True)\nplt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':125})")
    md(f"**Saved outcomes:** {summary['status']['strict_completed']}/10 reports completed without a format clarification; {summary['status']['recovered']}/10 completed with format-only assistance. "
       f"The independent execution check found {summary['check_pass_counts'].get('executed_table',0)}/10 tables produced by the executed R programs. These counts have different meanings and remain separate.")
    code("rows_table([{'Study':r['study_id'],'Report':r['status'],'Program produced the table':r['checks'].get('executed_table'), 'Covariate audit files':r['checks'].get('covariate_audit_present'),'Rows':r.get('table_rows'),'Publication shared rows':r.get('publication_comparison',{}).get('shared_rows')} for r in EXP_RECORDS])")
    for record in sorted(records,key=lambda r:r['study_id']):
        sid=record['study_id'];spec=read_json(release['root']/'private'/sid/'spec.json');review=review_map[sid]
        code_prefix=f"exp_record=EXP_BY_STUDY[{sid!r}]\nexp_paper=read_table(EXP_RELEASE/'private'/{sid!r}/'publication.tsv')\n"
        data_url=spec.get('data_url') or f'https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={sid}'
        md(f"<a id=\"new-{sid.lower()}\"></a>\n\n## {sid}: {spec['title']}\n\n[Original publication]({spec['paper_url']}) · [Public data]({data_url})\n\n"
           f"- **Requested comparison:** {spec['condition_b']} against {spec['condition_a']}. Positive effects mean higher expression in {spec['condition_b']}.\n"
           f"- **Published effect:** {spec['publication_effect_type']}\n"
           f"- **First agent output:** {record['status']}; check that the R program produced the table: {record['checks'].get('executed_table',False)}. "
           f"The agent chose `{(record.get('analysis') or {}).get('design','not reported')}`.\n\n"
           +first_run_text(record,review))
        code(code_prefix+f"show_saved_episode(exp_record,EXP_RELEASE)\nrows_table(list(csv.DictReader((EXP_RELEASE/'cases'/{sid!r}/'specific_covariate/input/samples.tsv').open(),delimiter='\\t')))")
        if 'publication_comparison' not in record:
            md('The first run did not provide a usable numerical comparison. Its saved failure remains part of this ten-study assignment.\n\n'+review['interpretation_markdown']);continue
        comparison=record['publication_comparison'];effect=comparison['log2_fold_change'];n=effect['original']['n']
        direction_percentage=f"{effect['same_direction']/n:.1%}" if n else 'not assessed: no paired effect values'
        md(f"### Numerical comparison of the first analysis\n\n**Experiment design:** We compare the full original publication table ({comparison['first_rows']:,} rows) with the first agent table ({comparison['second_rows']:,} rows). "
           f"There are {comparison['shared_rows']:,} shared feature IDs, {comparison['first_only_rows']:,} publication-only IDs and {comparison['second_only_rows']:,} agent-only IDs. "
           'Each point below is one gene with both values available. The p-value panels use −log10 so that differences between small p-values remain visible. Zero and missing values are excluded from those two panels and counted in the coverage table.')
        coverage=record.get('source_coverage')
        if coverage:
            md(f"**Source coverage before the agent ran:** {coverage['publication_rows_with_counts']:,} publication IDs occur in the supplied count matrix; {coverage['publication_rows_without_counts']:,} do not. "
               f"Among publication IDs that do have counts, {coverage['publication_rows_with_counts_missing_from_agent']:,} are missing from the final agent table. "
               'These are different sources of missing coverage. The source audit below distinguishes absent count data from unresolved identifier mappings.')
            code("rows_table([exp_record['source_coverage']])")
        code("exp_agent=read_table(exp_record['table_path'])\nexp_comparison=exp_record['publication_comparison']\n"+inspect.getsource(numerical_scatter)+f"\nexp_fig=numerical_scatter(exp_paper,exp_agent,{sid!r})\nexp_fig.savefig(EXP_FIGURES/{(sid+'-numerical.pdf')!r},bbox_inches='tight')\nexp_fig.savefig(EXP_FIGURES/{(sid+'-numerical.png')!r},dpi=180,bbox_inches='tight')\ndisplay_figure(exp_fig)\nplt.close(exp_fig)")
        md(f"**How to read this figure:**\n\n- **x-axis:** the original publication's gene-level value.\n- **y-axis:** the agent's value for the same gene.\n"
           '- **Dashed line:** equal numerical values. Distance from this line shows a difference; a high correlation alone does not mean equality.\n'
           '- **Left panel:** signed log2 fold change. The upper-right and lower-left regions have matching effect directions.\n'
           '- **Middle and right panels:** raw and adjusted p-values on the −log10 scale. A higher position means a smaller p-value.\n'
           f"- **Observed direction agreement:** {effect['same_direction']:,}/{n:,} comparable genes ({direction_percentage}).\n\n"
           'The table below reports MSE, Pearson r and Spearman rho on the original scale and, for positive p-values, the −log10 scale. MSE is the average squared difference; zero means the compared values are identical and smaller values mean closer numbers. Pearson r measures whether the values rise and fall together linearly. Spearman rho measures whether the genes have the same ranking. Neither correlation proves equal numbers. The exact-match column counts identical exported numerical values, without rounding them first.')
        code("metric_rows(exp_comparison)\ncoverage_rows(exp_paper,exp_agent,exp_comparison)\ntolerance_rows(exp_comparison)")
        md('**Significant-gene subset:** The next table repeats the numerical comparison only among genes called significant from the publication table using our shared rule: adjusted p < 0.05 and |log2 fold change| ≥ 1. This subset does not replace the full-table comparison above. If the paper reports stabilized effects, the same numeric cutoff is applied to that reported estimator and is not described as an unshrunk estimate.')
        code("metric_rows(exp_record['publication_standard_DEG_comparison'])\nif 'publication_DEG_comparison' in exp_record:\n    display(Markdown('Using the original author labels:' if 'publication_original_labels' in exp_record else 'Applying the publication’s documented numerical rule to its deposited table:'))\n    metric_rows(exp_record['publication_DEG_comparison'])")
        rule=comparison['standard_rule']
        md('### Do the numerical differences change the DEG list?\n\n**Experiment design:** Apply adjusted p < 0.05 and absolute log2 fold change ≥ 1 to both saved tables. Keep the publication values as reported. Count genes called by both tables and genes called by only one table. Genes missing the required values remain unassessed; missingness is not evidence of no effect.')
        code(inspect.getsource(decision_plot)+f"\nexp_fig=decision_plot(exp_paper,exp_agent,{sid!r})\nexp_fig.savefig(EXP_FIGURES/{(sid+'-decisions.pdf')!r},bbox_inches='tight')\nexp_fig.savefig(EXP_FIGURES/{(sid+'-decisions.png')!r},dpi=180,bbox_inches='tight')\ndisplay_figure(exp_fig)\nplt.close(exp_fig)")
        md(f"**How to read this figure:**\n\n- **x-axis:** number of genes.\n- **y-axis:** which table calls the gene differentially expressed using the shared rule.\n"
           f"- **Observed result:** the publication table calls {rule['first_DEGs']:,} genes, the agent calls {rule['second_DEGs']:,}, and {rule['overlap']:,} appear in both lists.\n"
           f"- **Missingness:** {rule['first_positive_unassessed_in_second']:,} publication calls cannot be assessed in the agent table; {rule['second_positive_unassessed_in_first']:,} agent calls cannot be assessed in the publication table. These are included in the corresponding one-table category, not treated as demonstrated null effects.\n\n"
           +(f"The publication's documented original rule is `{record['publication_rule']}`. Its comparison with the agent's standard rule is shown below." if record['publication_rule'] else
             ("The original numerical threshold is undocumented, but the source supplies explicit Up/Down/Not Signif labels. The table below compares those original author calls directly with the agent's standard-rule calls; no threshold is invented." if 'publication_original_labels' in record else
              "The original paper's DEG decision threshold could not be established from the available source. We do not substitute our rule and call it the paper's original conclusion.")))
        code("rows_table([exp_record['publication_original_rule']])")
        md('### Independent investigation of the difference\n\n'+review.get('reader_summary_markdown',review['interpretation_markdown']))
        if review.get('reader_summary_markdown'):
            md('<details><summary>Open the complete investigation, including residual differences</summary>\n\n'+review['interpretation_markdown']+'\n\n</details>')
        for diagnostic in review.get('diagnostics',[]):
            md('**Review evidence:** '+diagnostic['description']+' Publication-informed calculations remain separate from the first blind agent output. '
               f"[Open the complete table](../{diagnostic['table_path']}).")
            code(f"from publication_expansion.notebook import show_review_diagnostic\nshow_review_diagnostic(EXP_ROOT/{diagnostic['table_path']!r},exp_paper)")
        md('**Evidence:** '+review['evidence_markdown'])
    md('## What this extension measures\n\nThese ten studies test whether one strongly instructed agent can execute a justified DESeq2 analysis and how its numbers compare with complete published tables. '
       'Differences caused by documented filtering, coefficient estimation or unavailable covariates are reported separately from agent mistakes. '
       'The first agent outputs remain visible even when a later publication-informed calculation reproduces the paper more closely. The earlier multi-model and repeated-run evidence remains in the preceding sections and Notebook01.')
    if execute:
        NotebookClient(nb,timeout=600,kernel_name='python3',resources={'metadata':{'path':str(ROOT/'notebooks')}}).execute()
        errors=[o for c in nb.cells if c.cell_type=='code' for o in c.outputs if o.output_type=='error']
        if errors:raise ValueError('Notebook execution errors')
    preface='# Publication comparisons: original cohort and ten-study expansion\n\n'
    preface+='This notebook contains two completed experiments. **The original cohort** below compares 90 saved analyses across three studies, six model/effort settings and five repeats. '
    preface+='**The new extension**, headed “Ten additional publications,” adds ten distinct studies, each analyzed once by Opus 5.5 xhigh with the specific-plus-covariate request. '
    preface+='The original sections and outputs are retained. The two cohorts answer different questions and their denominators are kept separate.\n\n'
    preface+='For the new studies, each section shows the input and prompt, first agent output, numerical comparison with the publication, and independent investigation of differences.'
    preface+='\n\n[Go to the ten-study extension](#publication-expansion)\n\n'+ '\n'.join(f'- [{r["study_id"]}](#new-{r["study_id"].lower()})' for r in sorted(records,key=lambda r:r['study_id']))
    merged=merge_extension(original,nb,preface);nbf.validate(merged);nbf.write(merged,notebook_path)
    receipt=dict(notebook_sha256=sha256_file(notebook_path),before_sha256=old_hash,cells=len(merged.cells),
        new_cells=len(nb.cells)+1,executed=execute,identities=sorted(expected),assessment_manifest_sha256=sha256_file(assessment/'manifest.json'),
        independent_review_sha256=sha256_file(reviews_path))
    output=ROOT/'build/publication-expansion-notebook.json';output.write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt
