#!/usr/bin/env python3
"""Build the primary, replay-only notebook from reviewable source cells."""
from pathlib import Path
import textwrap
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
cells = []


def md(text): cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(text).strip()))
def code(text): cells.append(nbf.v4.new_code_cell(textwrap.dedent(text).strip()))


md('''
# Agentic AI for differential-expression analysis

This notebook follows the primary experiment from staged study data and exact prompts to agent-written code,
saved model outputs, separate outcome checks and six individual figure panels. **It makes no model calls by default.**

The research question is how well agents execute and report DE analyses across varied settings, and how specific
instructions and reasoning effort affect their performance. Published-study reanalyses demonstrate these capabilities.
The comparison is against a declared computational reference, not measured human performance. Computational
conformance does not adjudicate all scientific choices or arbitrary prose; disagreement under ordinary instructions
may reflect a defensible alternative method. All failures and unresolved attempts remain in the denominator.

The primary protocol is `configs/capability.json`: 12 new studies in four domains, with Wenric separately;
two instruction conditions × six model settings × five repeats = **780 episodes**.
External analyst recruitment is optional for this experiment. The earlier `clean_rerun.ipynb` describes supporting,
human-reviewed challenges and is retained as a historical/extension workflow.
''')
code('''
import csv, html, inspect, json, subprocess, sys
from collections import Counter
from itertools import islice
from pathlib import Path
from IPython.display import HTML, Markdown, display
ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents) if (p/'src/ai4de').is_dir())
sys.path.insert(0, str(ROOT/'src'))
from ai4de.artifacts import digest
from ai4de.capability_release import load_release
from ai4de.capability_scoring import score_capability_episode
from ai4de.capability_analysis import summarize_capability
from ai4de.capability_plotting import plot_capability_panel, plot_capability_overview
BATCH = ROOT/'data/capability/release-001'
RUNS = ROOT/'runs/capability/primary-001'
EXECUTE_MODELS = False
def table(rows, maximum_rows=100):
    rows = list(rows)
    if not rows:
        print('No records.'); return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    head = '<tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in keys)+'</tr>'
    body = ''.join('<tr>'+''.join('<td>'+html.escape(str(row.get(k,'')))+'</td>' for k in keys)+'</tr>'
                   for row in rows[:maximum_rows])
    display(HTML('<div style="overflow:auto;max-height:500px"><table>'+head+body+'</table></div>'))
    print(len(rows), 'records; displaying first', min(len(rows),maximum_rows), '; full data remain in the Python variable.')
def read_tsv(path, limit=None):
    with path.open() as stream:
        return list(islice(csv.DictReader(stream,delimiter='\\t'),limit))
release = load_release(BATCH) if (BATCH/'manifest.json').exists() else None
schedule = release['schedule'] if release else []
print('Frozen batch:', BATCH)
print('Scheduled episodes:', len(schedule))
if release is None:
    print('Local release absent. Read running-capability-evaluation.md to prepare it; no results are inferred.')
''')
md('''
## 1. Data, declared reference and publication provenance

The count matrix and metadata are staged by the author. This evaluates count-to-report analysis, not autonomous
paper discovery, download or alignment from FASTQ. Computational admission checks sample matching, raw counts,
filtering, estimable design, fitted-reference/starter agreement and contrast reversal. Original human-review statuses
remain pending. Source ambiguities are preserved in each case's hidden `source_review.md` and must bound manuscript claims.

One author-curated publication gene direction per new study is frozen before agent outcomes. These directions
are not exposed to the agents. They illustrate the reanalysis; they are not a representative audit of all claims in a paper.
''')
code('''
references = release['manifest']['references'] if release else []
baseline = []
for ref in references:
    v = ref['validation']; claim = ref['paper_claim'] or {}
    baseline.append({'study': ref['study_id'], 'domain': ref['domain'], 'role': ref['role'],
        'validation': v['status'], 'human_approval': v['independent_human_approval'],
        'reference_design': v['contract']['design'], 'paper_gene': claim.get('gene_name'),
        'paper_direction': claim.get('direction')})
table(baseline)
print('These are reference preparation records, not agent performance results.')
''')
code('''
for ref in references:
    case = BATCH/'cases'/ref['study_id']/'ordinary'
    notes = (case/'_reference/source_review.md').read_text()
    details = json.dumps({'reference': ref['validation'], 'paper_claim': ref['paper_claim']}, indent=2)
    display(HTML('<details><summary>'+html.escape(ref['study_id'])+' — source notes and reference checks</summary><pre>'
        +html.escape(notes+'\\n\\n'+details)+'</pre></details>'))
''')
md('''
## 2. Exact paired prompts and visible inputs

Both conditions receive byte-identical counts, sample metadata, requested stable feature IDs and selected annotations.
The ordinary prompt requests an appropriate analysis. The specific prompt additionally supplies the exact statistical
recipe. Neither condition gets the reference results, publication directions or reference code. Requested genes include
prespecified reference-based categories and the publication target; the complete results table is also scored.
Expand any study below to inspect **every rendered prompt**, including the shared action/output protocol.
''')
code('''
for ref in references:
    sid = ref['study_id']; hashes = []
    for condition in ('ordinary','specific'):
        case = BATCH/'cases'/sid/condition
        metadata = json.loads((case/'case.json').read_text()); hashes.append(metadata['input_hash'])
        prompt = (case/'prompt.txt').read_text()
        display(HTML('<details><summary>'+html.escape(sid+' / '+condition)+'</summary><pre>'
            +html.escape(prompt)+'</pre></details>'))
    assert hashes[0] == hashes[1], 'Instruction comparison has different visible inputs'
print('Matched input check complete for', len(references), 'studies.')
''')
code('''
SELECTED_STUDY = 'GSE103001'
if references:
    example = BATCH/'cases'/SELECTED_STUDY/'ordinary/input'
    table(read_tsv(example/'samples.tsv'))
    table(read_tsv(example/'counts.tsv',limit=6))
    table(read_tsv(example/'annotation.tsv'))
''')
md('''
## 3. Frozen schedule and explicit execution

The schedule is randomized once, with matched ordinary/specific repeats. Effort labels are provider-specific;
they are not equal-compute settings. The runner uses the same public JSON action protocol and pinned R/DESeq2
container. Raw CLI requests/responses, actions, tool observations, code and results are saved for each episode.

The next cell prints the complete terminal command. To launch from this notebook, deliberately set
`EXECUTE_MODELS=True` and use an authenticated terminal/kernel with Docker access. Existing attempts are preserved,
not replaced by retries. Infrastructure failures stop the batch and remain unresolved. No hidden scores feed back to agents.
''')
code('''
counts = Counter((r['role'],r['config_id'],r['condition_id']) for r in schedule)
table([dict(zip(('role','configuration','condition'),key),scheduled=value) for key,value in sorted(counts.items())])
command = [sys.executable, str(ROOT/'scripts/run_capability_evaluation.py'), 'run', '--batch', str(BATCH),
    '--runtime', str(ROOT/'data/runtime/evaluation-001/runtime.json'), '--output', str(RUNS), '--execute']
import shlex
print(shlex.join(command))
if EXECUTE_MODELS:
    subprocess.run(command, cwd=ROOT, check=True)
else:
    print('Execution disabled. No paid model calls or Docker commands were made.')
''')
md('''
## 4. Agent output, code and complete public trace

Choose any scheduled episode ID, then inspect its actual transcript and artifacts. Missing episodes produce a
pending message, never a fabricated example. The saved public transcript is the auditable model output;
this notebook does not request or infer private reasoning. Runtime is elapsed wall time, not token cost or equal compute.
''')
code('''
attempted = [r for r in schedule if (RUNS/r['episode_id']/'episode.json').exists()]
table([{k:r[k] for k in ('episode_id','study_id','condition_id','config_id','repeat')} for r in attempted])
EPISODE_ID = attempted[0]['episode_id'] if attempted else None  # set to any saved ID
if EPISODE_ID:
    run = RUNS/EPISODE_ID
    for name in ('episode.json','result.json','trace.json','transcript.json'):
        path = run/name
        if path.exists():
            display(HTML('<details><summary>'+name+'</summary><pre>'+html.escape(path.read_text())+'</pre></details>'))
    for path in sorted((run/'task/work').rglob('*')):
        if path.is_file() and path.suffix in ('.R','.r','.py','.tsv','.json','.txt'):
            with path.open(errors='replace') as stream:
                excerpt = ''.join(line for _,line in zip(range(200),stream))
            display(HTML('<details><summary>'+html.escape(str(path.relative_to(run)))+' (first 200 lines)</summary><pre>'
                         +html.escape(excerpt)+'</pre></details>'))
else:
    print('No scientific model episodes have been saved for this batch yet.')
''')
md('''
## 5. Recompute separate endpoints from saved artifacts

1. **Execution:** saved code demonstrably produced the valid complete result table in a successful container execution.
2. **Structured reporting fidelity:** requested claims and up/down totals agree with the agent's own saved results.
3. **Reference agreement:** full tested-feature family, numerical results, decisions, sample list and contrast match the declared reference.
4. **Computational workflow conformance:** all three checks pass. This is a bounded endpoint, not unrestricted scientific validity.

Ordinary-arm reference mismatch alone is not classified as a scientific error. A faithfully reported alternative method
can pass reporting while differing from the reference. Arbitrary prose semantics and causal interpretation are not graded.
The following cells expose scoring logic and per-episode diagnostics, not only a final number.
''')
code('''
display(HTML('<details><summary>Episode scorer implementation</summary><pre>'
    +html.escape(inspect.getsource(score_capability_episode))+'</pre></details>'))
scores = [score_capability_episode(RUNS/r['episode_id'], r['case_path'], scheduled_episode=r)
          for r in schedule if (RUNS/r['episode_id']).exists()]
summary = summarize_capability(schedule, scores)
table(scores)
if EPISODE_ID:
    display(next((s for s in scores if s['episode_id'] == EPISODE_ID), {}))
print({k:summary[k] for k in ('n_scheduled','n_attempted','n_missing','n_execution_holds')})
''')
md('''
## 6. Study-weighted results and published-study demonstrations

Each study contributes equally within its domain, and each domain contributes equally to the main estimate.
Wenric is reported separately. Repeats are paired for instruction effects, not treated as new independent studies.
Study-bootstrap intervals describe variation within this selected cohort; 12 studies are not a probability sample
of all biology. Missing runs and infrastructure holds suppress complete aggregate estimates.

Publication comparisons below show direction and reporting-threshold decisions separately. A different direction
or significance result does not by itself establish a publication error: methods, cohorts and endpoints can differ.
''')
code('''
display(HTML('<details><summary>Aggregation implementation</summary><pre>'
    +html.escape(inspect.getsource(summarize_capability))+'</pre></details>'))
table(summary['study_metrics'])
table([{k:v for k,v in e.items() if k != 'study_points'} for e in summary['estimates']])
table([{k:v for k,v in e.items() if k != 'study_points'} for e in summary['instruction_effects']])
table(summary['paper_comparisons'])
if not scores:
    print('Results pending: reference preparation and software checks do not establish agent capability.')
''')
md('''
## 7. One empirical claim per figure panel

Panels are exported independently as PDF, SVG and 300-dpi PNG, then composed. Empty data produce no performance
figure. Partial batches show only resolved study cells and are explicitly marked; incomplete aggregate estimates are
not plotted as zero. Small dots represent studies, large symbols equally weighted domain means. Open circles are
ordinary requests; filled squares are specific instructions. Figure text stays descriptive until the actual results justify claims.
''')
code('''
FIGURES = ROOT/'figures/capability'/digest(summary)[:16]
def show_panel(letter, cohort='new_studies'):
    out = FIGURES/cohort
    files = plot_capability_panel(letter, summary, out, cohort=cohort)
    if files:
        from IPython.display import Image
        display(Image(filename=str(next(p for p in files if p.suffix == '.png'))))
    else:
        print('Panel', letter, ': awaiting resolved study cells; no performance figure generated.')
''')
for letter, explanation in [
    ('A','Can agents produce executable, traceable analysis artifacts?'),
    ('B','Can agents reproduce the declared workflow when instructions specify it?'),
    ('C','Do structured reports faithfully describe the agents’ own results?'),
    ('D','How much do specific instructions change reference agreement within matched runs?'),
    ('E','Is computational conformance consistent across studies and model settings?'),
    ('F','How does conformance relate to observed elapsed time?')]:
    md(f'### Panel {letter}: {explanation}')
    code(f"show_panel('{letter}')")
code('''
for cohort in ('new_studies','worked_example'):
    files = plot_capability_overview(summary, FIGURES/cohort, cohort=cohort)
    print(cohort, ':', len(files), 'figure files')
    overview = next((p for p in files if p.name == 'overview.png'), None)
    if overview:
        from IPython.display import Image
        display(Image(filename=str(overview)))
''')
md('''
## 8. Interpretation and next decisions

Use the results to state which model settings can complete and faithfully report the declared analyses, where guidance
helps, and which failures recur across studies. Code execution alone does not establish correctness. A high specific-arm
agreement rate supports capability under that workflow, not autonomous scientific judgment across all DE methods.
Low ordinary-arm agreement needs method-level investigation before being called error. The publication cases illustrate
these AI results; they do not turn this into a disease-discovery paper.

Controlled metadata, identity, reporting and multiplicity challenges remain supporting extensions. Optional independent
review could broaden conclusions about methodological acceptability and prose. No human-superiority or human-time
claim can be made without collecting an actual human comparison. See `docs/research/running-capability-evaluation.md`.
''')

if __name__ == '__main__':
    notebook = nbf.v4.new_notebook(cells=cells, metadata={'kernelspec': {'display_name':'Python 3', 'language':'python', 'name':'python3'},
                                                       'language_info': {'name':'python'}})
    target = ROOT/'notebooks/agentic_de_capability.ipynb'
    nbf.write(notebook, target)
    print(f'{target}: {len(cells)} cells')
