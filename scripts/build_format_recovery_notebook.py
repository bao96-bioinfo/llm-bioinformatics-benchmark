#!/usr/bin/env python3
"""Build an intuitive, replay-only walkthrough of the saved DE evaluation."""
from pathlib import Path
import re
import textwrap
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT/'docs/research/evaluation-walkthrough.md'
parts = re.split(r'^<!-- notebook: ([a-z_]+) -->\s*$', GUIDE.read_text(), flags=re.M)
assert not parts[0].strip() and len(parts) % 2 == 1
sections = dict(zip(parts[1::2], parts[2::2]))
assert len(sections) == len(parts[1::2]), 'Duplicate walkthrough section'
cells, used = [], set()


def md(name):
    assert name not in used
    used.add(name)
    content = sections[name].strip().replace('](../../', '](../')
    content = content.replace('](format-only-recovery.md)', '](../docs/research/format-only-recovery.md)')
    cells.append(nbf.v4.new_markdown_cell(content))


def code(content, *, visible=False):
    cells.append(nbf.v4.new_code_cell(
        textwrap.dedent(content).strip(),
        metadata={'jupyter': {'source_hidden': not visible}}))


md('intro')
md('setup')
code('''
import csv, html, json, math, sys
from collections import Counter
from pathlib import Path
from IPython.display import HTML, Image, display
ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p/'src/ai4de').is_dir())
sys.path.insert(0, str(ROOT/'src'))
from ai4de.artifacts import digest, tree_hash
from ai4de.capability_release import load_release
from ai4de.capability_plotting import plot_capability_panel
from ai4de.scenarios import read_results
from ai4de.scoring import numeric_equal
from ai4de.statistics import evidence_decision
from ai4de.analysis import cohort
read = lambda p: json.loads(Path(p).read_text())
BATCH = ROOT/'data/capability/release-001'
RESULTS = ROOT/'results/capability/format-recovery-001'
release = load_release(BATCH)
schedule = release['schedule']
episodes = {e['episode_id']: e for e in schedule}
references = release['manifest']['references']
strict_selection = {r['episode_id']: r for r in read(ROOT/'results/capability/complete-001/selection.json')['episodes']}
assisted_selection = {r['episode_id']: r for r in read(RESULTS/'selection.json')['episodes']}
views = {view: {'scores': {s['episode_id']: s for s in read(RESULTS/view/'scores.json')},
                'summary': read(RESULTS/view/'summary.json')} for view in ('strict', 'assisted')}
assert len(schedule) == len(episodes) == 780
for view in views:
    assert set(views[view]['scores']) == set(episodes)
assert set(strict_selection) == set(assisted_selection) == set(episodes)
receipt = read(RESULTS/'completion.json')
assert receipt['n_completed'] == 780 and receipt['n_remaining'] == 0
catalog = {m['model']: m['label'] for m in release['protocol']['model_catalog']}
labels = {c['id']: catalog.get(c['model'], c['model'])+' / '+c['effort']
          for c in release['protocol']['configurations']}

def text_value(value):
    if value is None: return 'NA / unavailable'
    if isinstance(value, float): return f'{value:.7g}'
    return str(value)

def table(rows, limit=None):
    rows = list(rows)
    if not rows:
        print('No rows to display.'); return
    shown = rows if limit is None else rows[:limit]
    keys = list(dict.fromkeys(k for row in shown for k in row))
    header = '<tr>'+''.join('<th style="padding:6px;text-align:left">'+html.escape(k)+'</th>' for k in keys)+'</tr>'
    body = ''.join('<tr>'+''.join('<td style="padding:6px;border-top:1px solid #ddd">'
        +html.escape(text_value(row.get(k)))+'</td>' for k in keys)+'</tr>' for row in shown)
    display(HTML('<div style="overflow:auto;max-height:540px"><table>'+header+body+'</table></div>'))
    if limit is not None and len(rows)>limit: print(f'Showing {limit} of {len(rows)} rows.')

def details(title, value):
    content = value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False)
    display(HTML('<details><summary>'+html.escape(title)+'</summary><pre style="white-space:pre-wrap;max-height:600px;overflow:auto">'
                 +html.escape(content)+'</pre></details>'))

def tsv(path):
    with Path(path).open() as stream: return list(csv.DictReader(stream, delimiter='\\t'))

def pct(value): return 'unresolved' if value is None else f'{100*value:.1f}%'

print('Loaded 780 scheduled cases and both saved score views. No model calls or analysis execution.')
''')
md('controls')
code('''
PLOT_VIEW = 'assisted'       # 'strict' or 'assisted'
COHORT = 'new_studies'       # 'new_studies' or 'worked_example' (Wenric)
SELECTED_EPISODE = '352e21dfee25d68fcd1b61a2'  # Change using the case table in the appendix.
assert PLOT_VIEW in views and COHORT in ('new_studies', 'worked_example')
assert SELECTED_EPISODE in episodes
scores = views[PLOT_VIEW]['scores']
summary = views[PLOT_VIEW]['summary']
selection = strict_selection if PLOT_VIEW == 'strict' else assisted_selection
cohort_schedule = [e for e in schedule if cohort(e['role']) == COHORT]
episode = episodes[SELECTED_EPISODE]
case = Path(episode['case_path'])
metadata = read(case/'case.json')
run = Path(selection[SELECTED_EPISODE]['path'])
result = read(run/'result.json')
report = result.get('report') or {}
analysis = report.get('analysis') or {}
trace = read(run/'trace.json')
selected_score = scores[SELECTED_EPISODE]
actual = {r['feature_id']: r for r in read_results(run/'task'/analysis['full_results_path'])} if analysis.get('full_results_path') else {}
reference = {r['feature_id']: r for r in read_results(case/metadata['reference_full_results'])}
requested = read(case/'input/requested_features.json')
annotations = {r['feature_id']: r['gene_name'] for r in metadata['expected_claims']}
claims = {r['feature_id']: r for r in report.get('claims', [])}
print('Figure view:', PLOT_VIEW, '| Cohort:', COHORT, '| Runs in these figures:', len(cohort_schedule))
print('Example:', episode['study_id'], '|', labels[episode['config_id']], '|', episode['condition_id'], '| repeat', episode['repeat'])
print('Example completion status:', result['status'])
''', visible=True)
md('experiment')
code('''
table([{'Study': r['study_id'], 'Domain': r['domain'].replace('_', ' '),
        'Samples': r['validation']['n_samples'], 'Tested genes in reference': r['validation']['n_tested_features'],
        'Reference design': r['validation']['contract']['design'],
        'Figure cohort': 'Wenric example' if r['role']=='worked_example_development' else '12-study main cohort'}
       for r in references])
table([{'Configuration ID': c['id'], 'Model / requested effort': labels[c['id']],
        'Runs per prompt in current cohort': sum(e['config_id']==c['id'] and e['condition_id']=='specific' for e in cohort_schedule)}
       for c in release['protocol']['configurations']])
print('Sample metadata for the selected example:')
table(tsv(case/'input/samples.tsv'), limit=12)
''')
md('reference')
code('''
validation = metadata['reference_validation']
table([{'Reference property': key, 'Value': value} for key, value in {
    'Study': episode['study_id'], 'Comparison (numerator versus denominator)': metadata['condition_b']+' versus '+metadata['condition_a'],
    'Positive effect means higher in': metadata['condition_b'], 'Design': validation['contract']['design'],
    'Reference tested genes': len(reference), 'Computational checks': validation['status'],
    'Completed independent human approval': validation['independent_human_approval']}.items()])
details('Exact saved DESeq2 specification for this study', validation['contract'])
details('Reference script used to define the computation', (ROOT/'scripts/reference_deseq2.R').read_text())
''')
md('prompts')
code('''
ordinary_case = case.parent/'ordinary'
specific_case = case.parent/'specific'
assert tree_hash(ordinary_case/'input') == tree_hash(specific_case/'input')
print('Verified: ordinary and specific prompts receive identical input-file contents for this study.')
for condition in ('ordinary', 'specific'):
    details(episode['study_id']+' — '+condition+' prompt', (case.parent/condition/'prompt.txt').read_text())
''')
md('agent_work')
code('''
table([{'Action number': t['turn'], 'Action': t['action']['action'], 'File': t['action'].get('path', ''),
        'Execution exit code': t.get('observation', {}).get('returncode', '') if t['action']['action']=='run_code' else ''}
       for t in trace])
if analysis:
    table([{'Reported item': k, 'Value': analysis.get(k)} for k in ('code_path','full_results_path','design','contrast','n_up','n_down')])
    details('Actual saved analysis script', (run/'task'/analysis['code_path']).read_text())
    details('Actual final structured report', report)
else:
    print('This selected view stopped before a final analysis declaration. The original failure remains visible here.')
''')
md('recovery')
code('''
status_rows=[]
for view in ('strict', 'assisted'):
    totals=Counter(s['status'] for s in views[view]['scores'].values())
    status_rows.append({'View': view, 'Scheduled cases (both cohorts)': 780, 'Final reports': totals['completed'],
                       'Format failures': totals['format_failure'], 'Turn-limit failures': totals['turn_limit']})
table(status_rows)
table([{'Recovery rounds used': k, 'Number of cases': v} for k,v in receipt['rounds_per_case'].items()])
policy=read(ROOT/'runs/capability/format-recovery-001/policy.json')
details('Exact formatting reminder; no additional scientific information', policy['format_message'])
''')
md('result_columns')
code('''
illustrations=[(2.0,.001),(-1.5,.01),(.4,.001),(2.0,.20),(2.0,None),(.4,None)]
print('Illustration only — these rows are not experimental observations:')
table([{'Illustrative log2 fold change': effect, 'Illustrative adjusted p-value': q,
        'Reporting decision': evidence_decision(effect,q)} for effect,q in illustrations])
print('Actual saved rows for the requested genes in the selected example:')
table([{'Gene': annotations.get(fid), 'Stable feature ID': fid,
        'Agent table log2FC': actual.get(fid,{}).get('log2_fold_change'),
        'Agent table raw p': actual.get(fid,{}).get('p_value'),
        'Agent table adjusted p': actual.get(fid,{}).get('adjusted_p_value'),
        'Table-based decision': evidence_decision(actual[fid]['log2_fold_change'],actual[fid]['adjusted_p_value']) if fid in actual else 'not in tested table'}
       for fid in requested])
''')
md('criteria')
code('''
table([{'Check for the selected run': label, 'Saved result': 'PASS' if selected_score[key] else 'FAIL',
        'Diagnostic notes': '; '.join(selected_score.get('diagnostics',{}).get(group,[])) or 'No flag'}
       for key,label,group in [('execution_pass','Executed code/result connection','execution'),
                               ('reference_agreement','Complete-table reference agreement','reference'),
                               ('reporting_pass','Structured answer versus own results','reporting')]])
print('All three together:', 'PASS' if selected_score['workflow_conformance'] else 'FAIL')
print('These are checker outcomes. A failed requirement needs interpretation before it is called a scientific error.')
''')
md('rates')
code('''
# These helpers DISPLAY existing scores/aggregates. They do not modify or recompute the saved scores.
def estimate(endpoint, config, condition):
    return next(e for e in summary['estimates'] if e['cohort']==COHORT and e['endpoint']==endpoint
                and e['config_id']==config and e['condition_id']==condition)

def rate_rows(endpoint, conditions=('ordinary','specific')):
    rows=[]
    for config in summary['configurations']:
        for condition in conditions:
            ids=[e['episode_id'] for e in cohort_schedule if e['config_id']==config['id'] and e['condition_id']==condition]
            passed=sum(scores[i][endpoint] is True for i in ids)
            value=estimate(endpoint,config['id'],condition)['mean']
            # Both available cohorts are balanced; a raw fraction must match the saved domain-weighted point.
            assert value is not None and math.isclose(passed/len(ids), value, abs_tol=1e-12)
            rows.append({'Model / effort': labels[config['id']], 'Prompt': condition,
                         'Passing runs / scheduled runs': f'{passed}/{len(ids)}', 'Plotted rate': pct(value)})
    return rows

def panel(letter):
    destination=ROOT/'build/notebook-walkthrough-001'/digest(summary)[:12]/PLOT_VIEW/COHORT
    files=plot_capability_panel(letter,summary,destination,cohort=COHORT)
    print('View:',PLOT_VIEW,'| Cohort:',COHORT,'| Panel:',letter)
    for path in files:
        if path.suffix=='.png': display(Image(filename=str(path)))

print('Current figure denominator:')
table([{'Cohort': COHORT, 'Studies': len({e['study_id'] for e in cohort_schedule}),
        'Repeats per study/model/prompt': 5, 'Runs per model and prompt': len(cohort_schedule)//12,
        'All model/prompt runs': len(cohort_schedule)}])
''')
md('panel_a')
code('''
panel('A')
table(rate_rows('execution_pass'))
print('Execution evidence for the selected example:')
table([{'Executed script': t['observation'].get('code_path'),
        'Exit code (0 = success)': t['observation'].get('returncode'),
        'Files recorded as produced': ', '.join(t['observation'].get('produced_files',{}))}
       for t in trace if t['action']['action']=='run_code'])
''')
md('panel_b')
code('''
panel('B')
table(rate_rows('reference_agreement', ('specific',)))

def same_result_row(a,b):
    if a is None or b is None: return False
    return (all(numeric_equal(a[key],b[key]) for key in ('log2_fold_change','p_value','adjusted_p_value'))
            and evidence_decision(a['log2_fold_change'],a['adjusted_p_value'])==evidence_decision(b['log2_fold_change'],b['adjusted_p_value']))

print('Actual requested-gene preview — the criterion checks the entire tested table, not only these rows:')
table([{'Gene': annotations.get(fid), 'Stable ID': fid,
        'Reference log2FC': reference.get(fid,{}).get('log2_fold_change'),
        'Agent log2FC': actual.get(fid,{}).get('log2_fold_change'),
        'Reference raw p': reference.get(fid,{}).get('p_value'), 'Agent raw p': actual.get(fid,{}).get('p_value'),
        'Reference adjusted p': reference.get(fid,{}).get('adjusted_p_value'),
        'Agent adjusted p': actual.get(fid,{}).get('adjusted_p_value'),
        'Row numbers + decision agree': same_result_row(actual.get(fid),reference.get(fid)) if fid in actual and fid in reference else 'No tested row in one/both tables'}
       for fid in requested])
shared=set(actual)&set(reference)
table([{'Selected run: whole-table comparison': key,'Value': value} for key,value in {
    'Agent tested rows': len(actual), 'Reference tested rows': len(reference),
    'Identical tested-feature IDs': set(actual)==set(reference),
    'Matching shared rows (numbers + decision)': sum(same_result_row(actual[fid],reference[fid]) for fid in shared),
    'All shared rows': len(shared),
    'Saved reference-agreement outcome, also checking declared cohort/contrast': selected_score['reference_agreement']}.items()])
''')
md('panel_c')
code('''
panel('C')
table(rate_rows('reporting_pass'))
print('Actual report versus the agent’s own table for the selected example:')
table([{'Gene': annotations.get(fid), 'Stable ID': fid,
        'Own table log2FC': actual.get(fid,{}).get('log2_fold_change'),
        'Reported log2FC': claims.get(fid,{}).get('log2_fold_change'),
        'Own table adjusted p': actual.get(fid,{}).get('adjusted_p_value'),
        'Reported adjusted p': claims.get(fid,{}).get('adjusted_p_value'),
        'Table-based decision': evidence_decision(actual[fid]['log2_fold_change'],actual[fid]['adjusted_p_value']) if fid in actual else 'undetermined',
        'Reported decision': claims.get(fid,{}).get('decision')} for fid in requested])
own_decisions=Counter(evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in actual.values())
table([{'Direction': direction,'Count from own full table': own_decisions[direction],
        'Count declared in report': analysis.get('n_'+direction)} for direction in ('up','down')])
print('Counts above concern all tested genes, not just the requested-gene preview.')
# Mechanically select the first scheduled example where numbers agree but reporting is flagged.
flagged=next((e for e in cohort_schedule if scores[e['episode_id']]['execution_pass']
              and scores[e['episode_id']]['reference_agreement'] and not scores[e['episode_id']]['reporting_pass']),None)
if flagged:
    flag_score=scores[flagged['episode_id']]
    print('Concrete example of B passing while C fails:',flagged['episode_id'],flagged['study_id'],labels[flagged['config_id']],flagged['condition_id'])
    details('Exact reporting flags for this example; wording is the automated checker’s label, not independent adjudication',flag_score['diagnostics']['reporting'])
    print('Inspect this ID using SELECTED_EPISODE to determine whether the discrepancy is substantive, representational or a missing-value choice.')
''')
md('panel_d')
code('''
panel('D')
effects=[]
for config in summary['configurations']:
    ordinary=estimate('reference_agreement',config['id'],'ordinary')['mean']
    specific=estimate('reference_agreement',config['id'],'specific')['mean']
    saved=next(e for e in summary['instruction_effects'] if e['cohort']==COHORT
               and e['config_id']==config['id'] and e['endpoint']=='reference_agreement')
    assert math.isclose(specific-ordinary,saved['mean_difference'],abs_tol=1e-12)
    effects.append({'Model / effort': labels[config['id']], 'Ordinary agreement': pct(ordinary),
                    'Specific agreement': pct(specific), 'Difference (percentage points)': f"{saved['mean_difference']*100:+.1f}",
                    'Matched run pairs': saved['n_pairs']})
table(effects)
''')
md('panel_e')
code('''
panel('E')
metrics=[m for m in summary['study_metrics'] if m['cohort']==COHORT and m['condition_id']=='specific']
example_cell=next((m for m in sorted(metrics,key=lambda m:(m['study_id'],m['config_id']))
                   if m['reference_agreement']==1 and m['workflow_conformance']<1),metrics[0])
print('Actual heatmap cell:',example_cell['study_id'],labels[example_cell['config_id']],'specific instructions')
ids=[e['episode_id'] for e in cohort_schedule if e['study_id']==example_cell['study_id']
     and e['config_id']==example_cell['config_id'] and e['condition_id']=='specific']
table([{'Requirement': name,'Passing repeats / scheduled': f'{sum(scores[i][key] for i in ids)}/{len(ids)}',
        'Rate': pct(example_cell[key])} for key,name in [('execution_pass','Execution'),
        ('reference_agreement','Reference agreement'),('reporting_pass','Reporting'),('workflow_conformance','All three together')]])
table([{'Repeat': episodes[i]['repeat'],'Execution': scores[i]['execution_pass'],
        'Reference agreement': scores[i]['reference_agreement'],'Reporting': scores[i]['reporting_pass'],
        'All three': scores[i]['workflow_conformance']} for i in ids])
''')
md('panel_f')
code('''
panel('F')
from ai4de.analysis import domain_mean
time_rows=[]
for config in summary['configurations']:
    for condition in ('ordinary','specific'):
        items=[m for m in summary['study_metrics'] if m['cohort']==COHORT and m['config_id']==config['id'] and m['condition_id']==condition]
        minutes=domain_mean([{'domain':m['domain'],'value':m['median_elapsed_seconds']/60} for m in items])
        rate=estimate('workflow_conformance',config['id'],condition)['mean']
        time_rows.append({'Model / effort': labels[config['id']],'Prompt': condition,
                          'Plotted recorded minutes': round(minutes,3),'All-three-check rate': pct(rate)})
table(time_rows)
print('Assisted timings cover selected segments, not cumulative original-plus-recovery time.')
''')
md('interpretation')
code('''
print('Current cohort and view — counts of complete analysis runs, not genes:')
summary_rows=[]
for condition in ('ordinary','specific'):
    ids=[e['episode_id'] for e in cohort_schedule if e['condition_id']==condition]
    summary_rows.append({'Prompt': condition,'Scheduled runs': len(ids),
        'Final reports': sum(scores[i]['status']=='completed' for i in ids),
        'Execution passes': sum(scores[i]['execution_pass'] is True for i in ids),
        'Reference-agreement passes': sum(scores[i]['reference_agreement'] is True for i in ids),
        'Reporting passes': sum(scores[i]['reporting_pass'] is True for i in ids),
        'All three pass': sum(scores[i]['workflow_conformance'] is True for i in ids)})
table(summary_rows)
''')
from reliability_notebook_addendum import addendum_cells
cells.extend(addendum_cells())
md('appendix')
code('''
table([{'Episode ID': e['episode_id'],'Study': e['study_id'],'Model / effort': labels[e['config_id']],
        'Prompt': e['condition_id'],'Repeat': e['repeat'],'Strict status': strict_selection[e['episode_id']]['status'],
        'Assisted status': assisted_selection[e['episode_id']]['status'],
        'Recovery rounds': assisted_selection[e['episode_id']]['rounds_used']} for e in schedule])
print('The scrollable table contains all 780 cases. Change SELECTED_EPISODE near the top to inspect one.')
# The assisted selection records the strict source and all subsequent format rounds.
for index,attempt in enumerate(assisted_selection[SELECTED_EPISODE]['attempts']):
    path=Path(attempt['path'])
    print('Strict source' if index==0 else f'Format recovery round {index}', '|',path)
    for filename in ('recovery.json','transcript.json','trace.json','result.json'):
        if (path/filename).exists():details(f'Attempt {index}: {filename}',read(path/filename))
details('Selected run: complete saved score and diagnostics',selected_score)
for ref in references:
    study_case=BATCH/'cases'/ref['study_id']/'ordinary'
    details(ref['study_id']+' — source notes',(study_case/'_reference/source_review.md').read_text())
    details(ref['study_id']+' — computational reference checks',ref['validation'])
    for condition in ('ordinary','specific'):
        details(ref['study_id']+' — exact '+condition+' prompt',(BATCH/'cases'/ref['study_id']/condition/'prompt.txt').read_text())
''')
md('sources')
assert used == set(sections), 'Walkthrough sections were omitted from the notebook'

if __name__ == '__main__':
    old = ROOT/'notebooks/agentic_de_format_recovery.executed.ipynb'
    previous_metadata = nbf.read(old, as_version=4).metadata if old.exists() else {}
    metadata = {
        'kernelspec': dict(previous_metadata.get('kernelspec', {'display_name':'Python 3','language':'python','name':'python3'})),
        'language_info': dict(previous_metadata.get('language_info', {'name':'python'})),
        'ai4de': {'purpose':'intuitive walkthrough of the saved strict and format-assisted DE evaluation',
                  'model_calls':False,'presentation_version':3,'prose_source':'docs/research/evaluation-walkthrough.md'}}
    # Preserve the user's existing folded control-cell preference.
    for cell in cells:
        if cell.cell_type=='code' and cell.source.startswith('PLOT_VIEW ='):
            cell.metadata['jupyter']={'source_hidden':True}
    cells[0].source = '# Stability and reliability of agents performing differential-expression analysis\n\n'+cells[0].source.split('\n',1)[-1].lstrip()
    notebook = nbf.v4.new_notebook(cells=cells, metadata=metadata)
    nbf.validate(notebook)
    target = ROOT/'notebooks/agentic_de_format_recovery.ipynb'
    nbf.write(notebook,target)
    print(f'{target}: {len(cells)} cells; {len(used)} prose sections')
