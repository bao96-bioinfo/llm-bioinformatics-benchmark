import ast
import json
import gzip
from .common import Notebook, SETUP
from .paper_text import TEXT
from .paper_figure_text import FIGURES, ADDITIONAL_FINDINGS
from .paper_comparison import HELPERS as COMPARISON_HELPERS
from .paper_comparison_text import figure_text
from .study_summary_text import opening_summary


HELPERS=r'''
def median_value(x):
    return x.get('median') if isinstance(x,dict) else x

def agent_summary(paper):
    sid=paper['study_id'];a=paper['dossier']['agent_comparison'];by=a.get('by_request')
    rows=[]
    if sid=='GSE96566':
        for group in by:
            q=group['vs_published'];chr8=group['vs_published_chr8']
            rows.append({'Request':REQUESTS[group['condition_id']],'Analyses':group['n_runs'],
              'Published DEGs recovered in every run':int(q['published_DE_recovered']['min']),
              'Published DEGs assessable in every run':int(q['published_DE_recovered']['min']+q['published_DE_assessed_but_not_called']['min']),
              'Published DEGs unavailable in every run':int(q['published_DE_unassessed']['min']),
              'Median DEG-list overlap within chromosome 8':percent(chr8['union_DEG_overlap']['median'])})
    elif isinstance(by,list):
        for group in by:
            published='vs_published' in group
            v=group.get('vs_published',group.get('vs_diagnostic',{}))
            rows.append({'Request':REQUESTS[group['condition_id']],'Analyses':group['n_runs'],
              'Compared with':'Published selected gene table' if sid=='GSE254695' else ('Published complete table' if published else 'Our reconstruction of the reported method'),
              'Median shared-gene direction agreement':percent(v.get('median_lfc_sign_agreement')),
              'Median DEG-list overlap under the common rule':percent(v.get('median_q005_abs_lfc1_jaccard_union'))})
    elif isinstance(by,dict):
        for condition,group in by.items():
            row={'Request':REQUESTS[condition],'Analyses':group['n']}
            if sid=='GSE103001':
                row.update({'Median shared genes':median_value(group['shared_source_genes']),
                  'Median same direction as published average ratios':percent(median_value(group['arithmetic_ratio_vs_fitted_direction_agreement'])),
                  'Median same direction as average log ratios':percent(median_value(group['mean_log_ratio_vs_fitted_direction_agreement']))})
            else:
                row.update({'Median genes with comparable effects':median_value(group['finite_log2_fold_change_pairs']),
                  'Median same-direction percentage':percent(median_value(group['effect_sign_agreement'])),
                  'Median published q<0.05 genes recovered at q<0.05':median_value(group['q05_intersection']),
                  'Published q<0.05 genes in this comparison':median_value(group['q05_b_all_reported_genes'])})
            rows.append(row)
    elif sid=='GSE190384':
        for gene in ['TFF1','TFF3','PGR','PDZK1','GREB1','ESR1']:
            records=[r for r in a['by_request_gene'] if r['gene']==gene]
            rows.append({'Gene':gene+(' (additional context)' if gene=='ESR1' else ''),
                'Analyses estimating a decrease':f"{sum(r['negative_effects'] for r in records)}/60",
                'Analyses passing the task DEG rule':f"{sum(r['task_rule_down'] for r in records)}/60"})
    elif sid=='GSE305898':
        rows=[{'Request':REQUESTS[c],'Analyses estimating increased CD44':'30/30',
               'Analyses passing the task DEG rule':f"{a[key]}/30"}
              for c,key in [('ordinary','ordinary_passes'),('specific','specific_passes')]]
    elif sid=='GSE194273':
        rows=[{'Comparison':'All 60 saved agents, Cebpb','Direction':'Decreased in all 60',
               'Adjusted p < 0.05':'All 60','At least twofold change':'None of the 60',
               'Observed log2-effect range':' to '.join(value(v) for v in a['Cebpb_lfc_range'])}]
    elif sid=='GSE240483':
        rows=[{'Comparison':'Original versus corrected input for all 60 workflows',
               'Nppa direction':'Decreased in every original and corrected result',
               'Nppa at least twofold':'No original or corrected result',
               'Observed DEG-list overlap range':' to '.join(percent(v) for v in a['range_DE_jaccard_union'])}]
    return rows

def evidence_boxes(paper):
    sid=paper['study_id'];d=paper['dossier'];example=paper['example']
    details('Exact requests, supplied samples and example input rows',
        {'general_request':saved['prompts'][sid]['ordinary'],'detailed_instructions':saved['prompts'][sid]['specific'],
         'samples':paper['task_samples'],'count_table_preview':paper['task_count_preview'],
         'our_predefined_statistical_settings':paper['reference_contract']})
    details('One actual agent program and answer: GPT Sol, low effort, general request, repeat 1',
        {'analysis_identifier':example['episode_id'],'program':example['code'],
         'result_preview':example['result_preview'],'answer':example['report'],'full_table_path':example['result_path']})
    details('All saved agent comparisons, including unavailable values and observed ranges',d['agent_comparison'])
    details('Complete source checks, controlled comparisons and numerical findings',
        {'data_checks':d['data_checks'],'author_code_inspection':d['code_inspection'],
         'original_reported_method':paper['source'].get('original_method'),
         'retrieved_original_code':paper['source_code_evidence'],
         'investigations':d['experiments'],'findings':d['conclusions']})
    details('Programs used in our later investigations',paper['diagnostic_scripts'])
    details('Files, original sources and commands for reproducing this study',
        {'commands':d['notebook_summary'].get('reproduction_commands'),
         'reproduction':d.get('reproduction'),'provenance':d['provenance'],
         'specific_information_needed_for_stronger_claims':d['remaining_inputs']})
'''


def build(root):
    bundle=json.loads((root/'registry/published-reanalysis-notebook-001.json').read_text())
    comparisons=json.loads(gzip.decompress((root/'registry/paper-agent-comparison-001.json.gz').read_bytes()))['studies']
    sources=json.loads((root/'registry/publication-retrieval-001.json').read_text())
    records={p['study_id']:p for p in bundle['studies']}
    order=[p['study_id'] for p in bundle['studies'] if p['study_id']!='GSE103001']+['GSE103001']
    n=Notebook('How do the agents compare with published studies?')
    n.md('''
    # 2. How do the agents compare with published studies?

    The [first notebook](01_agent_analysis.ipynb) evaluates how consistently agents carry out an analysis. Here we compare their results with the studies from which the data came. We ask what agrees, what differs, and which data or analysis choices explain the differences.

    Every study has 60 saved agent analyses: two models, three reasoning settings, two kinds of request and five repetitions. A general request lets the agent choose settings; detailed instructions specify our comparison procedure. The twelve main studies appear first. Wenric, the separate development example, appears last.

    **There are three sources of results.** The original authors produced the published results. The evaluated agents analyzed prepared counts and sample descriptions without receiving the published answers. After the agent runs were complete, we performed additional calculations to explain disagreements. Those later calculations are our investigations, not work performed autonomously by the evaluated agents. Each section identifies which results its figures show.

    **Start with the opening summary in each study section.** It states the initial agent results, what we changed in our follow-up calculations, and exactly what agreed afterward. Then read the source check and figure A. The source check identifies the actual original file and available statistics. Where numerical tables exist, the figure plots the original effect size, raw p-value and adjusted p-value against the corresponding agent results in separate columns. Where only named findings exist, a comparison grid shows the published direction beside both agent groups. Every comparison is followed by **what matches, what does not match, and why**. The following figures explain the differences using our separate investigations.

    Read the experiment design before each figure and its explanation afterward. The explanation defines the axes, points, bars and number of analyses. Numerical tables give the actual comparisons and their observed ranges. Expandable boxes retain the full study account, exact prompts, actual code, all saved comparisons and reproduction commands. The figures and results are already saved. Running this notebook displays the evidence and makes no model calls.
    ''')
    n.md('''
    ## How to read “initial results” and “afterward”

    - **Initial results** means the original saved evaluation before we investigated the publications: 30 general-request runs and 30 detailed-instruction runs per study. Each group contains six model/effort settings × five repeats. These are the accepted outputs, including the formatting-only continuations explained in notebook 01; this is not a selection of repeat 1 alone.
    - **Afterward** means our separate calculations using the deposited data, methods, original tables and author code where available. We did not send these discoveries back to the evaluated agents or rerun their prompts. A better match afterward is therefore a result of our investigation, not an improvement in the original agents' measured performance.
    - **Recovered genes** means genes that pass the stated rule in both results. “135/191” means that 135 of the publication's 191 positive genes were also positive in the comparison. It does not say that there were no extra positives. A missing gene or missing adjusted value remains unrecovered, rather than being removed from that denominator.
    - **The rule is stated for each summary.** We often use the paper's adjusted-p threshold to explain its list. Figure A's whole-list comparison instead uses our common rule of adjusted p < 0.05 and at least a twofold change. Those counts can differ because they answer different questions.
    - **An identical DEG list is different from identical numbers.** Two calculations can select the same genes despite slightly different p-values. When we say numerical values match within tolerance, the permitted difference is 0.0000001 plus 0.00001 times the absolute source value; missing-value positions must also agree. Agreement on a few named genes is reported separately from agreement across the whole table.
    ''', structured=True)
    n.md('''
    ## The quantities used in the figures

    Differential expression analysis compares RNA levels between groups. A **log2 fold change** of +1 means twice as much expression in the first group, 0 means equal expression, and −1 means half as much. The order of the groups is stated for each study. Normalization adjusts for differences in the total amount measured in each sample; its sample-scaling factors are the numbers used for that adjustment.

    A **p-value** measures evidence against the statistical model's assumption of no difference. An **adjusted p-value**, also labeled **q**, accounts for testing many genes. Our task calls a gene differentially expressed when adjusted p < 0.05 and its change is at least twofold. A paper may use a different rule; each comparison below states the rule it uses. Missing statistics mean the result is unavailable, not that the gene has no effect.

    Several plots use **−log10 p** or **−log10 q** so that very small values can be displayed. An axis value of 1 corresponds to 0.1, 2 to 0.01, and 3 to 0.001. Larger plotted values therefore mean smaller p-values. In plots comparing two numerical calculations, the diagonal line marks equal values. A point near that line agrees numerically; a shared direction alone is a weaker form of agreement.

    **DEG-list overlap** is the number of genes called differentially expressed by both calculations divided by the number called differentially expressed by either. A value of 100% means identical lists. A publication that supplies only selected genes cannot establish agreement for unreported genes. We retain the comparison's coverage and unavailable rows instead of treating them as zero results. Medians summarize the middle result across runs; observed ranges are not confidence intervals.

    DESeq2, older DESeq, edgeR and limma are names of statistical software. “Paired” means the model accounts for samples from the same person or animal. A “gene list” identifies which genes were included in a calculation. Changing the included samples, gene list or adjustment can change uncertainty even when the requested group comparison stays the same.
    ''')
    n.code(SETUP+'\n'+HELPERS+'\n'+COMPARISON_HELPERS+'''
paper_figures=read(ROOT/'registry/readable-paper-figures-001.json')
assert len(paper_figures)==15
''')
    n.md('## Studies\n\n'+'\n'.join(f'{i}. [{TEXT[sid]["title"]} ({sid})](#study-{sid.lower()})' for i,sid in enumerate(order,1)))
    source_lines=['## Which original numbers are available?', '',
        'We investigated each of the 13 publications, its supplements and relevant repositories. Seven supply a numerical gene table for the requested comparison; six include raw p-values. We checked every extracted statistic against the original source file: **76,388 rows, zero extraction discrepancies**. This checks our copying of source values; it does not establish that the original computation was correct.', '',
        '| Study | Original effect | Original raw p | Original adjusted p |',
        '| --- | ---: | ---: | ---: |']
    for sid in order:
        check=sources['studies'][sid]['source_value_verification']
        a=check['available'] if check else {}
        fields=[f"{a[key]:,} genes" if check else ('Ratios only' if sid=='GSE103001' and key=='log2_fold_change' else 'Not located for this comparison') for key in ['log2_fold_change','p_value','adjusted_p_value']]
        source_lines.append(f"| [{sid}](#study-{sid.lower()}) | {' | '.join(fields)} |")
    source_lines += ['', 'The [complete retrieval report](../docs/research/original-publication-results.md) lists what was checked and any remaining access requests. Some available spreadsheets contain protein statistics, correlation p-values, or results for different groups. We keep those separate rather than assigning their numbers to the agent task.', '']
    if sources['user_access_checks']:
        source_lines += ['For GSE271603, the full [ScienceDirect attachment list](https://www.sciencedirect.com/science/article/pii/S0896841124001264) could not be opened here. Four known PDFs were retrieved and contain no numerical DEG table. If the site lists an additional numerical file, save it under `data/publication_results/GSE271603/incoming/` with its original filename and URL. A further table has not yet been verified.']
    else:
        source_lines += ['The user supplied the complete [ScienceDirect attachment list](https://www.sciencedirect.com/science/article/pii/S0896841124001264) for GSE271603: four PDFs and one microscopy video. The files were inspected and contain no numerical DEG table. That access question is resolved; no further user download is currently needed.']
    n.md('\n'.join(source_lines))
    for i,sid in enumerate(order,1):
        t=TEXT[sid];p=records[sid];source=p['source']['paper']
        n.md(f'<a id="study-{sid.lower()}"></a>\n\n## {i}. {t["title"]} — {sid}\n\n'
             f'[Original paper]({source["url"]}).', structured=True)
        n.md(opening_summary(sid), structured=True)
        receipt=sources['studies'][sid];check=receipt['source_value_verification']
        source_text=['### Original result file and available numbers', '', receipt['summary'], '']
        if check:
            source_text += [f"- **Original file:** [{check['original_path'].split('/')[-1]}]({check['source_url']}). The downloaded original is stored at `{check['original_path']}`.",
                f"- **Sheet or PDF section:** `{check['sheet_or_section']}`.",
                f"- **Original columns:** effect `{check['original_columns']['effect_column']}`; raw p `{check['original_columns']['p_column'] or 'not reported'}`; adjusted p `{check['original_columns']['q_column']}`.",
                f"- **Verification:** Every effect and available p-value in all {check['rows']:,} extracted rows matches its original source value. Missing values also match."]
        export=receipt.get('comparison_export')
        if export:
            source_text += [f"- **All original rows beside both agent groups:** [Open the gene-by-gene TSV](../{export['path']}). It contains the original effect, raw p-value and adjusted p-value, agent medians, and the number of runs contributing each value. Blank means unavailable."]
        source_text += [f"- **Full source-search record:** [Files, links, inspection results and access limits](../{receipt['receipt_path']}).", '',
            'The numerical example table after the figure has separate original-publication and agent rows. Agent entries are medians across 30 runs per request; they are not new combined tests.']
        n.md('\n'.join(source_text))
        direct=figure_text(comparisons[sid])
        n.figure('direct-'+sid, f'Figure {i}A. Original publication beside actual agent results',
                 direct['design'], f'direct_figure({sid!r})', direct['explanation'],
                 evidence=f'direct_summary_table({sid!r})', level=3)
        n.md('### Investigating the differences\n\nThe following figures show our separate follow-up calculations. '
             'They explain the comparisons above; they do not replace the evaluated agents’ results.', structured=True)
        keys=[sid]+([sid+'_additional'] if sid in ('GSE96566','GSE305898') else [])
        for j,key in enumerate(keys):
            text=FIGURES[key]
            n.figure(key, f'Figure {i}'+('C' if j else 'B')+'. Investigating the comparison', text['design'], f'''
            figure=paper_figures[{key!r}]
            path=ROOT/next(p for p in figure['paths'] if p.endswith('.png'))
            assert hashlib.sha256(path.read_bytes()).hexdigest()==figure['png_sha256']
            display(Image(filename=str(path)))
            ''', text['explanation'], level=3)
        n.md('### Results from all 60 saved agent analyses\n\n'
             'Each request type has six model/settings combinations × five repeats = 30 analyses. '
             'The table summarizes those original agent results; our later diagnostic calculations are described separately.', structured=True)
        n.code(f'''
        paper=papers[{sid!r}]
        table(agent_summary(paper))
        ''')
        n.md('### Additional findings\n\n'+ADDITIONAL_FINDINGS[sid], structured=True)
        n.code(f"details('Full study account, including the original explanation', {t['story']!r})")
        if sid=='GSE96566':
            n.md('''
            ### Inspect a particular gene

            Change `GENE_TO_INSPECT` below and run the cell. Adam32 illustrates the twofold boundary, Star the statistical-method difference, and Nppb or Ctgf the missing input coverage. The tables show the published values, the agent estimates and our separate diagnostic calculations. A plain XLOC identifier refers to the deposited count table. Prefix an identifier from the publication with `source:` because its numbering is different.
            ''')
            source_code=(root/'analysis/reanalysis/GSE96566/mapping.py').read_text()
            function=next(x for x in ast.parse(source_code).body if isinstance(x,ast.FunctionDef) and x.name=='resolve_query_ids')
            n.code(ast.get_source_segment(source_code,function)+r'''

GENE_TO_INSPECT = 'Star'
dossier=papers['GSE96566']['dossier']
def source_rows(name):
    with (ROOT/'registry/manuscript_reanalysis'/name).open() as stream:
        return list(csv.DictReader(stream,delimiter='\t'))
published=source_rows('GSE96566-published-table.tsv')
fits=source_rows('GSE96566-diagnostic-gene-results.tsv')
ids=resolve_query_ids(GENE_TO_INSPECT,published,fits)
selected=[r for r in published if r['feature_id'] in ids]
table([{'Gene':r['gene'],'Chromosome':r['chromosome'],'Published spreadsheet row':r['excel_row'],
        'Published log2 fold change':r['log2_fold_change'],'Published adjusted p-value':r['adjusted_p_value']} for r in selected])
agents=[r for r in dossier['agent_comparison']['gene_summary'] if r['feature_id'] in ids]
details('Saved agent estimates for this gene',agents,as_table=True)
if selected and not agents: print('This gene is unassessed in the agent comparison because usable input counts are absent.')
details('Our separate diagnostic calculations for this gene',
    [r for r in fits if r['feature_id'] in ids],as_table=True)
disagreements=[]
for r in dossier['agent_comparison']['all60']:
    for item in r['additional_DEGs']+r['missed_assessable_published_DEGs']:
        if item['feature_id'] in ids:disagreements.append({'Analysis':r['episode_id'],'Request':REQUESTS[r['condition_id']],**item})
details('Every saved-case disagreement involving this gene',disagreements,as_table=True)
details('All 12 diagnostic calculations and their numerical comparisons',dossier['notebook_summary']['fit_comparison_table'],as_table=True)
''',visible=True)
        n.code(f'evidence_boxes(papers[{sid!r}])')
    n.md('''
    ## Inspect an individual gene in the direct comparison

    Use the cell below to look up a gene name or identifier in a published numerical table. Change `STUDY_TO_INSPECT` and `GENE_TO_INSPECT`, then run the cell. It shows the original published values, both agent groups' median values, the number of available results and how many actual analyses pass the task DEG rule.

    - Examples include GSE239853 / TRIM9, GSE200616 / Postn, GSE218522 / Myh6, GSE194273 / Cebpb, and GSE96566 / Adam32 or Star.
    - The seven studies with numerical comparisons and Wenric are supported. For studies with named findings only, use the side-by-side table in that study's section.
    - This reads the saved comparison bundle. It makes no model calls and performs no new differential-expression analysis.
    ''')
    n.code('''
    STUDY_TO_INSPECT = 'GSE239853'
    GENE_TO_INSPECT = 'TRIM9'
    gene_rows=direct_gene_rows(STUDY_TO_INSPECT, GENE_TO_INSPECT)
    print(f'{len(gene_rows)} matching published rows; showing up to 20.')
    table(gene_rows[:20])
    ''',visible=True)
    n.md('''
    ## What do these comparisons establish about the agents?

    The saved agents perform useful differential expression analyses across varied biological settings. Reproducing a particular table depends on more than executing a program correctly: the included samples, gene filters, statistical model and reporting thresholds must also match. Our later calculations show concrete reasons for the differences instead of treating every mismatch as an agent error.

    The evidence includes several distinct outcomes. Agents recover named directions even when our twofold rule changes the final label. General-request agents sometimes retain relevant genes excluded by our predefined filter. Using the original larger sample groups recovers published DEG lists and closely reconstructs numerical tables. In other studies, differences reveal inconsistent descriptions in the paper or problems in supplied data. These outcomes should be reported separately rather than combined into one percentage of “papers reproduced.”

    The project therefore supports an agentic-AI claim about executing analyses, consistency under guidance, scientifically interpretable alternatives and faithful reporting. It also identifies the need to check the source data and the meaning of the statistical question. The original evaluated agents did not autonomously perform all the later investigations described here.

    ## Where the full evidence is stored

    Every section's expandable records contain the exact saved prompts, agent programs and answers, original source URLs, inspected author code, our diagnostic programs, numerical comparisons and commands. Complete machine-readable study records are in `registry/manuscript_reanalysis/`. Original and diagnostic code is under `analysis/reanalysis/`. Large local data and run files remain under `data/`, `runs/` and `results/`. This notebook uses bundled summaries and figures, so reading it does not require recomputing the analyses. Previous notebook versions are preserved in [archive](archive/).
    ''')
    return n.finish()
