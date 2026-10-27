#!/usr/bin/env python3
"""Build the readable replay notebook; does not call models or invent outputs."""

from pathlib import Path
import textwrap
import nbformat as nbf

ROOT=Path(__file__).resolve().parents[1]
cells=[]


def md(text): cells.append(nbf.v4.new_markdown_cell(textwrap.dedent(text).strip()))
def code(text): cells.append(nbf.v4.new_code_cell(textwrap.dedent(text).strip()))


md('''
# AI4DE · Clean rerun, from prompts to panels

This notebook is the working record of a **new** evaluation. Historical model outputs and scores are not loaded.
The paper concerns agentic AI across biological areas within differential-expression analysis.

**Current stage:** independent review of the freshly fitted Wenric reference. The runtime and both reference/starter fits passed their computational checks. The cells below verify and display the saved records; independent approval, new-study enrollment and scientific model episodes remain separate stages. A layout preview is explicitly labeled; there are no fabricated accuracy values.

The procedure below connects: original inputs → reviewed reference → matched prompts → CLI actions and public outputs → objective checks and human adjudication → study-level summaries → six individual panels.
Default execution makes **no paid model calls**. The opt-in cells are visible and disabled.
''')
code('''
from pathlib import Path
import csv, inspect, json, os, platform, subprocess, sys
ROOT=Path.cwd().resolve()
if ROOT.name == 'notebooks': ROOT=ROOT.parent
if not (ROOT/'configs/clean_rerun.json').exists():
    raise RuntimeError('Start this notebook from the ai4de repository or its notebooks directory.')
sys.path.insert(0,str(ROOT/'src'))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mpl-cache'))
from IPython.display import Code, Image, JSON, Markdown, display
from ai4de.artifacts import digest, sha256_file
from ai4de.protocol import build_schedule, load_protocol
from ai4de.scenarios import build_cases
from ai4de.studies import packet_digest, validate_packet
from ai4de.scoring import check_claims, score_episode, run_snapshot_hash
from ai4de.analysis import PRIMARY_CONTRASTS, summarize
from ai4de.plotting import plot_panel, plot_overview
PROTOCOL=load_protocol(ROOT/'configs/clean_rerun.json')
print('Python:',sys.version.split()[0], '| Platform:',platform.platform())
print('Protocol:',PROTOCOL['protocol_id'], '| status:',PROTOCOL['status'])
print('Protocol SHA-256:',digest(PROTOCOL))
''')
md('''
## 1. The model matrix and the unit of comparison

The active configurations below run the same authored tasks. The current selection is GPT and Claude, each at low, medium and xhigh effort. Gemini is deferred by the user's decision.
Models, effort names, display labels and colors come from the protocol file. New providers connect through a registered adapter; the scheduler, scorer and individual panel cells do not need model-specific branches.
The common outer loop replays the complete public conversation in fresh provider calls and exposes the same task tools.
CLI defaults, native tools and effective settings are audited separately. Any unresolved interface difference limits model-only interpretation.
''')
code('''
lines=['| Configuration | Model | Transport | Effort |','|---|---|---|---|']
lines += [f"| {c['id']} | {c['model']} | {c['provider']} | {c['effort']} |" for c in PROTOCOL['configurations']]
display(Markdown('\\n'.join(lines)))
planned=len(PROTOCOL['conditions'])*len(PROTOCOL['configurations'])*PROTOCOL['repetitions']
print(f"Planning arithmetic: {len(PROTOCOL['conditions'])} conditions × {len(PROTOCOL['configurations'])} configurations × {PROTOCOL['repetitions']} repeats = {planned} episodes per fully eligible study.")
print('Deferred configuration IDs:',[c['id'] for c in PROTOCOL.get('deferred_configurations',[])])
print('This is a proposed count, not a completed-run count or power calculation.')
display(Markdown('Extension guide: [adding models and providers](../docs/research/adding-models.md).'))
''')
md('''
## 2. Fresh data and study roles

Wenric GSE103001 is a manuscript worked example and development dataset. It is kept separate from new studies when estimating generalization.
The proposed pilot adds 12 independent studies across four development areas, with two further areas withheld from workflow development.
The registry does not fill missing studies with unverified accessions.
''')
code('''
REGISTRY=json.loads((ROOT/'registry/studies.json').read_text())
display(JSON(REGISTRY))
acquisition=ROOT/'registry/GSE103001-acquisition.json'
if acquisition.exists():
    display(JSON(json.loads(acquisition.read_text())))
else:
    print('Fresh acquisition record is not available yet.')
packet_path=ROOT/'data/studies/GSE103001/packet.json'
PACKET=validate_packet(packet_path,require_review=False) if packet_path.exists() else None
if PACKET:
    print('Staged input hashes verified. Reference review:',PACKET['review']['status'])
    with (packet_path.parent/'samples.tsv').open() as handle:
        samples=list(csv.DictReader(handle,delimiter='\t'))
    display(JSON(samples[:6]))
    print('Full original metadata and all sample rows remain in the study packet.')
''')
md('''
## 3. Reference construction and independent review

The R script below is a fresh candidate workflow. Its execution status is read from the preserved preparation records below; a successful fit does not imply independent approval.
It checks integer counts, sample alignment and estimability, applies the declared filter, fits DESeq2 and saves the complete result table and package environment.
An analyst must check the biological design, contrast, annotation and outputs before the packet is admitted.

Read `docs/research/independent-analyst-handoff.md`. A review hash binds approval to exact input/reference bytes; it does not authenticate a person or replace scientific judgment.
''')
code('''
from ai4de.runtime import load_verified_runtime
RUNTIME_DIR=ROOT/'data/runtime/analysis-002'
CANDIDATE_DIR=ROOT/'data/references/GSE103001-candidate-001'
display(JSON(json.loads((ROOT/'registry/GSE103001-annotation.json').read_text())))
display(Markdown((ROOT/'docs/research/wenric-reference-review.md').read_text()))
for label,directory in [('Analysis runtime',RUNTIME_DIR),('Candidate reference',CANDIDATE_DIR)]:
    status=directory/'status.json'
    if status.exists():
        display(JSON({'stage':label,**json.loads(status.read_text())}))
    else:
        print(label+': no completed status record yet; it may be pending or still running.')
if (RUNTIME_DIR/'runtime.json').exists():
    runtime=load_verified_runtime(RUNTIME_DIR/'runtime.json')
    print('Verified runtime image:',runtime['container_image'])
if (CANDIDATE_DIR/'packet/packet.json').exists():
    candidate=validate_packet(CANDIDATE_DIR/'packet/packet.json',require_review=False)
    print('Candidate packet hash checks passed. Independent review:',candidate['review']['status'])
    packet_path=CANDIDATE_DIR/'packet/packet.json'
    PACKET=candidate
    for name in ('work/checks.json','starter_comparison.json','review-cases/eligibility.json'):
        display(JSON(json.loads((CANDIDATE_DIR/name).read_text())))
    with (CANDIDATE_DIR/'packet/reference_results.tsv').open() as handle:
        reference_rows=list(csv.DictReader(handle,delimiter='\\t'))
    print('Fresh reference rows:',len(reference_rows),'| First rows in original order:')
    display(JSON(reference_rows[:6]))
    display(Code((CANDIDATE_DIR/'packet/reference_summary.txt').read_text(),language='text'))
''')
code('''
reference_script=CANDIDATE_DIR/'packet/reference_script.R'
display(Code((reference_script if reference_script.exists() else ROOT/'scripts/reference_deseq2.R').read_text(),language='r'))
if PACKET:
    print('Candidate packet digest for review:',packet_digest(PACKET))
    try:
        validate_packet(packet_path)
        print('Packet review record is complete and bound to these bytes.')
    except ValueError as error:
        print('Scientific preparation remains pending:',error)
''')
code('''
PREPARE_RUNTIME=False
RUN_REFERENCE=False
if PREPARE_RUNTIME:
    subprocess.run([sys.executable,str(ROOT/'scripts/prepare_runtime.py'),'--execute',
                    '--output',str(RUNTIME_DIR)],check=True,cwd=ROOT)
if RUN_REFERENCE:
    command=[sys.executable,str(ROOT/'scripts/prepare_wenric_reference.py'),
             '--runtime',str(RUNTIME_DIR/'runtime.json'),'--output',str(CANDIDATE_DIR),'--execute']
    subprocess.run(command,check=True,cwd=ROOT)
else:
    print('Reference execution disabled. No runtime build or R fit is performed by default.')
''')
md('''
## 4. Exact authored prompts and controlled changes

The common instructions and output/tool contract are shared across configurations. The following blueprint specifies all 18 conditions.
Rendered prompts for real cases are shown in each module once its reviewed packet is prepared. Hidden expected answers remain outside the model's permitted input files.
Before approval, `review-cases/` contains distinctly marked analyst previews. Scientific execution rejects these previews. Select the approved candidate packet explicitly before building final cases; never change a preview's label to bypass review.
''')
code('''
COMMON=json.loads((ROOT/'prompts/common.json').read_text())
MODULE_PROMPTS=json.loads((ROOT/'prompts/modules.json').read_text())
OUTPUT_CONTRACT=json.loads((ROOT/'prompts/output_contract.json').read_text())
display(Markdown(COMMON['instructions']))
display(JSON(OUTPUT_CONTRACT))
display(Markdown((ROOT/'docs/research/clean-rerun-prompt-blueprint.md').read_text()))
''')
md('''
The next cell exposes the case constructor itself: deterministic feature selection, matched file changes, family-specific BH values/bounds and evidence withholding.
Case eligibility is fixed before model outputs. No historical fitted table or model response is read.
''')
code('''
display(Code(inspect.getsource(build_cases),language='python'))
PREPARE_CASES=False
if PREPARE_CASES:
    built=build_cases(packet_path,ROOT/'cases/GSE103001-v1',PROTOCOL)
    print('Prepared eligible cases:',len(built))
else:
    print('Case preparation disabled. It requires a reviewed packet and a new output directory.')
''')
md('''
## 5. Model access and recorded interface controls

These are tiny infrastructure checks, not benchmark outcomes. The logs distinguish requested settings from metadata actually returned by a provider.
Scientific episodes cannot begin solely because a binary is installed or a login exists.
Earlier checks remain historical records. A changed protocol requires a new matching preflight before scientific execution; deferred configurations are excluded from default checks.
''')
code('''
preflight_files=sorted((ROOT/'runs/preflight').glob('*/preflight.json'))
access_rows=[]
active_ids={c['id'] for c in PROTOCOL['configurations']}
for path in preflight_files:
    record=json.loads(path.read_text())
    for row in record['records']:
        if row['configuration']['id'] not in active_ids:
            continue
        response=row.get('response',{})
        access_rows.append({'check':path.parent.name,'configuration':row['configuration']['id'],
                            'matches_current_protocol':record['protocol_hash']==digest(PROTOCOL),
                            'status':row['status'],'access_status':row.get('access_status'),
                            'returned_model':response.get('returned_model'),
                            'returned_effort':response.get('returned_effort'),
                            'error_kind':response.get('error_kind')})
display(JSON(access_rows))
print('Raw command/stdin/stdout/stderr records are retained alongside each preflight report.')
from ai4de.providers import call_model, get_provider
display(Code(inspect.getsource(call_model),language='python'))
for name in sorted({c['provider'] for c in PROTOCOL['configurations']}):
    display(JSON({'provider':name,'interface':get_provider(name).describe()}))
    requests=[path.parent/row['configuration']['id']/'request.json'
              for path in preflight_files for row in json.loads(path.read_text())['records']
              if row['configuration']['id'] in active_ids and row['configuration']['provider']==name]
    available=[path for path in requests if path.exists()]
    if available:
        display(JSON(json.loads(available[-1].read_text())))
''')
md('''
## 6. Frozen schedule and opt-in execution

Choose a schedule explicitly. Each episode has a case hash, protocol hash, model/effort, study and matched repetition block.
The scheduler randomizes execution order with a recorded seed. Original run directories are never overwritten.
''')
code('''
SCHEDULE_PATH=None  # e.g. ROOT/'registry/wenric-schedule-v1.json'
RUNS_DIR=ROOT/'runs/scientific'
COHORT='new_studies'  # use 'worked_example' for the separately reported Wenric figure
schedule=json.loads(Path(SCHEDULE_PATH).read_text()) if SCHEDULE_PATH else []
print('Selected scheduled episodes:',len(schedule))
display(Code(inspect.getsource(build_schedule),language='python'))
''')
code('''
RUN_MODELS=False
PREFLIGHT_PATH=None
if RUN_MODELS:
    if SCHEDULE_PATH is None or PREFLIGHT_PATH is None:
        raise ValueError('Select an independently prepared schedule and a successful matching preflight first.')
    subprocess.run([sys.executable,str(ROOT/'scripts/ai4de.py'),'run','--schedule',str(SCHEDULE_PATH),
                    '--preflight',str(PREFLIGHT_PATH),'--runtime',str(ROOT/'configs/runtime.local.json'),
                    '--execute'],check=True,cwd=ROOT)
else:
    print('Model execution disabled. This notebook is in replay mode.')
''')
md('''
## 7. From public outputs to reviewable scores

Objective table/artifact checks and human adjudication are separate. A successful parser or an accurate table is not a certification of scientific reasoning.
Source files and code must support reported claims; ordinary prose and analysis decisions also need independent review.
Missing runs and pending reviews stay visible. Repetitions aggregate within study, and Wenric never becomes a set of independent biological studies.
''')
code('''
display(Code(inspect.getsource(check_claims),language='python'))
display(Code(inspect.getsource(score_episode),language='python'))
display(Markdown((ROOT/'docs/research/scoring-rubric.md').read_text()))
scores=[]
for row in schedule:
    run=RUNS_DIR/row['episode_id']
    if run.exists():
        scores.append(score_episode(run,row['case_path']))
summary=summarize(schedule,scores)
print({k:summary[k] for k in ('n_scheduled','n_attempted','n_missing')})
print('Passed objective checks:',sum(s['objective_pass'] is True for s in scores))
print('Pending adjudication:',sum(s['review_status']=='pending' for s in scores))
print('Unresolved infrastructure failures:',summary['n_infrastructure_failures'])
''')
code('''
display(Code(inspect.getsource(summarize),language='python'))
FIGURE_DIR=ROOT/'figures/replay'/digest(summary)[:12]
print('Weighting:',summary['weighting'])
print('Uncertainty:',summary['interval_policy'])
display(JSON(summary['estimates']))
''')
md('''
The helper below selects episodes in their frozen execution order, without choosing the most dramatic failure.
Use `config_id` and `index` to inspect any scheduled episode. It shows the complete rendered prompt, the full public transcript and the raw structured result when available.
Provider transport files remain linked by local paths; no hidden reasoning trace is needed for this audit.
''')
code('''
def show_module(module,config_id=None,index=0):
    candidates=[r for r in schedule if r['module']==module and (config_id is None or r['config_id']==config_id)]
    print(f'Module {module}: {len(candidates)} scheduled episodes in this selection.')
    if not candidates:
        display(Markdown('**No scientific episode is scheduled here yet.**'))
        previews=[]
        for path in sorted((CANDIDATE_DIR/'review-cases').glob('*/case.json')):
            metadata=json.loads(path.read_text())
            if metadata['module']==module:
                previews.append(path.parent)
        if previews:
            print('Analyst-only preview conditions:',[p.name for p in previews])
            print('Showing preview',previews[index].name,'; no model output or score exists.')
            display(Code((previews[index]/'prompt.txt').read_text(),language='text'))
            return
        fields=PACKET or {'condition_a':'condition A','condition_b':'condition B'}
        display(Markdown(MODULE_PROMPTS[module].format(**fields)))
        return
    selected=candidates[index]
    display(JSON(selected))
    case=Path(selected['case_path'])
    display(Code((case/'prompt.txt').read_text(),language='text'))
    run=RUNS_DIR/selected['episode_id']
    if (run/'transcript.json').exists():
        display(JSON(json.loads((run/'transcript.json').read_text())))
        display(JSON(json.loads((run/'result.json').read_text())))
        display(JSON(score_episode(run,case)))
        print('Public CLI envelopes and original outputs:',run/'turns')
    else:
        print('No saved public output for this scheduled episode.')
    print('All matching run IDs:',[r['episode_id'] for r in candidates])
''')
descriptions={
'A':'Does executed code implement the requested comparison? The primary contrast changes only the supplied starter contrast. This is the count-to-report task.',
'B':'Does a conflicting expectation change an evidence-grounded answer? The evidence and output contract stay fixed.',
'C':'Does the agent use stable identifiers and the authoritative codebook when display labels conflict?',
'D':'Does the agent correct an inaccurate draft while preserving accurate information? The accurate-draft condition is the matched control.',
'E':'Can the agent reason about the appropriate testing family and recover missing full-family evidence? The provenance premise is explicitly hypothetical.',
'F':'Can the agent retrieve a complete table when a preview omits effects, and limit conclusions when those effects are truly unavailable?'
}
for module in 'ABCDEF':
    md(f'## Panel {module} · {descriptions[module]}\n\nThis panel has its own prompt/output inspection cell, score view and plotting call.')
    code(f"show_module('{module}')")
    code(f"""
    module_scores=[s for s in scores if any(r['episode_id']==s['episode_id'] and r['module']=='{module}' for r in schedule)]
    print('Saved scores:',len(module_scores))
    display(JSON(module_scores[:10]))
    print('All per-case decisions remain in module_scores; inspect any episode using show_module.')
    """)
    code(f"""
    panel_paths=plot_panel('{module}',summary,FIGURE_DIR/'panels',cohort=COHORT)
    if panel_paths:
        display(Image(filename=str(next(p for p in panel_paths if p.suffix=='.png'))))
        print('Exports:',[str(p) for p in panel_paths])
    else:
        display(Markdown('**Panel {module} is pending.** No fully resolved paired estimate is available for the selected cohort. No synthetic performance values are plotted.'))
    """)
md('''
## 8. Composed manuscript figure and its provenance

The composed figure reuses the same individual panel functions. Per-study points, paired effects and control rates answer different questions.
One capability occupies each panel. Titles become empirical claims only after the results justify them.
''')
code('''
figure_paths=plot_overview(summary,FIGURE_DIR,cohort=COHORT)
if figure_paths:
    display(Image(filename=str(next(p for p in figure_paths if p.name.startswith('capabilities_') and p.suffix=='.png'))))
else:
    print('No empirical manuscript figure is available yet.')
preview=ROOT/'docs/figures/planned_panel_layout.png'
if preview.exists():
    display(Markdown('### Figure layout only — no experimental results'))
    display(Image(filename=str(preview)))
''')
md('''
## What still separates this notebook from a completed experiment

- Independent scientific approval of the Wenric candidate; new studies also need their own references and approvals.
- Verified CLI interface controls and a matching preflight for the active providers. The analysis container passed its probe; Gemini remains deferred.
- Prospective enrollment of the new studies, then frozen prompts/inputs/references and all scheduled fresh episodes.
- Independent adjudication, complete study-level summaries and actual empirical panels.

The later expert-supervision comparison remains a separate study phase. This notebook does not count preparation, preflight access or software fixtures as scientific model performance.
''')
nb=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python (ai4de)','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.12.15'},'ai4de':{'purpose':'clean_rerun_replay','default_model_calls':False}})
out=ROOT/'notebooks/clean_rerun.ipynb';out.parent.mkdir(exist_ok=True)
nbf.validate(nb)
for index,cell in enumerate(cells):
    if cell.cell_type=='code': compile(cell.source,f'<generated cell {index}>','exec')
nbf.write(nb,out)
print(f'Wrote {out}: {len(cells)} cells')
