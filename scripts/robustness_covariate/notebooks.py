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

from ai4de.artifacts import sha256_file, utc_now, write_new_json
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
    decisions = json.loads((review/'decisions.json').read_text())['decisions']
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
            passed = sum(r['valid_executed_table'] for r in group)
            y = i+(j-1)*.23
            percentage = 100*passed/n if n else 0
            ax.barh(y, percentage, height=.2, color=ROBUST_COLORS[style], label=ROBUST_NAMES[style] if i==0 else None)
            ax.text(percentage+1, y, f'{passed}/{n}', va='center', fontsize=8)
    ax.set(yticks=range(len(configs)), yticklabels=configs, xlabel='Analyses with an executed, valid numerical table (%)', xlim=(0,120))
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
            comparison = lookup[condition,style,config].get('control_numerics')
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
            label = 'NA' if not np.isfinite(value) else (f'{value:.1e}' if errors and value else f'{value:.2f}')
            ax.text(j,i,label,ha='center',va='center',fontsize=5.7,
                    color='white' if not errors and np.isfinite(value) and value<.45 else '#20262B')
    labels = [config+' / '+ROBUST_NAMES[style] for style,config in columns]
    ax.set(xticks=range(len(columns)),xticklabels=labels,yticks=range(len(conditions)),
           yticklabels=[key+' '+label for key,label in conditions],title=title)
    plt.setp(ax.get_xticklabels(), rotation=55, ha='right', fontsize=8)
    for boundary in (5.5,11.5):
        ax.axvline(boundary,color='white',linewidth=2)
    colorbar = fig.colorbar(image,ax=ax,shrink=.7)
    colorbar.set_label('log10(mean squared error); printed values show the error' if errors else 'Fraction of comparable genes that agree')
    if errors and np.any(values==0):
        ticks = [v for v in colorbar.get_ticks() if v>zero_position+.01]
        colorbar.set_ticks([zero_position]+ticks,labels=['exact 0']+[f'{v:g}' for v in ticks])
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
    def md(value):
        nb.cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(value).strip(), metadata={'robustness_covariate':True}))
    def code(value, figure=False):
        nb.cells.append(nbf.v4.new_code_cell(textwrap.dedent(value).strip(),
            metadata={'robustness_covariate':True, 'robustness_figure':figure}))
    counts = bundle['counts']
    md(f'''## Does the analysis remain stable when the request changes?

    We completed a separate experiment on **GSE194273**. It contains eight samples from four mice. Each mouse contributed one Selp-high sample and one Selp-low sample. The analysis must account for those pairs.

    - We tested 22 conditions, including the unchanged request, rephrasing, hidden or shuffled gene identities, neutral sample labels, earlier conversation, suggested conclusions and a reversed comparison.
    - Each condition received a general request, specific instructions and specific instructions plus covariate review, with six model/effort settings and **one repeat**. This gives 396 analyses. The 12 saved opening-history responses are reused across instruction versions.
    - The measurements, original metadata, requested genes and statistical reporting rule are shared. The covariate instruction asks the agent to inspect every metadata field, justify inclusions/exclusions, check whether the model can be estimated and preserve genuine pairing. A justified decision to retain the paired model is valid.
    - We preserved 83 completed analyses from the stopped experiment, finished its remaining jobs, then added the new instruction arm. These arms were run at different times. This is a continuation and extension, not a simultaneous fresh three-arm run. One repeat does not tell us how often a result would change on repetition.

    **Saved outcomes:** {counts['completed']}/396 reports; {counts['strict_completed']} without a format reminder and {counts['recovered']} after format-only assistance. Execution checks found {counts['valid_executed_tables']}/396 analyses with a valid numerical table linked to the agent's executed program. A submitted report alone is not sufficient.

    The earlier three-study experiment and this robustness experiment answer different questions. Here we compare each changed condition with the unchanged C00 request for the **same instruction version, model and effort**. We restore original gene identities privately and align the reversed comparison before comparing numbers. General requests retain their original freedom to choose the statistical procedure.''')
    code(f'''
import gzip, json, sys
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display
ROBUST_ASSESSMENT=Path({str(Path(assessment).resolve())!r})
ROBUST_REVIEW=Path({str(Path(review).resolve())!r})
from robustness_covariate.notebooks import load_evidence
robust, robust_review=load_evidence(ROBUST_ASSESSMENT,ROBUST_REVIEW)
ROBUST_FIGURES=ROOT/'figures/robustness-covariate'
ROBUST_STYLES={ROBUST_STYLES!r}
ROBUST_NAMES={ROBUST_NAMES!r}
ROBUST_COLORS={ROBUST_COLORS!r}
''')
    code('\n\n'.join(inspect.getsource(f) for f in (robust_details,robust_show,robust_execution_panel,robust_comparison_panel)))
    code("rows_table([{'Condition':key,'Change':label} for key,label in robust['conditions']])\nrobust_details('Exact saved opening conversations',robust['histories'])")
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
            return f"\n\n**Observed result:** {counts['valid_executed_tables']}/396 scheduled analyses produced a valid executed table."
        compared=[r['control_numerics'] for r in selected if r.get('control_numerics')]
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
        'We asked the agent to write and run its own program. We checked that a successful execution produced the saved table, that gene identifiers can be mapped back to the supplied rows, and that effects and p-values are valid numbers. We require at least one finite effect and raw p-value; missing adjusted values remain explicitly unassessed.',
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
    md('''### See all numbers, covariate choices and explanations

    The tables below provide the numerical measurements behind the figures, including original and transformed p-values. Each row names its condition and model. The covariate table records missing metadata fields, the chosen primary model and checks of the saved design matrix. These are checks of the submitted evidence; independent review determines whether the choices are justified and implemented in the program.

    We investigate errors separately from valid methodological changes. The reversed comparison can also show small refitting differences: the qualified reference already showed five numerical rows outside the old tolerance while preserving all 31 DEG calls. The separately calculated reverse reference is retained. A reference mismatch is therefore not sufficient to call an agent wrong.''')
    code('''
metric_rows=[]
for row in robust['rows']:
    comparison=row.get('control_numerics')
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
rows_table([{'Condition':r['condition_id'],'Model':r['config_id'],
    'Primary design':(r.get('report',{}).get('analysis') or {}).get('design'),
    'Every metadata field covered':(r.get('covariate_audit') or {}).get('inventory_complete'),
    'Fields omitted':(r.get('covariate_audit') or {}).get('missing_fields'),
    'Saved matrix has full rank':(r.get('covariate_audit') or {}).get('full_rank'),
    'Declared rank agrees':(r.get('covariate_audit') or {}).get('declared_rank_matches')}
    for r in robust['rows'] if r['style']=='specific_covariate'])
robust_details('All exact-match and tolerance counts for the selected analysis',selected_robust.get('control_numerics'))
robust_details('Covariate inventory and design audit for the selected analysis',selected_robust.get('covariate_audit'))
robust_details('Initial independent source review',(ROBUST_REVIEW/'source-first.md').read_text())
rows_table([{'Episode':r['episode_id'],'Finding':r['classification'],'Explanation':r['explanation'],'Evidence':r['evidence']} for r in robust_review])
''')
    return nb


def build_notebook(assessment, review, notebook=None, execute=False):
    notebook = Path(notebook or ROOT/'notebooks/01_agent_analysis.ipynb')
    bundle, decisions = load_evidence(assessment, review)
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
