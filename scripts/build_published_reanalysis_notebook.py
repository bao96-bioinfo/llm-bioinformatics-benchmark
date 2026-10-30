#!/usr/bin/env python3
"""Build a portable, paper-by-paper numerical reanalysis evidence notebook."""
import argparse,csv,hashlib,inspect,json,re,shutil,sys,textwrap
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient
from manuscript_intuitive_intros import INTROS
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from analysis.reanalysis.GSE96566.mapping import resolve_query_ids
STUDIES=['GSE103001','GSE190384','GSE200616','GSE239853','GSE184233','GSE271603','GSE322686','GSE218522','GSE254695','GSE96566','GSE194273','GSE305898','GSE240483']
READ=lambda p:json.loads(Path(p).read_text())
SHA=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def readable_prose(text):
    # Presentation-only spacing; stable gene IDs, code and numbers are unchanged.
    words='all|All|the|same|full|source|published|within|retains|removes|reconstructs|recovers|from|to|with|versus|than|and|for|of|among|these|in|at|over|under|gives|only|by|share|differ|exactly|version|historical|modern|Figure|Table|across|about|keep|using|first|fixed|remaining|original|tested|selected|matched|input|gene|sample|cohort|condition|finite|reported|independent|separate|total|BH'
    parts=re.split(r'(`[^`]*`)',text)
    for i in range(0,len(parts),2):
        parts[i]=re.sub(r'\b('+words+r')(?=\d)',r'\1 ',parts[i])
        parts[i]=re.sub(r',(?=[A-Za-z])',', ',parts[i])
        parts[i]=re.sub(r'\b(log2FC|LFC|q)(?=[+\-]?\d)',r'\1 = ',parts[i])
    return ''.join(parts)

def compact_table(path,n=8):
    if not path.exists():return []
    with path.open() as f:
        reader=csv.DictReader(f,delimiter='\t');return [dict(r) for i,r in zip(range(n),reader)]

def collect():
    output=ROOT/'docs/research/manuscript-reanalysis/figures';output.mkdir(parents=True,exist_ok=True)
    audits=READ(ROOT/'registry/full-results-audit-003.json')['runs'];bundle=[]
    for sid in STUDIES:
        p=ROOT/'registry/manuscript_reanalysis'/f'{sid}.json';d=READ(p);s=READ(ROOT/d['source_dossier']);n=d['notebook_summary'];case=ROOT/'data/capability/release-001/cases'/sid/'ordinary'
        figures=[]
        for key in ('figure','additional_figure'):
            if n.get(key):
                source=ROOT/n[key];target=output/(sid+('_additional' if key=='additional_figure' else '')+'.png');shutil.copyfile(source,target)
                figures.append(dict(path=str(target.relative_to(ROOT)),source_path=n[key],sha256=SHA(source)))
        code_evidence=[]
        for name in s.get('code',{}).get('local_paths',[]):
            source=ROOT/name
            if source.is_file() and source.suffix.lower() in {'.r','.py','.php','.wdl','.md'}:
                text=source.read_text(errors='replace');interesting=[(i,l) for i,l in enumerate(text.splitlines(),1) if re.search(r'glm|DESeq|eBayes|filter|FDR|p\.adjust|CPM|cpm|model\.matrix|contrast|log2|BH|round|design',l)]
                excerpt='\n'.join(f'{i}: {l}' for i,l in interesting[:55]) or text[:2000]
                code_evidence.append(dict(path=name,sha256=SHA(source),excerpt=excerpt))
        diagnostic_scripts=[]
        for e in d['experiments']:
            for name in str(e.get('script','')).split(';'):
                source=ROOT/name.strip()
                if source.is_file() and name.strip() not in [x['path'] for x in diagnostic_scripts]:diagnostic_scripts.append(dict(path=name.strip(),sha256=SHA(source),code=source.read_text()))
        rows=[r for r in audits if r['study_id']==sid];assert len(rows)==60
        example=next(r for r in rows if (r['config_id'],r['condition_id'],r['repeat'])==('sol-low','ordinary',1));a=READ(ROOT/example['local_audit_path']);task=Path(a['run_path'])/'task';result=READ(Path(a['run_path'])/'result.json')
        original=READ(case/'case.json')
        bundle.append(dict(study_id=sid,dossier_path=str(p.relative_to(ROOT)),dossier_sha256=SHA(p),dossier=d,source=s,
            figures=figures,source_code_evidence=code_evidence,diagnostic_scripts=diagnostic_scripts,
            task_samples=compact_table(case/'input/samples.tsv',100),task_count_preview=compact_table(case/'input/counts.tsv',4),
            reference_contract=original['reference_validation']['contract'],example=dict(episode_id=example['episode_id'],config_id='sol-low',condition_id='ordinary',repeat=1,
                prompt=(case/'prompt.txt').read_text(),code=(task/a['code_path']).read_text(),report=result['report'],result_preview=compact_table(task/a['full_results_path']),code_path=str((task/a['code_path']).relative_to(ROOT)),result_path=str((task/a['full_results_path']).relative_to(ROOT)),result_sha256=SHA(task/a['full_results_path'])),
            frozen_run_summaries=rows))
    snapshot=dict(schema_version=1,scope='Post hoc investigator reconstructions and all780 saved agent outcomes; not autonomous model reproduction of entire papers.',n_studies=13,n_saved_agents=780,studies=bundle)
    (ROOT/'registry/published-reanalysis-notebook-001.json').write_text(json.dumps(snapshot,indent=2,allow_nan=False)+'\n')
    return snapshot


def build(snapshot):
    cells=[]
    def md(s):cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(s).strip()))
    def code(s):cells.append(nbf.v4.new_code_cell(textwrap.dedent(s).strip(),metadata={'jupyter':{'source_hidden':True}}))
    md('''
    # Published-manuscript DEG reanalysis: what the agents recover, and why results differ

    We use 13 published studies to examine an agentic-AI question: **can an agent carry out useful differential-expression analysis, and can its apparent agreements and disagreements be explained by the evidence?** The biological systems provide varied tests of analysis capability. This notebook is organized around the papers so that every conclusion can be traced from original data and methods to the saved agent results and a targeted numerical investigation.

    There are 60 saved analyses per study: GPT-6.1 Sol and Claude Opus 5.5, each at low, medium and xhigh effort, × two prompt types × five repetitions, for 780 in total. The agent runtime supplies DESeq2 and the same restricted file/action protocol to every configuration. Twelve new studies form the main evaluation; Wenric is a separate development example. The [reliability notebook](agentic_de_format_recovery.executed.ipynb) evaluates execution, reporting, specified-workflow agreement and ordinary-request stability. Here we compare those outputs with the papers.

    **Keep three kinds of analysis separate.** The original authors generated the published results. The evaluated agents received staged counts, sample metadata and either an ordinary or a specified DE request; they did not receive the paper's DEG answers. After saving all agent outcomes, we performed the diagnostic reconstructions in this notebook to explain differences. These diagnostic fits are investigator work, not additional measured achievements by the evaluated agents. No new model responses or replacement scores are introduced.

    The reconstructions produce positive conclusions, not just possible explanations: full published tables or lists can be recovered in several studies; feature filters, cohorts, multiple-testing families and effect definitions explain many differences; some source descriptions disagree with their numerical tables; and two input defects limit the benchmark itself. Every paper section states what was tested, what changed, the numerical consequence and the appropriate attribution.
    ''')
    md('''
    ## How to read the comparisons

    We first align the samples, gene identifiers and contrast direction. We then distinguish the **effect estimate** (log2 fold change), **raw p-value** (evidence for the specified null), **adjusted p-value** (which also depends on the tested family), and the **rule for calling a gene DE**. A negative effect can agree with a paper even when our extra |log2FC| ≥ 1 rule labels it “not supported.” That label means it failed this reporting rule; it does not mean no change occurred.

    A full tested-gene table permits a genome-wide comparison. A selected DEG list can show recovery of published positives, but cannot establish specificity among all omitted genes. We retain unmatched identifiers and unassessed results in the denominators. A named gene in a figure supplies a narrower claim than a complete DEG table. Different contrasts—for example doxorubicin versus early passage and late versus early passage—are never treated as the same experiment.

    We use controlled fits to locate causes: hold data, contrast and other settings fixed, change one factor, and compare the result. A procedure inferred from numerical agreement is labeled a reconstruction; execution of a retrieved author script is labeled separately. Publication-derived gene families and threshold searches are marked as conditional or post hoc. Numerical tolerance and maximum residuals accompany reproduction claims.

    The displayed figures and compact evidence are included with the repository. Running this notebook replays saved evidence and makes no model calls. Each paper includes the exact scripts and reproduction commands for the computational work; those commands require the locally staged datasets and the recorded R images. They are not run automatically when you open the notebook.
    ''')
    code('''
    import json,html
    from pathlib import Path
    from IPython.display import display,HTML,Markdown,Image
    ROOT=next(p for p in (Path.cwd(),*Path.cwd().parents) if (p/'registry/published-reanalysis-notebook-001.json').exists())
    snapshot=json.loads((ROOT/'registry/published-reanalysis-notebook-001.json').read_text())
    papers={p['study_id']:p for p in snapshot['studies']}
    assert len(papers)==13 and sum(len(p['frozen_run_summaries']) for p in papers.values())==780
    def value(x):
        if x is None:return 'Unavailable / not assessed'
        if isinstance(x,float):return f'{x:.6g}'
        if isinstance(x,(dict,list)):return json.dumps(x,ensure_ascii=False)
        return str(x)
    def table(rows):
        rows=list(rows)
        if not rows:return
        keys=list(dict.fromkeys(k for r in rows for k in r))
        header='<tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in keys)+'</tr>'
        body=''.join('<tr>'+''.join('<td>'+html.escape(value(r.get(k,'')))+'</td>' for k in keys)+'</tr>' for r in rows)
        display(HTML('<div style="max-height:520px;overflow:auto"><table>'+header+body+'</table></div>'))
    def details(title,content):
        if not isinstance(content,str):content=json.dumps(content,indent=2,ensure_ascii=False)
        display(HTML('<details><summary>'+html.escape(title)+'</summary><pre style="white-space:pre-wrap;max-height:650px;overflow:auto">'+html.escape(content)+'</pre></details>'))
    def ranges(obj,prefix=''):
        rows=[]
        if isinstance(obj,dict):
            if all(k in obj for k in ['min','max']):return [{'Metric':prefix,'Minimum':obj['min'],'Median':obj.get('median'),'Maximum':obj['max'],'N':obj.get('n')}]
            for k,v in obj.items():rows+=ranges(v,(prefix+' / '+k).strip(' /'))
        return rows
    table([{'Paper':p['study_id'],'Setting':p['dossier']['notebook_summary']['source_question'],'Evidence outcome':p['dossier']['notebook_summary']['comparison_status']} for p in papers.values()])
    ''')
    toc='\n'.join(f'{i}. [{p["study_id"]} — {p["dossier"]["notebook_summary"]["title"]}](#paper-{p["study_id"].lower()})' for i,p in enumerate(snapshot['studies'],1))
    md('## Papers\n\n'+toc)
    for i,p in enumerate(snapshot['studies'],1):
        sid=p['study_id'];d=p['dossier'];n=d['notebook_summary'];text=(ROOT/'docs/research/manuscript-reanalysis'/f'{sid}.md').read_text()
        text='\n'.join(text.splitlines()[1:]).strip()
        # This notebook supplies its own figure/reproduction cells; avoid duplicate images.
        text=re.sub(r'^!\[[^\]]*\]\([^\n]+\)\s*$', '',text,flags=re.M)
        text=readable_prose(re.sub(r'^## ', '### ',text,flags=re.M).replace('](../../../','](../'))
        md(f'<a id="paper-{sid.lower()}"></a>\n\n## Paper {i} — {sid}: {n["title"]}\n\n'+INTROS[sid]+'\n\n'+text)
        code(f'''
        paper=papers[{sid!r}]
        dossier=paper['dossier']
        print({sid!r},'— original sources, data and statistical specifications')
        table([{{'Original-method item':k.replace('_',' '),'Reported specification':v}} for k,v in paper['source'].get('original_method',{{}}).items()])
        details('Benchmark statistical specification',paper['reference_contract'])
        details('Data checks: original deposits, staged inputs, identifiers and coverage',dossier['data_checks'])
        details('Selected-task sample metadata (not necessarily the full original fitting cohort)',paper['task_samples'])
        details('Selected-task count matrix preview',paper['task_count_preview'])
        details('Original source-code search and what the retrieved code actually covers',{{'original_audit':paper['source'].get('code'),'new_inspection':dossier['code_inspection']}})
        for evidence in paper['source_code_evidence']:
            details('Retrieved source-code excerpt — '+evidence['path'],evidence)
        ''')
        md(f'''### Follow one saved agent analysis in {sid}

        We inspect the first ordinary-request GPT-6.1 Sol low-effort repetition as a deterministic example. This is selected by its position, not by its score. The exact prompt, actual code, result-table preview and final answer are below. The quantitative comparisons elsewhere in this section include **all 60 outputs**, rather than selecting this one as representative of performance.''')
        code(f'''
        example=papers[{sid!r}]['example']
        print('Saved example:',example['episode_id'],'|',example['config_id'],'| ordinary | repeat 1')
        details('Exact prompt given to the evaluated agent',example['prompt'])
        details('Actual agent-written analysis code',example['code'])
        table(example['result_preview'])
        details('Actual final agent answer',example['report'])
        print('Complete result table:',example['result_path'])
        print('SHA256:',example['result_sha256'])
        ''')
        md('''### Controlled reconstructions and numerical results

        We now examine the investigator's diagnostic fits. The “held fixed” and “changed” columns explain what each comparison can establish. The expandable records contain numerical results, script paths, inputs, outputs and the computation environment. These are separate from the saved agent example above.''')
        code(f'''
        dossier=papers[{sid!r}]['dossier']
        table([{{'Experiment':e['id'],'Question':e['hypothesis'],'Held fixed':e['fixed_factors'],'Changed':e['changed_factors'],'Script':e['script']}} for e in dossier['experiments']])
        for e in dossier['experiments']:details(e['id']+' — computed evidence',e)
        table([{{'Quantity':k.replace('_',' '),'Observed value':v}} for k,v in dossier['notebook_summary']['key_numbers'].items() if not isinstance(v,(dict,list))])
        for script in papers[{sid!r}]['diagnostic_scripts']:
            details('Executed diagnostic source — '+script['path'],script['code'])
        ''')
        guide=n.get('figure_reading_guide',n.get('plot_reading_guide',[]))
        if isinstance(guide,dict):guide=[f'{k}: {v}' for k,v in guide.items()]
        md('### Read the figure\n\n'+'\n\n'.join(readable_prose(g) for g in guide)+'\n\nEach panel addresses its stated comparison. Original-source values, investigator reconstructions and actual agent values are labeled separately; an image recreated from deposited data is not automatically an exact reproduction of the original figure.')
        code(f'''
        for figure in papers[{sid!r}]['figures']:
            display(Image(filename=str(ROOT/figure['path'])))
            print('Original generated artifact:',figure['source_path'],'| SHA256:',figure['sha256'])
        ''')
        md('''### What do all 60 agent outputs show?

        The following comparison retains the 30 ordinary and 30 specified-workflow runs. Where the original source supplies only a selected list or named claims, the scope is stated explicitly. Minimum–maximum ranges describe the saved runs; they are not confidence intervals. A comparison against a reconstructed method is labeled as such, rather than treated as an original published table.''')
        code(f'''
        comparison=papers[{sid!r}]['dossier']['agent_comparison']
        comparison_ranges=ranges(comparison)
        if comparison_ranges:table(comparison_ranges)
        details('All-60 agent comparison, denominators and remaining unavailable results',comparison)
        conclusions=papers[{sid!r}]['dossier']['conclusions']
        table([{{'Conclusion':c.get('finding',''),'Numerical evidence':c.get('evidence',''),'Implication':c.get('implication','')}} if isinstance(c,dict) else {{'Conclusion':c}} for c in conclusions])
        ''')
        if sid == 'GSE96566':
            md('''### Inspect a gene from the original table through the actual agents and controlled fits

            Change `GENE_TO_INSPECT` below, then rerun this cell. Start with **Adam32** for the twofold boundary, **Star** for the dispersion/test difference, **Tox3** for a boundary crossing in the opposite direction, **Nppb** or **Ctgf** for missing input coverage, and **Acta1** for an expressed chromosome-8 marker. A plain XLOC identifier always means the canonical deposited ID. Prefix an original table identifier with `source:` (for example `source:XLOC_022902` for published Nppb). These identifiers must remain separate because their numbering changed. The source rows include their original Excel row number. Agent ranges summarize the saved runs; the fit table contains the separate investigator reconstructions.

            The source workbook is included unchanged alongside complete mapping and numerical tables. A blank raw P field means the authors did not supply raw P in this workbook. Explicit `inf`/`-inf` effects mean a zero denominator/numerator; they are not zero effects. Six negative infinities came from the authors' `=-Inf` spreadsheet cells, checked against the group means. Source membership and absent input coverage remain visible.''')
            code(inspect.getsource(resolve_query_ids)+'\n'+textwrap.dedent('''
            import csv
            GENE_TO_INSPECT = 'Star'
            dossier=papers['GSE96566']['dossier']
            assets={Path(a['path']).name:a for a in dossier['provenance']['portable_tables']}
            def read_source_tsv(name):
                with (ROOT/assets[name]['path']).open() as stream:
                    return list(csv.DictReader(stream,delimiter='\t'))
            source_rows=read_source_tsv('GSE96566-published-table.tsv')
            fit_rows=read_source_tsv('GSE96566-diagnostic-gene-results.tsv')
            selected_ids=resolve_query_ids(GENE_TO_INSPECT,source_rows,fit_rows)
            selected_source=[r for r in source_rows if r['feature_id'] in selected_ids]
            selected_fits=[r for r in fit_rows if r['feature_id'] in selected_ids]
            print('Original published values, with Excel source row:')
            table([{k:r.get(k) for k in ['gene','feature_id','published_id','chromosome','excel_row','log2_fold_change','adjusted_p_value','mean_vehicle','mean_jq1']} for r in selected_source])
            print('Actual agents: summaries over 30 ordinary and 30 specified runs:')
            selected_agents=[r for r in dossier['agent_comparison']['gene_summary'] if r['feature_id'] in selected_ids]
            table(selected_agents)
            if selected_source and not selected_agents:
                print('This source gene has no assessable chromosome-8 result in the staged-input evaluation. Its missing result is not a negative DE call.')
            print('Investigator diagnostic fits (separate from evaluated agents):')
            table([{k:r.get(k) for k in ['fit','gene','feature_id','log2_fold_change','p_value','adjusted_p_value','dispersion','dispersion_vehicle']} for r in selected_fits])
            disagreements=[]
            for run in dossier['agent_comparison']['all60']:
                for item in run['additional_DEGs']+run['missed_assessable_published_DEGs']:
                    if item['feature_id'] in selected_ids:
                        disagreements.append({'Episode':run['episode_id'],'Model/effort':run['config_id'],'Request':run['condition_id'],**item})
            details('Every saved-case DEG disagreement involving this selected gene',disagreements)
            details('Exact spreadsheet cells and checked interpretation of negative infinity',dossier['data_checks']['table_s2']['restored_negative_infinity_cells'])
            print('All 12 controlled fits compared with the source chromosome-8 table:')
            table(dossier['notebook_summary']['fit_comparison_table'])
            '''))
        md('### Meaning for the agentic-AI result\n\n'+n['author_facing_takeaway'])
        code(f'''
        dossier=papers[{sid!r}]['dossier']
        commands=dossier['notebook_summary'].get('reproduction_commands',[])
        reproduction=dossier.get('reproduction',{{}})
        if commands:details('Reproduction commands from ai4de (explicit opt-in; not executed on notebook opening)','\\n'.join(commands))
        if reproduction:details('Reproduction script, environment setup and scope',reproduction)
        details('Evidence provenance and recorded hashes',dossier['provenance'])
        details('Precisely identified source inputs still needed for any stronger claim',dossier['remaining_inputs'])
        ''')
    md('''
    ## Build the manuscript result around demonstrated agent capability

    The central result is that agents can execute complete DE workflows and produce interpretable results across varied biological settings, with clear gains in numerical reproducibility when analytical choices are specified. The publication reanalyses show why exact reference matching is only one component of that capability.

    **Recovering published results can require recovering the analytical question.** The full GSE218522 and GSE322686 tables are numerically reproduced when the original larger fitting cohorts and inferred count families are restored. GSE194273's actual paired author procedure recovers all 162 published DEGs conditional on its tested family. These examples show that a valid selected-comparison agent fit can differ from a published joint-cohort or different-engine fit without either calculation being a mistake.

    **Ordinary-request flexibility can recover relevant biology outside the reference family.** In GSE271603, 23 of 30 ordinary agents retain and support Il17f and Csf2, which all 30 specified-workflow runs leave unassessed because of the frozen filter. In GSE254695, ordinary models differ in a batch term supported by one cross-batch donor, and some agents save the sensitivity analyses needed to explain that choice. These examples complement exact agreement with assessments of analytical judgment, coverage and reporting.

    **Apparent disagreements can reveal source-method and source-reporting problems.** In GSE200616, pairwise Wald tests, a pooled 36,381-test BH family and stricter cutoffs recover the complete 1,320-gene source list, exposing differences from its stated recipe. In GSE239853, the published uncertainty closely follows patient removal followed by unpaired testing, while properly accounting for pairing changes the uncertainty substantially; the exact author-code attribution remains an inference. In GSE305898, a four-condition omnibus test with shrinkage closely explains a table described more generally as pairwise Wald output. Those distinctions matter when interpreting what a published p-value tests.

    **Data provenance must be evaluated alongside model behavior.** GSE240483 reveals reversed raw/normalized deposit naming and a real benchmark input-staging error; correcting the input preserves the Nppa decision while modestly changing DEG calls. GSE96566's processed matrix cannot assess the named non-chromosome-8 genes. These are concrete limitations of benchmark admission and input preparation. They cannot be counted as agent-created errors, and agreement with a shared reference cannot detect them.

    This evidence supports claims about executed analysis, reproducibility under guidance, coherent ordinary-request alternatives, faithful reporting and the need for source checks. It does not measure autonomous discovery of these diagnostic explanations by the original evaluated agents: the reconstructions were performed afterward by the project investigators. The result is an agentic-AI study with published-data demonstrations, rather than a collection of new disease-specific biological claims.
    ''')
    md('''
    ## Reproduction map and audit trail

    The analysis scripts are under `analysis/reanalysis/<study>/`; the machine-readable study dossiers are under `registry/manuscript_reanalysis/`; the narrative notes and portable figures are under `docs/research/manuscript-reanalysis/`. Each study records original source URLs, pinned code where available, input hashes, executed diagnostic scripts, software/runtime scope and numerical outputs. Large raw data, model transcripts and intermediate fit tables remain in the local `data/`, `runs/` and `results/` directories.

    The current runtime and historical-package compatibility images are separate from the frozen evaluation image. Historical edgeR was compiled under modern R with explicit Fortran character-length and allocation compatibility changes; this is not described as a complete historical operating-system/R environment. The notebook deliberately retains failed hypotheses, unmatched IDs, unavailable values and conditional reconstructions so that a close match is not promoted into a stronger provenance claim.
    ''')
    notebook=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'},'ai4de':{'purpose':'comprehensive per-paper numerical reanalysis supporting agent capability','model_calls':False,'investigator_reconstructions_post_hoc':True,'n_studies':13,'n_saved_agent_outcomes':780}})
    nbf.validate(notebook);return notebook

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--execute',action='store_true');args=ap.parse_args()
    snapshot=collect();nb=build(snapshot);target=ROOT/'notebooks/published_manuscript_reanalysis.ipynb';nbf.write(nb,target)
    print(f'Built {len(nb.cells)} cells for13papers and780saved agents',flush=True)
    if args.execute:
        NotebookClient(nb,timeout=600,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}}).execute();nbf.write(nb,target.with_name('published_manuscript_reanalysis.executed.ipynb'));print('Executed published manuscript notebook',flush=True)
if __name__=='__main__':main()
