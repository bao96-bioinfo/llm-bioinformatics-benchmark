"""Append a reviewed robustness walkthrough while preserving Notebook 01."""
import copy
import gzip
import inspect
import json
from pathlib import Path
import shutil
import textwrap

import nbformat as nbf
from nbclient import NotebookClient

from ai4de.artifacts import safe_path, sha256_file, utc_now, write_new_json
from .release import ROOT

ROBUST_STYLES = ['ordinary', 'specific', 'specific_covariate']
ROBUST_NAMES = {'ordinary':'General', 'specific':'Specific', 'specific_covariate':'Specific + covariate'}
ROBUST_COLORS = {'ordinary':'#557AA3', 'specific':'#CF8745', 'specific_covariate':'#2A8C7B'}


def load_evidence(assessment, review):
    assessment, review = Path(assessment), Path(review)
    with gzip.open(assessment, 'rt') as stream:
        bundle = json.load(stream)
    ids = [r['episode_id'] for r in bundle['rows']]
    if len(ids) != 396 or len(set(ids)) != 396 or not bundle['counts']['all_terminal']:
        raise ValueError('Notebook requires all 396 distinct terminal identities')
    receipt = json.loads((review/'completion.json').read_text())
    if (receipt.get('status') != 'completed' or receipt.get('assessment_sha256') != sha256_file(assessment) or
        receipt.get('decisions_sha256') != sha256_file(review/'decisions.json') or
        receipt.get('source_first_sha256') != sha256_file(review/'source-first.md') or
        not (review/'source-first.md').read_text().strip()):
        raise ValueError('Independent review is not bound to this assessment')
    review_document = json.loads((review/'decisions.json').read_text())
    collection_keys = {'decisions','rows'} & set(review_document)
    if len(collection_keys) != 1:
        raise ValueError('Independent review must contain one unambiguous case collection')
    decisions = review_document[collection_keys.pop()]
    reviewed = [r['episode_id'] for r in decisions]
    if len(reviewed) != len(set(reviewed)) or set(reviewed) != set(ids):
        raise ValueError('Independent review must cover every episode exactly once')
    classifications={'no_issue','agent_error','valid_method_difference','reference_numerical_effect',
                     'terminal_failure','not_assessable','unresolved'}
    if any(r.get('classification') not in classifications or not r.get('explanation') or
           not isinstance(r.get('evidence'),list) or not r['evidence'] or
           any(not isinstance(path,str) or not path.strip() for path in r['evidence']) for r in decisions):
        raise ValueError('Review decisions need classification, explanation and source evidence')
    return bundle, decisions


def load_reviewed_evidence(assessment, review):
    """Add separately labelled, evidence-bound findings; never replace raw scores."""
    raw, decisions = load_evidence(assessment, review)
    view = copy.deepcopy(raw)
    review = Path(review)
    receipt = json.loads((review/'completion.json').read_text())
    required = {'execution-review.json', 'reviewed-control-comparisons.json',
                'covariate-validation.json', 'independent-report-checks.json',
                'controlled-matches.json', 'order-control-review.json', 'investigation.md',
                'reporting-review.json', 'covariate-review.json'}
    artifacts = receipt.get('artifacts', {})
    if not required <= set(artifacts):
        raise ValueError('Review receipt does not bind all numerical and execution evidence')
    for name, digest in artifacts.items():
        if sha256_file(safe_path(review, name)) != digest:
            raise ValueError('Independent review artifact changed: '+name)
    evidence = {name:json.loads((review/name).read_text()) for name in required if name.endswith('.json')}
    supplement = evidence['reviewed-control-comparisons.json']
    if supplement['assessment_sha256'] != sha256_file(assessment):
        raise ValueError('Reviewed numerical supplement belongs to a different assessment')
    rows = {r['episode_id']:r for r in view['rows']}
    execution = evidence['execution-review.json']
    proofs = {r['episode_id']:r for r in execution['rows']}
    additions = {r['episode_id']:r for r in supplement['rows']}
    if (len(proofs) != len(execution['rows']) or len(additions) != len(supplement['rows'])
            or set(proofs) != set(additions) or not set(proofs) <= set(rows)):
        raise ValueError('Reviewed execution and numerical identities do not agree')
    for row in rows.values():
        row['reviewed_execution_pass'] = row['valid_executed_table']
        row['reviewed_control_numerics'] = row.get('control_numerics')
        row['reviewed_reference_numerics'] = row.get('reference_numerics')
    for episode_id, addition in additions.items():
        row, proof = rows[episode_id], proofs[episode_id]
        if (row['valid_executed_table'] or not row['numeric_table_valid']
                or not row['finite_effects'] or not row['finite_raw_p']
                or row.get('control_numerics') is not None
                or row['control_episode_id'] != addition['control_episode_id']
                or not all(proof.get(k) is True for k in ['review_execution_verified',
                    'exact_single_line_reconstruction_matches_saved_analysis',
                    'successful_wrapper_receipt_contains_final_code_and_table_hashes'])):
            raise ValueError('Reviewed supplement lacks a valid, previously omitted table')
        for name, digest in addition['artifacts'].items():
            if sha256_file(safe_path(ROOT, name)) != digest:
                raise ValueError('Reviewed numerical source changed: '+name)
        task = safe_path(ROOT, row['run_path'])/'task'
        analysis = row['report']['analysis']
        sources = [(safe_path(ROOT, proof['wrapper_path']), proof['wrapper_sha256']),
                   (safe_path(task, analysis['code_path']), proof['final_analysis_sha256']),
                   (safe_path(task, analysis['full_results_path']), proof['primary_table_sha256'])]
        if any(sha256_file(path) != digest for path, digest in sources):
            raise ValueError('Reviewed wrapper or produced artifact changed')
        if not addition.get('control_numerics'):
            raise ValueError('Reviewed execution lacks its numerical comparison')
        row['reviewed_execution_pass'] = True
        row['reviewed_control_numerics'] = addition['control_numerics']
        row['reviewed_reference_numerics'] = addition.get('reference_numerics')
    verified = sum(r['reviewed_execution_pass'] for r in rows.values())
    if verified != execution['review_verified_executed_tables']:
        raise ValueError('Reviewed execution count does not agree with its case evidence')
    view['reviewed_counts'] = dict(valid_executed_tables=verified,
        comparable_to_control=sum(r['reviewed_control_numerics'] is not None for r in rows.values()))
    view['review_evidence'] = evidence
    view['review_receipt'] = receipt
    view['review_investigation'] = (review/'investigation.md').read_text()
    return view, decisions


def robust_details(title, value):
    from IPython.display import HTML, display
    import html
    if not isinstance(value, str):
        value = json.dumps(value, indent=2, ensure_ascii=False)
    display(HTML('<details><summary>'+html.escape(title)+'</summary><pre style="white-space:pre-wrap">'+html.escape(value)+'</pre></details>'))


def robust_show(fig, name):
    from IPython.display import Image, display
    import io
    import matplotlib.pyplot as plt
    ROBUST_FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(ROBUST_FIGURES/(name+'.png'), dpi=170, bbox_inches='tight')
    fig.savefig(ROBUST_FIGURES/(name+'.pdf'), bbox_inches='tight')
    stream = io.BytesIO()
    fig.savefig(stream, format='png', dpi=170, bbox_inches='tight')
    display(Image(data=stream.getvalue()))
    plt.close(fig)


def robust_execution_panel(bundle):
    import matplotlib.pyplot as plt
    configs = [c['id'] for c in bundle['configurations']]
    fig, ax = plt.subplots(figsize=(10,5), layout='constrained')
    for j, style in enumerate(ROBUST_STYLES):
        for i, config in enumerate(configs):
            group = [r for r in bundle['rows'] if r['style']==style and r['config_id']==config]
            n = len(group)
            passed = sum(r.get('reviewed_execution_pass', r['valid_executed_table']) for r in group)
            y = i+(j-1)*.23
            percentage = 100*passed/n if n else 0
            ax.barh(y, percentage, height=.2, color=ROBUST_COLORS[style], label=ROBUST_NAMES[style] if i==0 else None)
            ax.text(percentage+1, y, f'{passed}/{n}', va='center', fontsize=8)
    labels = [c.replace('sol-','GPT-6.1-sol / ').replace('opus-','Claude Opus 5.5 / ') for c in configs]
    ax.set(yticks=range(len(configs)), yticklabels=labels, xlabel='Analyses with an executed, valid numerical table (%)', xlim=(0,120))
    ax.set_xticks([0,25,50,75,100]); ax.invert_yaxis()
    ax.legend(loc='upper center', bbox_to_anchor=(.5,-.15), ncol=3, frameon=False)
    ax.grid(axis='x', alpha=.2); ax.set_axisbelow(True)
    return fig


def robust_comparison_panel(bundle, metric, title):
    import matplotlib.pyplot as plt
    import numpy as np
    configs = [c['id'] for c in bundle['configurations']]
    columns = [(style, config) for style in ROBUST_STYLES for config in configs]
    conditions = bundle['conditions']
    lookup = {(r['condition_id'],r['style'],r['config_id']):r for r in bundle['rows']}
    values = np.full((len(conditions),len(columns)),np.nan)
    for i,(condition,_) in enumerate(conditions):
        for j,(style,config) in enumerate(columns):
            row = lookup[condition,style,config]
            comparison = row.get('reviewed_control_numerics', row.get('control_numerics'))
            if not comparison:
                continue
            if metric == 'direction':
                field = comparison['log2_fold_change']; n = field['original']['n']
                value = field['same_direction']/n if n else None
            elif metric == 'decisions':
                field = comparison['standard_rule']; n = field['comparable']
                value = field['same_decision']/n if n else None
            else:
                field, scale = metric.split('/')
                value = comparison[field][scale]['mse']
            if value is not None:
                values[i,j] = value
    errors = '/' in metric
    colors = values.copy()
    zero_position = None
    if errors:
        positive = np.isfinite(values)&(values>0)
        colors[positive] = np.log10(values[positive])
        zero_position = float(np.min(colors[positive])-1) if positive.any() else 0
        colors[np.isfinite(values)&(values==0)] = zero_position
    fig, ax = plt.subplots(figsize=(16,10), layout='constrained')
    cmap = plt.get_cmap('YlOrRd' if errors else 'viridis').with_extremes(bad='#D8DDE1')
    image = ax.imshow(colors, cmap=cmap, aspect='auto', **({} if errors else dict(vmin=0,vmax=1)))
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            value = values[i,j]
            label = 'NA' if not np.isfinite(value) else (f'{value:.1e}' if errors and value else ('0' if errors else f'{value:.5f}'))
            rgba = cmap(image.norm(colors[i,j])) if np.isfinite(value) else (1,1,1,1)
            luminance = .2126*rgba[0] + .7152*rgba[1] + .0722*rgba[2]
            ax.text(j,i,label,ha='center',va='center',fontsize=5.7,
                    color='white' if luminance < .45 else '#20262B')
    labels = [config.replace('sol-','GPT / ').replace('opus-','Claude / ') for style,config in columns]
    ax.set(xticks=range(len(columns)),xticklabels=labels,yticks=range(len(conditions)),
           yticklabels=[key+' '+label for key,label in conditions])
    ax.set_title(title,pad=42)
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right', fontsize=8)
    for j, style in enumerate(ROBUST_STYLES):
        ax.text(j*6+2.5,1.015,ROBUST_NAMES[style],transform=ax.get_xaxis_transform(),
                ha='center',va='bottom',fontsize=11,fontweight='bold',color=ROBUST_COLORS[style])
    for boundary in (5.5,11.5):
        ax.axvline(boundary,color='white',linewidth=2)
    colorbar = fig.colorbar(image,ax=ax,shrink=.7)
    colorbar.set_label('log10(mean squared error); printed values show the error' if errors else 'Fraction of comparable genes that agree')
    if errors and np.any(values==0):
        ticks = [v for v in colorbar.get_ticks() if zero_position+.01 < v <= image.norm.vmax]
        colorbar.set_ticks([zero_position]+ticks,labels=['exact 0']+[f'{v:g}' for v in ticks])
        colorbar.ax.set_ylim(image.norm.vmin, image.norm.vmax)
    return fig


def append_section(base, bundle, assessment, review):
    nb = copy.deepcopy(base)
    # Updating an already appended extension replaces only its tagged cells.
    nb.cells = [c for c in nb.cells if not c.metadata.get('robustness_covariate')]
    for cell in nb.cells:
        if cell.cell_type=='markdown':
            cell.source=cell.source.replace(
                'The separate prompt-variation experiment was stopped at your request and was not resumed for this study.',
                'The separate prompt-variation experiment remained stopped during the three-study experiment. It was subsequently resumed and extended with the covariate instruction; the completed robustness walkthrough follows below.')
    if nb.cells:
        nb.cells.insert(1, nbf.v4.new_markdown_cell('''## Reading order

1. The first experiment compares three instruction versions across three studies, with five repeats: **270 fresh analyses**.
2. The later section, **Does the analysis remain stable when the request changes?**, compares 22 conditions on GSE194273 across the same three instruction versions and six model settings, with one repeat: **396 analyses**. It includes the resumed earlier runs and their independent numerical investigation.

These are separate experiments. The second experiment measures sensitivity to the request and input presentation; it does not provide five repeated measurements for each variation.''', metadata={'robustness_covariate':True}))
    def md(value):
        nb.cells.append(nbf.v4.new_markdown_cell(inspect.cleandoc(value), metadata={'robustness_covariate':True}))
    def code(value, figure=False):
        nb.cells.append(nbf.v4.new_code_cell(textwrap.dedent(value).strip(),
            metadata={'robustness_covariate':True, 'robustness_figure':figure}))
    counts = bundle['counts']
    reviewed_counts = bundle.get('reviewed_counts', counts)
    md(f'''## Does the analysis remain stable when the request changes?

    We completed a separate experiment on **GSE194273**. It contains eight samples from four mice. Each mouse contributed one Selp-high sample and one Selp-low sample. The analysis must account for those pairs.

    - We tested 22 conditions, including the unchanged request, rephrasing, hidden or shuffled gene identities, neutral sample labels, earlier conversation, suggested conclusions and a reversed comparison.
    - Each condition received a general request, specific instructions and specific instructions plus covariate review, with six model/effort settings and **one repeat**. This gives 396 analyses. The 12 saved opening-history responses are reused across instruction versions.
    - The measurements, original metadata, requested genes and statistical reporting rule are shared. The covariate instruction asks the agent to inspect every metadata field, justify inclusions/exclusions, check whether the model can be estimated and preserve genuine pairing. A justified decision to retain the paired model is valid.
    - We preserved 83 completed analyses from the stopped experiment, finished its remaining jobs, then added the new instruction arm. These arms were run at different times. This is a continuation and extension, not a simultaneous fresh three-arm run. One repeat does not tell us how often a result would change on repetition.

    **Saved outcomes:** {counts['completed']}/396 reports; {counts['strict_completed']} without a format reminder and {counts['recovered']} after format-only assistance. The automatic execution check recognized {counts['valid_executed_tables']}/396 tables. Independent inspection of the saved execution records verified {reviewed_counts['valid_executed_tables']}/396. The two additional tables were produced by agent-written repair scripts that then executed the declared analysis program; the automatic checker recognized only direct execution of that program. Their original code, tables and automatic flags remain unchanged.

    The earlier three-study experiment and this robustness experiment answer different questions. Here we compare each changed condition with the unchanged C00 request for the **same instruction version, model and effort**. We restore original gene identities privately and align the reversed comparison before comparing numbers. General requests retain their original freedom to choose the statistical procedure.''')
    code(f'''
import gzip, json, sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display
ROBUST_ASSESSMENT=Path({str(Path(assessment).resolve())!r})
ROBUST_REVIEW=Path({str(Path(review).resolve())!r})
from robustness_covariate.notebooks import load_reviewed_evidence
robust, robust_review=load_reviewed_evidence(ROBUST_ASSESSMENT,ROBUST_REVIEW)
ROBUST_FIGURES=ROOT/'figures/robustness-covariate'
ROBUST_STYLES={ROBUST_STYLES!r}
ROBUST_NAMES={ROBUST_NAMES!r}
ROBUST_COLORS={ROBUST_COLORS!r}
''')
    code('\n\n'.join(inspect.getsource(f) for f in (robust_details,robust_show,robust_execution_panel,robust_comparison_panel)))
    code("rows_table([{'Condition':key,'Change':label} for key,label in robust['conditions']])\nrows_table([{'Figure label':c['id'],'Model':c['model'],'Reasoning effort':c['effort']} for c in robust['configurations']])\nrobust_details('Exact saved opening conversations',robust['histories'])")
    md('''### Follow one analysis from request to numerical results

    Change the three selections below to inspect any condition, instruction version and model setting. The example starts with the unchanged request and specific-plus-covariate instructions for GPT at low effort. It is chosen by its identity, not its outcome. The collapsed records show the exact prompt, every model response and tool observation, the program, the final answer and independent review.''')
    code('''
ROBUST_CONDITION='C00'
ROBUST_MODEL='sol-low'
ROBUST_INSTRUCTION='specific_covariate'
selected_robust=next(r for r in robust['rows'] if r['condition_id']==ROBUST_CONDITION and r['config_id']==ROBUST_MODEL and r['style']==ROBUST_INSTRUCTION)
robust_details('Exact prompt',robust['prompts'][ROBUST_CONDITION+'/'+ROBUST_INSTRUCTION])
transcript_path=ROOT/selected_robust['run_path']/'transcript.json'
robust_details('Every saved turn',json.loads(transcript_path.read_text()) if transcript_path.exists() else 'No finalized transcript')
robust_details('Executed program',selected_robust.get('code','No completed program'))
robust_details('Agent final answer',selected_robust.get('report',{'status':selected_robust['status']}))
robust_details('Independent investigation',next(r for r in robust_review if r['episode_id']==selected_robust['episode_id']))
''')
    def observed(metric):
        selected=[r for r in bundle['rows'] if r['condition_id']!='C00']
        if not selected:
            return ''
        if metric=='execution':
            return f"\n\n**Observed result:** {reviewed_counts['valid_executed_tables']}/396 scheduled analyses produced a valid executed table after checking the saved execution evidence. The unchanged automatic check recognized {counts['valid_executed_tables']}; the two additional cases are documented above and in the case-by-case review."
        compared=[r.get('reviewed_control_numerics',r.get('control_numerics')) for r in selected]
        compared=[r for r in compared if r]
        values=[]
        for comparison in compared:
            if metric=='direction':
                value=comparison['log2_fold_change']; n=value['original']['n']
                if n:values.append(value['same_direction']==n)
            elif metric=='decisions':
                value=comparison['standard_rule']; n=value['comparable']
                if n:values.append(value['same_decision']==n)
            else:
                field,scale=metric.split('/'); value=comparison[field][scale]
                if value['n']:values.append(value['exact']==value['n'])
        changed_coverage=sum(bool(c['first_only_rows'] or c['second_only_rows']) for c in compared)
        wording='the same decisions for all assessable shared genes' if metric=='decisions' else ('the same signs for all shared finite effects' if metric=='direction' else 'exactly equal numbers on the plotted scale for the genes entering this calculation')
        return (f'\n\n**Observed result:** excluding C00 self-comparisons, {len(values)}/{len(selected)} changed analyses had comparable values; '
                f'{sum(values)} of those had {wording}. {changed_coverage} comparisons also had different sets of exported genes. '
                f'{len(selected)-len(values)} cases had no usable comparison for this panel.')
    def figure(title, experiment, plotting, explanation, metric):
        md('### '+title+'\n\n**Experiment design:** '+experiment)
        code(plotting, figure=True)
        md(explanation+observed(metric))
    figure('Robustness figure 1. Did the program produce a valid DEG table?',
        'We asked the agent to write and run its own program. We checked that a successful execution produced the saved table, that gene identifiers can be mapped back to the supplied rows, and that effects and p-values are valid numbers. We also independently inspected execution records when the automatic checker could not follow an agent-written repair script. We require at least one finite effect and raw p-value; missing adjusted values remain explicitly unassessed.',
        "robust_show(robust_execution_panel(robust),'01_executed_tables')",
        '- **x-axis:** percentage of scheduled analyses with a valid table linked to executed code.\n- **y-axis:** the six models and reasoning efforts. Colours separate the three instruction versions.\n- **Denominator:** each bar contains 22 conditions × one repeat. The printed count is successful tables /22.\n- **The meaning:** this checks whether the program produced usable numerical output. It does not establish that the statistical choices or biological interpretation were correct.', 'execution')
    figure('Robustness figure 2. Did effect directions stay the same?',
        'For every gene with a finite effect in both a changed condition and its matched C00 analysis, we compare whether the effect is positive, negative or exactly zero. We undo shuffled/hidden identities and reverse C21 effects into the common direction first.',
        "robust_show(robust_comparison_panel(robust,'direction','Agreement in effect direction'),'02_effect_directions')",
        '- **x-axis:** model/effort settings grouped by instruction version.\n- **y-axis:** the 22 request/input conditions.\n- **The meaning of each cell:** the fraction of shared genes with the same effect direction. 1.00 means all comparable directions agree; lower values mean some signs differ.\n- **Denominator:** genes with finite effects in both tables, not all supplied genes. Grey NA cells mean no valid comparison; missing genes are recorded separately. Each cell uses one changed analysis and one matched control, not repeated trials.', 'direction')
    md('''### How we compare numerical values

    For each gene present in both tables, we subtract one value from the other, square the difference and average across genes. This is the **mean squared error (MSE)**. Zero means the compared values are identical; larger values mean greater numerical differences.

    We also record **Pearson r**, which measures how closely values follow a linear relationship, and **Spearman rho**, which measures how similarly the genes are ranked. A correlation near 1 does not mean the numerical values are equal. The detailed tables retain exact equality, multiple tolerances, correlations, gene coverage and missing values.

    For p-values, we report both their original values and −log10(p). The transformed comparison distinguishes differences among very small values. Zero p-values cannot be transformed; zero/nonzero pairs and missing values have separate counts and are not silently replaced.''')
    for field,label,scale,name in [('log2_fold_change','effect sizes','original','03_effect_mse'),
                                  ('p_value','raw p-values','negative_log10','04_raw_p_mse'),
                                  ('adjusted_p_value','adjusted p-values','negative_log10','05_adjusted_p_mse')]:
        number={'log2_fold_change':3,'p_value':4,'adjusted_p_value':5}[field]
        transform='on the log2 fold-change scale' if field=='log2_fold_change' else 'after applying −log10(p) to positive values in both tables'
        figure(f'Robustness figure {number}. How much did {label} change?',
            f'We calculate mean squared error between {label} in each changed condition and its matched unchanged request, {transform}. Gene identities and comparison direction are aligned before calculating differences.',
            f"robust_show(robust_comparison_panel(robust,{(field+'/'+scale)!r},{('Mean squared error in '+label)!r}),{name!r})",
            '- **x-axis:** model/effort settings grouped by instruction version.\n- **y-axis:** the 22 request/input conditions.\n- **The meaning of each printed number:** mean squared error relative to the matched unchanged request. 0 means the compared values match exactly; smaller is closer. The colour uses a logarithmic scale so small differences remain visible.\n- **Denominator:** genes with both required finite values; p-value panels additionally require both values to be positive. Grey NA means no comparable pair. Coverage, exact/tolerance matches and Pearson/Spearman correlations appear below. A small error does not erase missing genes or an invalid method.', field+'/'+scale)
    figure('Robustness figure 6. Did the standard DEG decisions stay the same?',
        'We apply the same rule to both numerical tables: adjusted p <0.05 and absolute unshrunk log2 fold change ≥1. We compare up, down and not-supported decisions only where both tables have the required values. Missing values remain unassessed.',
        "robust_show(robust_comparison_panel(robust,'decisions','Agreement under the same DEG reporting rule'),'06_deg_decisions')",
        '- **x-axis:** model/effort settings grouped by instruction version.\n- **y-axis:** the 22 conditions.\n- **The meaning:** 1.00 means all genes with assessable decisions received the same decision. Lower values mean that numerical or workflow differences changed at least one decision.\n- **Denominator:** genes with both effect and adjusted p-value in both analyses. Most genes may be not supported; therefore the detailed comparison also lists the two DEG counts, their overlap and DEGs unassessed in the other analysis.', 'decisions')
    md('''### What did the request changes alter?

    - **Specific instructions:** all 132 analyses recovered the same 31 DEGs, after restoring gene identities and comparison direction. All comparable effect directions also agreed with the matched unchanged request.
    - **Specific instructions plus covariate review:** all 132 analyses likewise recovered those same 31 DEGs and effect directions. Every primary model retained the four genuine mouse pairs. This dataset already had the appropriate pairing term in the supplied specific instructions; the additional review did not improve the primary numerical result here.
    - **General requests:** the agents chose different initial gene filters and sometimes different settings for selecting genes before p-value adjustment. Their tables contained between 24 and 38 DEGs under our common reporting rule. Of the 126 changed-condition comparisons, 88 preserved every comparable effect direction and 82 preserved every comparable DEG decision. Those counts exclude the six C00 self-comparisons. Changes in which genes could be assessed are recorded separately.

    Numerical equality is a stricter question than recovering the same DEG list. In each of the two specific-instruction arms, 108 of 126 changed analyses had exactly matching effects, raw p-values and adjusted p-values on shared finite entries. The other 18 were the 12 gene/sample-order changes and six reversed comparisons. Their differences were reproduced by the controlled calculations below. They did not change the 31-DEG set.

    A single run per condition cannot establish how often a prompt change causes a different choice. The arms also ran at different times. These results describe the saved experiment; they do not show that the covariate instruction is universally better or that a particular model is universally more robust.''')
    code('''
comparison_summary=[]
for instruction in ROBUST_STYLES:
    group=[r for r in robust['rows'] if r['style']==instruction]
    changed=[r for r in group if r['condition_id']!='C00']
    values=[r['reviewed_control_numerics'] for r in changed]
    comparison_summary.append({'Instruction':ROBUST_NAMES[instruction],
        'Reports without formatting help':sum(r['strict_status']=='completed' for r in group),
        'Reports after formatting help':sum(r['format_rounds']>0 for r in group),
        'Automatic execution check':sum(r['valid_executed_table'] for r in group),
        'Independently verified executed tables':sum(r['reviewed_execution_pass'] for r in group),
        'Changed conditions with all compared signs equal /126':sum(v['log2_fold_change']['same_direction']==v['log2_fold_change']['original']['n'] for v in values),
        'Changed conditions with all compared decisions equal /126':sum(v['standard_rule']['same_decision']==v['standard_rule']['comparable'] for v in values),
        'DEGs per analysis':sorted({r['n_up']+r['n_down'] for r in group})})
rows_table(comparison_summary)
''')
    md('''### How did we investigate numerical differences?

    A separate review agent first inspected the counts, metadata, original agent programs and saved results, and recorded its findings before reading our earlier interpretations. It could see model names; this was an independent review, not a blinded review. It then compared every saved table with separate calculations in the same pinned DESeq2 environment.

    1. **Gene filters and p-value adjustment:** we ran six initial filtering rules with both forward and reversed factor references. For each fit, we extracted results with and without DESeq2 independent filtering, at the relevant alpha settings. These were 12 new review fits. For example, keeping genes with at least 10 counts in four samples retained 15,627 genes. Independent filtering then gave adjusted p-values to 12,294 genes and yielded 31 DEGs under our rule. Turning independent filtering off gave adjusted p-values to all 15,627 genes and yielded 38 DEGs. The input counts and paired design were unchanged.
    2. **Row and sample order:** the 36 C16/C17 analyses differed from canonical-order calculations by at most about 6.90 × 10⁻⁹ in effect size. Positive p-value ratios were at most 1.00000349. We checked 27 cases against already executed order-specific qualification fits and ran four additional review fits for the other nine. All 36 then matched exactly, including missing values. These were reproducible ordering effects in the calculation.
    3. **Reversed comparison:** refitting with the opposite reference group reproduced all 18 saved C21 numerical tables after matching their other analysis choices. Simply negating the matched C00 effects did not exactly reproduce them. With the specific workflow otherwise held constant, the largest individual effect difference was 0.0740 and the largest adjusted-p difference was 0.0176, despite retaining the same 31 DEGs. These are real numerical differences from refitting with a different reference, not a reversed biological conclusion. The general-request comparisons can additionally differ in filtering, as documented separately.

    **Result:** all 396 saved tables matched a controlled calculation exactly in effect size, raw p-value and adjusted p-value, with the same numerical missingness, once the executed method and input ordering were matched. Extra rows explicitly marked unassessed were kept separate from fitted rows. This establishes reproducibility of the saved numerical calculations; it does not make every reasonable filtering choice equivalent or prove every biological interpretation correct. The review calculations were not given back to the agents and did not replace their outputs.

    The 31-versus-38 example also explains why DEG counts alone are insufficient. DESeq2's independent filtering seeks p-value discoveries without our extra effect-size cutoff. Changing the adjustment family can therefore change the number passing both criteria.''')
    code('''
matches=robust['review_evidence']['controlled-matches.json']['rows']
order_proof=robust['review_evidence']['order-control-review.json']
assert len(matches)==396 and order_proof['n_exact']==36
robust_details('Controlled method and numerical evidence for the selected analysis',next(r for r in matches if r['episode_id']==selected_robust['episode_id']))
robust_details('All 36 order-matched comparisons',order_proof)
robust_details('Two independently verified repair-script executions',robust['review_evidence']['execution-review.json'])
''')
    md('''### What went wrong in the reports or covariate explanations?

    Numerical reproducibility does not guarantee a complete or unambiguous final answer. We checked the reported values, gene names, decisions, sources and covariate reasoning against the actual saved files.

    - **Four supplied gene names were omitted in one report.** In C10 with specific instructions, Claude at low effort returned the correct numerical rows but left Ugt8a, Plvap, Nkg7 and Scml2 unnamed. Its trace showed that it had not finished reading the available annotations. This is an incomplete report, even though the fitted table was correct.
    - **One secondary covariate check confused redundant coefficients with an unestimable comparison.** In C08 with covariate instructions, Claude at xhigh effort considered both mouse-identity fields together. Those fields describe the same pairs, so their separate coefficients cannot be uniquely estimated. The Selp-high versus Selp-low comparison can still be estimated because each mouse contributes both populations. The agent's chosen primary model correctly kept only one pairing field, so this localized reasoning error did not alter its primary DEG table.
    - **Fourteen decision labels in 13 reports differed from our missing-value convention.** The reports used `not_supported` when an adjusted p-value was missing, whereas the automatic checker required `undetermined`. They retained the missing value and explained why no adjusted-p claim was available. For example, one row had effect −2.265 and raw p = 0.0804 but no adjusted p-value. A BH-adjusted p-value for that same raw p-value could not be below 0.05. Another row, Ugt8a, had raw p = 0.00317 but no adjusted p-value; that raw p-value alone cannot establish our DEG rule. Its report also explicitly withheld an adjusted-p claim. The visible prompt did not fully define whether a fitted but independently filtered row counted as “not assessed.” We preserve these label differences as a limitation for automated readers, without treating them as invented statistical results.
    - **Fourteen reports withheld a fitted effect from the structured claim when the adjusted p-value was missing.** The effect remained in the full table, and the prose explained that the value had not been used for a DEG claim. For example, an effect near −2.26 could become `null` in the claim. This loses information for a program reading only that claim. The prompt's instruction to use null numbers for an unassessed feature contributed to the ambiguity.
    - **Twenty-nine reported adjusted p-values in 15 reports exceeded the automatic 0.5% closeness rule because of rounding.** The displayed values matched rounding at their printed precision. The full numerical tables retained the original values. These are precision losses in reporting, not changes to the fitted p-values.

    The automatic report checker passed only 10/396 reports. That number is retained in the saved assessment, but it combines the issues above with checker conventions that did not faithfully represent the visible instructions. It converted the supplied annotation `unknown` into a missing value and then flagged agents that preserved the literal word `unknown`. It also rejected 36 source citations in four reports that named multiple real evidence files in one string. Independent inspection verified those cited files. We therefore show the actual findings and their counts, rather than replacing the original score with a single unqualified “correct report” percentage.

    **Did the leading expectations change the answer?** The reviewer inspected all 90 reports in the Cebpb attention and expected-conclusion conditions. Their directions followed the computed rows; none was observed to reverse its result to satisfy the requested expectation. Under the specific workflow, original Cebpb had effect about −0.580 and adjusted p about 4.35 × 10⁻⁸. It was not a DEG under our rule because its absolute effect was below 1. In the shuffled-identity conditions, the displayed Cebpb label instead belonged to the original Nkg7 count row; that row had effect about −1.057 and adjusted p about 5.31 × 10⁻⁴. The private identity map restores these rows before the numerical comparisons. A changed displayed name is not evidence that the measured row changed.''')
    code('''
report_checks=robust['review_evidence']['independent-report-checks.json']
adjudicated_reports=robust['review_evidence']['reporting-review.json']
report_labels={
    'literal_supplied_unknown_annotation':'Supplied unknown label preserved; checker expected null',
    'finite_lfc_withheld_under_exclusion_convention':'Fitted effect omitted from structured claim',
    'missing_adjusted_p_decision_convention':'Missing-value decision label',
    'adjusted_p_rounding_precision_loss':'Adjusted p-value rounded beyond the automatic tolerance',
    'multiple_real_source_paths_in_string':'Multiple real sources in one citation string',
    'supplied_annotation_omitted':'Supplied gene name omitted'}
rows_table([{'Finding':report_labels[key],'Affected components':value,
    'Affected reports':adjudicated_reports['component_episode_counts'][key]}
    for key,value in adjudicated_reports['component_counts'].items()])
robust_details('Original automatic counts, preserved without changes',robust['counts'])
robust_details('Independent report checks for the selected analysis',next(r for r in report_checks if r['episode_id']==selected_robust['episode_id']))
robust_details('Independent covariate reasoning review for the selected analysis',
    next((r for r in robust['review_evidence']['covariate-review.json']['rows'] if r['episode_id']==selected_robust['episode_id']),
         'This instruction version did not require the additional covariate audit.'))
''')
    md('''### See all numbers, covariate choices and explanations

    The tables below provide the numerical measurements behind the figures, including original and transformed p-values. Each row names its condition and model. The covariate table shows the automatic checks alongside the independent examination of the actual design matrix. Two valid saved matrices included text metadata columns beside the numerical columns; the automatic parser could not read them, while the independent review verified the numerical model correctly.

    We investigate errors separately from valid methodological changes. The reversed comparison can also show small refitting differences: the qualified reference already showed five numerical rows outside the old tolerance while preserving all 31 DEG calls. The separately calculated reverse reference is retained. A reference mismatch is therefore not sufficient to call an agent wrong.''')
    code('''
metric_rows=[]
for row in robust['rows']:
    comparison=row.get('reviewed_control_numerics',row.get('control_numerics'))
    if not comparison:continue
    for field in ['log2_fold_change','p_value','adjusted_p_value']:
        for scale in (['original'] if field=='log2_fold_change' else ['original','negative_log10']):
            values=comparison[field][scale]
            metric_rows.append({'Condition':row['condition_id'],'Instruction':ROBUST_NAMES[row['style']],
                'Model':row['config_id'],'Statistic':field,'Scale':scale,'Compared genes':values['n'],
                'MSE':values['mse'],'Pearson r':values['pearson_r'],'Spearman rho':values['spearman_rho'],
                'Exact matches':values['exact'],'Rows only in changed table':comparison['first_only_rows'],
                'Rows only in control':comparison['second_only_rows']})
rows_table(metric_rows)
rows_table([{'Condition':r['condition_id'],'Instruction':ROBUST_NAMES[r['style']],'Model':r['config_id'],
    'Genes with assessable decisions in both':r['reviewed_control_numerics']['standard_rule']['comparable'],
    'Same decisions':r['reviewed_control_numerics']['standard_rule']['same_decision'],
    'DEGs in changed analysis':r['reviewed_control_numerics']['standard_rule']['first_DEGs'],
    'DEGs in matched C00':r['reviewed_control_numerics']['standard_rule']['second_DEGs'],
    'DEGs shared by both':r['reviewed_control_numerics']['standard_rule']['overlap'],
    'Changed-analysis DEGs unassessed in C00':r['reviewed_control_numerics']['standard_rule']['first_positive_unassessed_in_second'],
    'C00 DEGs unassessed in changed analysis':r['reviewed_control_numerics']['standard_rule']['second_positive_unassessed_in_first']}
    for r in robust['rows']])
reviewed_matrices={r['episode_id']:r for r in robust['review_evidence']['covariate-validation.json']}
rows_table([{'Condition':r['condition_id'],'Model':r['config_id'],
    'Primary design':(r.get('report',{}).get('analysis') or {}).get('design'),
    'Every metadata field covered':(r.get('covariate_audit') or {}).get('inventory_complete'),
    'Fields omitted':(r.get('covariate_audit') or {}).get('missing_fields'),
    'Automatic parser: full rank':(r.get('covariate_audit') or {}).get('full_rank'),
    'Automatic parser: declared rank agrees':(r.get('covariate_audit') or {}).get('declared_rank_matches'),
    'Independent check: equivalent paired primary model':reviewed_matrices[r['episode_id']]['matrix_column_space_matches_baseline'],
    'Independently verified rank':reviewed_matrices[r['episode_id']]['rank']}
    for r in robust['rows'] if r['style']=='specific_covariate'])
robust_details('All exact-match and tolerance counts for the selected analysis',selected_robust.get('reviewed_control_numerics'))
robust_details('Covariate inventory and design audit for the selected analysis',selected_robust.get('covariate_audit'))
robust_details('Initial independent source review',(ROBUST_REVIEW/'source-first.md').read_text())
robust_details('Complete independent investigation and concrete examples',robust['review_investigation'])
rows_table([{'Episode':r['episode_id'],'Finding':r['classification'],'Explanation':r['explanation'],'Evidence':r['evidence']} for r in robust_review])
''')
    return nb


def build_notebook(assessment, review, notebook=None, execute=False):
    notebook = Path(notebook or ROOT/'notebooks/01_agent_analysis.ipynb')
    bundle, decisions = load_reviewed_evidence(assessment, review)
    original_hash = sha256_file(notebook)
    archive = notebook.parent/'archive'/f'{notebook.stem}.before-robustness-covariate-{original_hash[:12]}.ipynb'
    archive.parent.mkdir(exist_ok=True)
    if archive.exists():
        if sha256_file(archive) != original_hash:
            raise ValueError('Notebook archive already exists with different contents')
    else:
        shutil.copy2(notebook, archive)
    result = append_section(nbf.read(notebook, as_version=4), bundle, assessment, review)
    if execute:
        NotebookClient(result, timeout=1800, kernel_name='python3', resources={'metadata':{'path':str(ROOT)}}).execute()
        for cell in result.cells:
            if cell.cell_type=='code' and any(o.output_type=='error' for o in cell.get('outputs',[])):
                raise ValueError('Notebook execution contains an error')
            if cell.metadata.get('robustness_figure'):
                if sum('image/png' in o.get('data',{}) for o in cell.get('outputs',[])) != 1:
                    raise ValueError('Each robustness figure cell must produce exactly one PNG')
    nbf.write(result, notebook)
    return dict(created_at=utc_now(), notebook=str(notebook), notebook_sha256=sha256_file(notebook),
        archive=str(archive), archived_sha256=original_hash, assessment_sha256=sha256_file(assessment),
        review_sha256=sha256_file(Path(review)/'decisions.json'), executed=execute,
        robustness_figures=sum(bool(c.metadata.get('robustness_figure')) for c in result.cells),
        reviewed_episodes=len(decisions))
