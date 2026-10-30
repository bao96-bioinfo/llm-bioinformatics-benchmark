#!/usr/bin/env python3
"""Build a replay-only notebook for the separately labelled format intervention."""
from pathlib import Path
import textwrap
import nbformat as nbf

ROOT=Path(__file__).resolve().parents[1]
cells=[]
def md(text):cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(text).strip()))
def code(text):cells.append(nbf.v4.new_code_cell(textwrap.dedent(text).strip()))

md('''
# Format-only recovery of agentic DE analyses

The strict-interface baseline has **666 completed analyses and 114 format failures among 780 cases**.
Each failure contained explanatory prose followed by a valid JSON action. The original runner stopped before
executing that action. This notebook follows the user-authorized secondary experiment: up to five rounds of
format-only clarification per failed case, continuing saved work. It **never calls models or executes agent code**.

The original inputs, task prompts, models/efforts, tools, scoring and completed cases are preserved. The only
new public guidance is the fixed formatting reminder shown below. There is no reference feedback, scientific
clarification or reset of the original 32 accepted-action limit. An original strict failure remains a strict
failure even if its continuation succeeds. “Completed” means the agent returned a final report; scientific
and reproducibility endpoints are separate checks. Reference conformance is not universal scientific correctness.
''')
code('''
import html, json, sys
from collections import Counter
from pathlib import Path
from IPython.display import HTML, Image, display
ROOT=next(p for p in (Path.cwd(),*Path.cwd().parents) if (p/'src/ai4de').is_dir())
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from ai4de.artifacts import digest, sha256_file
from ai4de.capability_release import load_release
from ai4de.capability_plotting import plot_capability_panel
from format_recovery import FORMAT_MESSAGE, inspect_chain
from recover_capability_formats import load_baseline, progress_counts
read=lambda p:json.loads(Path(p).read_text())
release=load_release(ROOT/'data/capability/release-001')
schedule=release['schedule']
baseline=load_baseline(release,ROOT/'results/capability/complete-001/selection.json')
RECOVERY=ROOT/'runs/capability/format-recovery-001'
RESULTS=ROOT/'results/capability/format-recovery-001'
policy_hash=sha256_file(RECOVERY/'policy.json') if (RECOVERY/'policy.json').exists() else None
if policy_hash:
    for eid,source_hash in read(RECOVERY/'policy.json')['initial_source_trees'].items():
        baseline[eid]={**baseline[eid],'tree_sha256':source_hash}
jobs=[inspect_chain(e,baseline[e['episode_id']],RECOVERY,policy_hash,release['protocol']['max_turns']) for e in schedule]
counts=progress_counts(jobs)
assert len(schedule)==len(jobs)==len({j['episode_id'] for j in jobs})==780
print(json.dumps(counts,indent=2))
print('Live saved-outcome snapshot; a currently running round is an unresolved interruption until it finalizes.')
def details(title,value):
    text=value if isinstance(value,str) else json.dumps(value,indent=2,ensure_ascii=False)
    display(HTML('<details><summary>'+html.escape(title)+'</summary><pre style="white-space:pre-wrap">'
                 +html.escape(text)+'</pre></details>'))
def table(rows):
    if not rows:return
    keys=list(rows[0])
    display(HTML('<div style="overflow:auto;max-height:500px"><table><tr>'
        +''.join('<th>'+html.escape(k)+'</th>' for k in keys)+'</tr>'
        +''.join('<tr>'+''.join('<td>'+html.escape(str(row.get(k,'')))+'</td>' for k in keys)+'</tr>'
                  for row in rows)+'</table></div>'))
''')
md('''
## Exact intervention and budget

One round starts with this fixed public message. The same strict JSON validator then applies. A new formatting
failure ends that round; another round can resume it while allowance remains. A process interruption consumes a
round and falls back to the last finalized workspace. Completed cases are never rerun or selected by score.
An action-limit outcome is terminal. All five-round failures stay visible in the denominator.
''')
code('''
print(FORMAT_MESSAGE)
if (RECOVERY/'policy.json').exists():details('Immutable recovery policy',read(RECOVERY/'policy.json'))
rows=[]
for config in release['protocol']['configurations']:
    ids={e['episode_id'] for e in schedule if e['configuration']['id']==config['id']}
    subset=[j for j in jobs if j['episode_id'] in ids]
    rows.append({'configuration':config['id'],'scheduled':len(ids),
                 'strict_completed':sum(baseline[i]['status']=='completed' for i in ids),
                 'assisted_completed_so_far':sum(j['selected']['status']=='completed' for j in subset),
                 'eligible_remaining':sum(j['eligible'] for j in subset),
                 'rounds_used':sum(j['rounds_used'] for j in subset)})
table(rows)
''')
md('''
## Inspect a case from prompt through output

Set `SELECTED_EPISODE` to any ID in the table. The view shows the original prompt, public response history,
each recovery attempt, executed actions, final report and saved files. Raw provider envelopes remain linked by
the round paths; only public model responses are displayed here. No private reasoning is reconstructed.
''')
code('''
failed=[e for e in schedule if baseline[e['episode_id']]['status']=='format_failure']
table([{k:e[k] for k in ('episode_id','study_id','condition_id','config_id','repeat')} for e in failed])
SELECTED_EPISODE=failed[0]['episode_id']  # Change to inspect any case.
episode=next(e for e in schedule if e['episode_id']==SELECTED_EPISODE)
job=next(j for j in jobs if j['episode_id']==SELECTED_EPISODE)
details('Original task prompt',(Path(episode['case_path'])/'prompt.txt').read_text())
for index,attempt in enumerate(job['attempts']):
    path=Path(attempt['path'])
    print('Original' if index==0 else f'Recovery round {index}',path,'status:',attempt['status'])
    for filename in ('recovery.json','transcript.json','trace.json','result.json'):
        if (path/filename).exists():details(f'{index}: {filename}',read(path/filename))
    work=path/'task/work'
    if work.exists():
        table([{'file':str(p.relative_to(work)),'bytes':p.stat().st_size} for p in sorted(work.rglob('*')) if p.is_file()])
        for p in sorted(work.rglob('*')):
            if p.is_file() and p.suffix in ('.R','.py','.md'):
                details(f'{index}: {p.name}',p.read_text())
''')
md('''
## Outcomes and unchanged scoring

The strict view uses the previously selected 780 terminal outcomes, including infrastructure recovery only.
The assisted view keeps the 666 completed cases and selects the first completed format continuation of each
failed case, or its last failed round. An outcome is never chosen using its score. The unchanged scoring code
checks artifacts, computational reference agreement and reporting separately. Ordinary-arm disagreement
can reflect a defensible alternative method. These are computational-reference checks, not independent human review.
''')
code('''
final=(RESULTS/'completion.json').exists()
if final:
    receipt=read(RESULTS/'completion.json')
    selected=read(RESULTS/'selection.json')['episodes']
    assert len(selected)==len({r['episode_id'] for r in selected})==780
    assert {r['episode_id'] for r in selected}=={e['episode_id'] for e in schedule}
    assert all(r['rounds_used']<=5 for r in selected)
    assert receipt['n_completed']==sum(r['status']=='completed' for r in selected)
    print(json.dumps(receipt,indent=2))
    strict_scores=read(RESULTS/'strict/scores.json')
    assisted_scores=read(RESULTS/'assisted/scores.json')
    details('Selected case: strict score',next(s for s in strict_scores if s['episode_id']==SELECTED_EPISODE))
    details('Selected case: assisted score',next(s for s in assisted_scores if s['episode_id']==SELECTED_EPISODE))
else:
    print('Recovery is still in progress. Final assisted scores and figures are not yet available.')
''')
md('''
## Individual figure panels

Each panel below is replayed from its saved summary with the original plotting functions. `PLOT_VIEW` selects
`strict` or `assisted`; the selected view is printed with every panel. The main figures use the 12 new studies
(720 episodes). Wenric is displayed separately as a worked example (60 episodes). The assisted figures measure
performance after format clarification and must not be labelled unassisted or compared as if no help occurred.
''')
code('''
PLOT_VIEW='assisted'
COHORT='new_studies'  # Change to 'worked_example' for Wenric.
summary=read(RESULTS/PLOT_VIEW/'summary.json') if final else None
def panel(letter):
    if summary is None:
        print(letter+': awaiting final assisted results');return
    destination=ROOT/'build/format-recovery-notebook'/digest(summary)[:12]/PLOT_VIEW/COHORT
    files=plot_capability_panel(letter,summary,destination,cohort=COHORT)
    print('View:',PLOT_VIEW,'Cohort:',COHORT,'Panel:',letter)
    for path in files:
        if path.suffix=='.png':display(Image(filename=str(path)))
''')
for letter,claim in [('A','Completed analyses and executed artifacts'),
                     ('B','Agreement with the declared computational reference'),
                     ('C','Fidelity of structured reports to the agent’s own results'),
                     ('D','Effect of specific instructions within matched runs'),
                     ('E','Variation across studies and model configurations'),
                     ('F','Observed time and computational conformance')]:
    md(f'### Panel {letter}: {claim}')
    code(f"panel('{letter}')")
md('''
Elapsed time in inherited scoring covers the selected continuation segment for recovered cases, rather than
the full original-plus-recovery chain. Panel F therefore **must not be used as a total-cost or total-time
comparison** without a separate chain-level timing analysis. The public trace includes inherited actions;
the raw requests for those actions remain in their linked source attempts. Completion alone does not establish
analytical correctness. Inspect score components and artifacts before making manuscript claims.
''')

if __name__=='__main__':
    notebook=nbf.v4.new_notebook(cells=cells,metadata={
        'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
        'language_info':{'name':'python'},
        'ai4de':{'purpose':'format-assisted secondary analysis','model_calls':False}})
    target=ROOT/'notebooks/agentic_de_format_recovery.ipynb'
    nbf.validate(notebook);nbf.write(notebook,target)
    print(f'{target}: {len(cells)} cells')
