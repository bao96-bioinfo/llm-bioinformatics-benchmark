"""Read saved AI4DE results and draw all 31 manuscript figures. No model or R calls."""
from collections import Counter, defaultdict
import csv
import hashlib
import html
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from IPython.display import HTML, Image, display

from instruction_study.numerics import read_table
from robustness_covariate.notebooks import load_reviewed_evidence

ARMS = ['general', 'specific', 'specific_covariate']
ARM_NAMES = ['General', 'Specific', 'Specific + covariate']
ROBUST_ARMS = ['ordinary', 'specific', 'specific_covariate']
CONFIGS = ['sol-low', 'sol-medium', 'sol-xhigh', 'opus-low', 'opus-medium', 'opus-xhigh']
CONFIG_NAMES = ['GPT low', 'GPT medium', 'GPT xhigh', 'Opus low', 'Opus medium', 'Opus xhigh']
INITIAL_STUDIES = ['GSE194273', 'GSE322686', 'GSE218522']
FIELDS = ['log2_fold_change', 'p_value', 'adjusted_p_value']
FIELD_NAMES = ['Effect size', 'Raw p-value', 'Adjusted p-value']

# Calm, consistent, colorblind-safe publication palette
INK = '#1e293b'
MUTED = '#64748b'
LIGHT_GRAY = '#cbd5e1'
GRID_GRAY = '#e2e8f0'
ARM_COLORS = ['#4e79a7', '#d9822b', '#1f8a70']
COLORS = ARM_COLORS  # backward compatibility
PUB_COLOR = '#64748b'
BEFORE_COLOR = '#d9822b'
CTRL_COLOR = '#7c3aed'
AGENT_COLOR = '#1f8a70'
LOST_COLOR = '#c0392b'
GAINED_COLOR = '#1f8a70'
WARN_COLOR = '#b45309'
HIGHLIGHT_COLOR = '#c0392b'
IDENTICAL_COLOR = '#2563eb'
MODEL_COLORS = {
    'sol-low': '#93b5d6',
    'sol-medium': '#4e79a7',
    'sol-xhigh': '#1d4f7c',
    'opus-low': '#eb9d7a',
    'opus-medium': '#d96b3d',
    'opus-xhigh': '#9e3315',
}

IDENTICAL_DEG_STUDIES = {
    'GSE111016', 'GSE263570', 'GSE207593', 'GSE216264', 'SHCHUKINA2021_MONOCYTE'
}

CASE_ORDER = [
    # 7 repeated biological units / pairing studies
    'GSE52778', 'GSE134901', 'GSE58434', 'GSE130443',
    'CELIAC2021_TCELL', 'GSE223796', 'GSE266132',
    # 6 demographic / tissue-handling studies
    'GSE159984_ROY2025', 'SRP456327', 'GSE130036',
    'GSE221178', 'GSE95243', 'SPEAQEASY2021',
]

CASE_SHORT_ORIG = {
    'GSE52778': 'Cuffdiff: ~condition',
    'GSE134901': 'Cuffdiff: ~condition',
    'GSE58434': 'Cuffdiff: ~condition',
    'GSE130443': 'Cuffdiff: ~condition',
    'GSE159984_ROY2025': 'edgeR: ~condition',
    'SRP456327': 'DESeq2: ~condition',
    'GSE130036': 'sleuth: ~condition',
    'GSE221178': 'edgeR: ~group',
    'GSE95243': 'DESeq2: ~condition',
    'CELIAC2021_TCELL': 'DESeq2: ~timepoint',
    'GSE223796': 'edgeR: ~tissue + proc + prod + PCR',
    'GSE266132': 'DESeq2: ~geno_by_time',
    'SPEAQEASY2021': 'limma-voom: ~Dx + PC + region + dupCor(donor)',
}

CASE_SHORT_CTRL = {
    'GSE52778': 'DESeq2: + donor',
    'GSE134901': 'DESeq2: + donor',
    'GSE58434': 'DESeq2 (no replace): + donor',
    'GSE130443': 'DESeq2: + donor',
    'GSE159984_ROY2025': 'DESeq2 (no mask): source + sex + age',
    'SRP456327': 'DESeq2: + age only',
    'GSE130036': 'DESeq2: + age + sex',
    'GSE221178': 'edgeR recon: + age + sex + PMI',
    'GSE95243': 'DESeq2 (fixed filter): + sex',
    'CELIAC2021_TCELL': 'DESeq2: + cell_line',
    'GSE223796': 'edgeR recon: + mouse (PCR kept)',
    'GSE266132': 'DESeq2 (orig norm): + donor (converged)',
    'SPEAQEASY2021': 'limma-voom (fixed wts/cor): + age',
}

CASE_HIGHLIGHT_GENES = {
    'GSE52778': ['CRISPLD2'],
    'GSE134901': ['IER3'],
    'GSE58434': ['CYP24A1', 'CCL2', 'CCL13', 'CXCL12'],
    'GSE130443': ['CAP2', 'B2M', 'MIR10393'],
    'GSE159984_ROY2025': ['IAPP', 'PAX4', 'SLC2A2', 'FFAR4', 'SFRP4', 'IL7R', 'PTGER2'],
    'SRP456327': ['TNFSF12'],
    'GSE130036': [],
    'GSE221178': [],
    'GSE95243': ['SCG3', 'NEGR1', 'KCTD13', 'IRS1', 'TCF7L2', 'STX1B', 'SBK1'],
    'CELIAC2021_TCELL': [],
    'GSE223796': [],
    'GSE266132': [],
    'SPEAQEASY2021': ['NR1D1', 'ZIM2'],
}


def read_json(path):
    return json.loads(Path(path).read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def style():
    plt.rcParams.update({
        'font.size': 10,
        'axes.titlesize': 11,
        'axes.titleweight': 'bold',
        'axes.labelsize': 10,
        'axes.edgecolor': '#334155',
        'axes.linewidth': 0.8,
        'axes.spines.top': False,
        'axes.spines.right': False,
        'figure.facecolor': 'white',
        'axes.facecolor': 'white',
        'xtick.color': INK,
        'ytick.color': INK,
        'text.color': INK,
        'pdf.fonttype': 42,
        'mathtext.default': 'regular',
    })


def load_evidence(root):
    root = Path(root)
    summary = read_json(root / 'results/publication-scaleup/summary.json')
    receipt = read_json(root / 'build/publication-scaleup100-completion.json')
    snapshot = read_json(root / 'analysis/manuscript/source-snapshot.json')
    for relative, sha in snapshot['source_hashes'].items():
        if relative == 'notebooks/02_published_studies.ipynb':
            relative = snapshot['archive']
        if digest(root / relative) != sha:
            raise ValueError('Saved evidence changed: ' + relative)
    instructions = read_json(root / 'results/instruction-study/assessment-001/records.json')
    repeat_pairs = read_json(root / 'results/instruction-study/assessment-001/repeat_pairs.json')
    all_records = []
    cached = {}
    for paper in summary['publications']:
        if 'batch' in paper:
            assessment = f"results/publication-scaleup/{paper['batch']}/assessment/records.json"
            release = f"data/publication-scaleup/{paper['batch']}/release"
        else:
            assessment = paper['assessment']
            family = assessment.split('/')[1]
            release = 'data/' + family + ('/release-002' if family == 'instruction-study' else '/release-001')
        if assessment not in cached:
            cached[assessment] = read_json(root / assessment)
        records = [
            r for r in cached[assessment]
            if r['study_id'] == paper['study_id'] and r['condition_id'] == 'specific_covariate'
        ]
        for record in records:
            record = dict(
                record,
                doi=paper['doi'],
                title=paper['title'],
                assessment_path=assessment,
                release_path=release,
                covariate_issue=paper['covariate_issue'],
            )
            publication_path = root / release / 'private' / paper['study_id'] / 'publication.tsv'
            correction = root / 'results/covariate-validation/source-corrections-001' / paper['study_id'] / 'publication.tsv'
            if correction.is_file():
                publication_path = correction
            record['publication_path'] = str(publication_path.relative_to(root))
            if digest(root / record['table_path']) != record['table_sha256']:
                raise ValueError('Agent table changed: ' + record['episode_id'])
            all_records.append(record)
    selected = [r for r in all_records if r['config_id'] == 'opus-xhigh' and r['repeat'] == 1]
    if len(all_records) != 187 or len({r['episode_id'] for r in all_records}) != 187:
        raise ValueError('Expected 187 unique publication comparisons')
    if len(selected) != 100 or len({r['doi'].lower() for r in selected}) != 100:
        raise ValueError('Expected one fixed-setting analysis for every publication')
    robust, decisions = load_reviewed_evidence(
        root / 'results/robustness/covariate-assessment-001/assessment.json.gz',
        root / 'results/robustness/covariate-independent-review-001',
    )
    cases = read_json(root / 'analysis/manuscript/covariate-cases.json')
    if {c['study_id'] for c in cases} != set(receipt['confirmed_issue_studies']):
        raise ValueError('The case list differs from the independent review')
    # Order cases into repeated-unit (7) then demographic/handling (6)
    case_map = {c['study_id']: c for c in cases}
    ordered_cases = [case_map[s] for s in CASE_ORDER if s in case_map]
    return dict(
        root=root,
        summary=summary,
        receipt=receipt,
        snapshot=snapshot,
        instructions=instructions,
        repeat_pairs=repeat_pairs,
        robustness=robust,
        robustness_decisions=decisions,
        all_publication_records=all_records,
        publication_records=selected,
        cases=ordered_cases,
    )


def table(rows, title=None):
    if not rows:
        display(HTML('<p>No comparable observations.</p>'))
        return
    def cell(value):
        if value is None:
            return 'Not assessed'
        if isinstance(value, (float, np.floating)):
            return f'{value:.5g}'
        return html.escape(str(value))
    cols = list(rows[0])
    body = '<table><thead><tr>' + ''.join('<th>' + html.escape(c) + '</th>' for c in cols) + '</tr></thead><tbody>'
    for row in rows:
        body += '<tr>' + ''.join('<td>' + cell(row[c]) + '</td>' for c in cols) + '</tr>'
    body += '</tbody></table>'
    if title:
        body = '<details><summary>' + html.escape(title) + '</summary>' + body + '</details>'
    display(HTML(body))


def details(title, text):
    if not isinstance(text, str):
        text = json.dumps(text, indent=2, ensure_ascii=False)
    display(HTML(
        '<details><summary>' + html.escape(title) + '</summary>'
        '<pre style="white-space:pre-wrap">' + html.escape(text) + '</pre></details>'
    ))


def show(fig, root, name):
    folder = Path(root) / 'figures/manuscript'
    folder.mkdir(parents=True, exist_ok=True)
    for suffix in ['png', 'pdf']:
        fig.savefig(folder / (name + '.' + suffix), dpi=160, bbox_inches='tight')
    stream = io.BytesIO()
    fig.savefig(stream, format='png', dpi=160, bbox_inches='tight')
    display(Image(data=stream.getvalue()))
    plt.close(fig)


# ---------------------------------------------------------------------------
# Metadata & classification helpers for the 100 matched publications
# ---------------------------------------------------------------------------

def _load_spec(root, record):
    spec_path = Path(root) / record['release_path'] / 'private' / record['study_id'] / 'spec.json'
    return read_json(spec_path) if spec_path.exists() else {}


def _load_samples(root, record):
    sample_path = Path(root) / record['release_path'] / 'cases' / record['study_id'] / 'specific_covariate/input/samples.tsv'
    if not sample_path.exists():
        sample_path = Path(root) / record['release_path'] / 'cases' / record['study_id'] / 'general/input/samples.tsv'
    if not sample_path.exists():
        return []
    with sample_path.open() as handle:
        return list(csv.DictReader(handle, delimiter='\t'))


def _classify_software(record, spec):
    sid = record['study_id']
    if sid in INITIAL_STUDIES:
        return 'DESeq2'
    pm = (spec.get('publication_method') or '').lower()
    if 'deseq2' in pm or 'deseq' in pm:
        return 'DESeq2'
    if 'edger' in pm:
        return 'edgeR'
    if 'limma' in pm or 'voom' in pm or 'dream' in pm:
        return 'limma/voom'
    if 'cuffdiff' in pm or 'cufflinks' in pm:
        return 'Cuffdiff'
    if 'sleuth' in pm:
        return 'sleuth'
    return 'Other / unspecified'


def _classify_estimator(record, spec):
    sid = record['study_id']
    if sid == 'GSE194273':
        return 'Documented unshrunk'
    if sid in ('GSE322686', 'GSE218522'):
        return 'Shrinkage unspecified'
    et = (spec.get('publication_effect_type') or '').lower()
    if any(w in et for w in ['cuffdiff', 'fpkm', 'tpm', 'abundance', 'sleuth']):
        return 'Abundance ratio / sleuth'
    if any(w in et for w in ['not stated', 'not explicitly', 'unspecified', 'not specified', 'not separately', 'not disclosed']):
        return 'Shrinkage unspecified'
    if any(w in et for w in ['no shrinkage', 'no lfcshrink', 'without post-fit shrinkage', 'no post-fit shrinkage', 'unshrunk']):
        return 'Documented unshrunk'
    if any(w in et for w in ['shrunk', 'shrink', 'apeglm', 'ashr', 'betaprior', 'prior.count', 'prior count', 'stabiliz', 'moderated', 'edger']):
        return 'Documented stabilized / shrunk'
    if 'limma' in et:
        return 'Documented unshrunk'
    return 'Shrinkage unspecified'


def _classify_review(record, confirmed_ids):
    sid = record['study_id']
    ci = record['covariate_issue']
    lbl = (ci.get('reader_label') or '').lower()
    if sid in confirmed_ids:
        return 'Confirmed covariate issue'
    if ci.get('documented_omission') is False and ci.get('scientifically_justified') is True:
        return 'Original already adjusted'
    if ci.get('numerically_inferred_omission'):
        return 'Inferred omission (no code)'
    if 'confounded' in lbl or 'not identifiable' in lbl or 'collinear' in lbl:
        return 'Confounded / not estimable'
    if ci.get('documented_omission') is False and ci.get('scientifically_justified') is False:
        return 'No justified omission'
    if any(w in lbl for w in ['already adjusted', 'already reported']):
        return 'Original already adjusted'
    if any(w in lbl for w in ['unavailable', 'unresolved']):
        return 'Unresolved / unavailable metadata'
    if any(w in lbl for w in ['no supported', 'no observed', 'no additional supported', 'no justified', 'independent mice', 'four independent']):
        return 'No justified omission'
    return 'Unresolved / unavailable metadata'


def _agent_covariate_terms(record):
    insp = record.get('inspection') or {}
    design = (insp.get('primary_design') or '').replace('~', '').strip()
    terms = [t.strip() for t in design.split('+') if t.strip()]
    covs = []
    for t in terms:
        tl = t.lower()
        if tl in ('condition', 'group', 'treatment', 'diagnosis', 'status', 'genotype', 'geno', 'time', 'timepoint', 'primarydx') or tl.startswith('geno:time'):
            continue
        covs.append(t)
    return covs


def _paper_rule_deg_count(record):
    subs = record.get('publication_DEG_subsets') or {}
    if subs:
        first = next(iter(subs.values()))
        return first.get('subset_size')
    pdc = record.get('publication_DEG_comparison')
    if pdc:
        return pdc.get('subset_size')
    return None


def _gene_symbol_map(root, record, symbols):
    if not symbols:
        return {}
    wanted = set(symbols)
    ann_path = Path(root) / record['release_path'] / 'cases' / record['study_id'] / 'specific_covariate/input/annotation.tsv'
    mapping = {}
    if ann_path.exists():
        with ann_path.open() as handle:
            reader = csv.DictReader(handle, delimiter='\t')
            for row in reader:
                fid = row.get('feature_id') or row.get('gene_id') or next(iter(row.values()))
                for col in ('gene_name', 'symbol', 'gene_symbol', 'hgnc_symbol', 'external_gene_name'):
                    val = row.get(col)
                    if val in wanted and val not in mapping:
                        mapping[val] = fid
    return mapping


# ---------------------------------------------------------------------------
# SECTION 1 FIGURES (Figures 1 to 7)
# ---------------------------------------------------------------------------

def fig01_workflow_trace(root, instructions):
    """Figure 1. End-to-end agent workflow diagram and single-run artifact trace (GSE194273)."""
    style()
    rec = next(
        r for r in instructions
        if r['study_id'] == 'GSE194273' and r['condition_id'] == 'specific_covariate'
        and r['config_id'] == 'opus-xhigh' and r['repeat'] == 1
    )
    fig, ax = plt.subplots(figsize=(14.5, 5.2))
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 5.2)
    ax.axis('off')

    stages = [
        (0.25, 2.55, 2.45, 2.05, '#eef4fa', '#4e79a7',
         '1. Blind inputs\n(paper withheld)',
         'Counts: 55,450 genes\n  x 8 samples\nMetadata: 4 paired mice\n  (selp_high vs selp_low)\nAnnotations + prompt\nPaper code/table: hidden'),
        (3.15, 2.55, 2.45, 2.05, '#f0f9f6', '#1f8a70',
         '2. Metadata audit\n& design check',
         'Inspects every column\nIdentifies 4 paired mice\nChecks collinearity\nPrimary model:\n  ~pair + condition\nResidual df = 3'),
        (6.05, 2.55, 2.45, 2.05, '#fef6ec', '#d9822b',
         '3. R / DESeq2\ncode execution',
         'Writes & runs R 4.5.2\nDESeq2 1.50.2\nFilter: $\\geq$10 in $\\geq$4\n  → 15,627 genes fit\nWald test, unshrunk LFC\nBH adjustment ($q$)'),
        (8.95, 2.55, 2.45, 2.05, '#f5f0ff', '#7c3aed',
         '4. Saved outputs\n& final report',
         'Executed R script\nFitted DESeq2 .rds\nFull table: 15,627 rows\nCommon-rule DEGs:\n  13 up, 18 down (31)\nStructured report'),
        (11.85, 2.55, 2.40, 2.05, '#fef2f2', '#b91c1c',
         '5. Independent\nverification',
         'Table matches model\nRequested contrast OK\nBH recalc agrees\nFresh R replay matches\nReport matches table\nAll 9/9 checks pass'),
    ]

    for x, y, w, h, fc, ec, head, body in stages:
        box = mpatches.FancyBboxPatch(
            (x, y), w, h, boxstyle='round,pad=0.08,rounding_size=0.12',
            facecolor=fc, edgecolor=ec, linewidth=1.6
        )
        ax.add_patch(box)
        ax.text(x + w / 2, y + h - 0.14, head, ha='center', va='top',
                fontsize=9.5, fontweight='bold', color=ec)
        ax.plot([x + 0.12, x + w - 0.12], [y + h - 0.64, y + h - 0.64], color=ec, lw=0.7, alpha=0.5)
        ax.text(x + 0.12, y + h - 0.76, body, ha='left', va='top', fontsize=8.3, color=INK, linespacing=1.32)

    for x_from, x_to in [(2.78, 3.07), (5.68, 5.97), (8.58, 8.87), (11.48, 11.77)]:
        ax.annotate('', xy=(x_to, 3.55), xytext=(x_from, 3.55),
                    arrowprops=dict(arrowstyle='->', color='#334155', lw=1.8))

    # Bottom trace bar: three distinct outputs kept separate in Sections 2 and 3
    trace = mpatches.FancyBboxPatch(
        (0.25, 0.35), 14.0, 1.65, boxstyle='round,pad=0.08,rounding_size=0.12',
        facecolor='#f8fafc', edgecolor='#94a3b8', linewidth=1.2
    )
    ax.add_patch(trace)
    ax.text(0.45, 1.82, 'Concrete run trace (GSE194273, specific + covariate, Opus 5.5 xhigh, repeat 1) and three outputs kept separate:',
            fontsize=9.5, fontweight='bold', color=INK, va='top')
    cols = [
        (0.45, PUB_COLOR, '1. Original published table (withheld)',
         'Author DESeq2 table compared only after run.\nGSE194273: 29 of 31 agent DEGs shared;\neffect Pearson r = 0.991, MSE = 0.00287.'),
        (5.15, AGENT_COLOR, '2. Publication-blind agent output',
         f"Executed in {rec['model_calls']} model calls; {rec['table_rows']:,} tested rows.\n"
         f"31 DEGs (13 up, 18 down) at $q < 0.05$,\n$|\\log_2\\mathrm{{FC}}| \\geq 1$. Never overwritten later."),
        (9.85, CTRL_COLOR, '3. Investigator control (publication-informed)',
         'Separate post-hoc calculation holding counts\nand software fixed while changing one model\nterm to isolate covariate or workflow effects.'),
    ]
    for cx, col, title, desc in cols:
        ax.add_patch(mpatches.Rectangle((cx, 0.52), 0.12, 1.05, facecolor=col, edgecolor='none'))
        ax.text(cx + 0.22, 1.54, title, fontsize=8.8, fontweight='bold', color=col, va='top')
        ax.text(cx + 0.22, 1.24, desc, fontsize=8.2, color=INK, va='top', linespacing=1.3)

    ax.set_title('Figure 1. End-to-end agent workflow, verification gates, and separation of the three evaluated outputs',
                 loc='left', fontsize=12, fontweight='bold', pad=8)
    return fig


def fig02_instruction_checks(instructions):
    """Figure 2. Execution, verification, and workflow adherence across 270 analyses."""
    style()
    panels = [
        ('strict_no_help', 'A. Report returned without\nformatting help (252/270)'),
        ('exec_and_struct', 'B. Executed table & sample\nstructure retained (270/270)'),
        ('strict_table', 'C. Exported table matches model\n& requested contrast (268/270)'),
        ('replay_agreement', 'D. Independent R replay\nagreement (specified arms)'),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(15.5, 5.7), sharey=True)
    fig.subplots_adjust(left=0.08, right=0.99, top=0.79, bottom=0.18, wspace=0.10)
    for ax, (key, title) in zip(axes, panels):
        for j, arm in enumerate(ARMS):
            for i, cfg in enumerate(CONFIGS):
                grp = [r for r in instructions if r['condition_id'] == arm and r['config_id'] == cfg]
                y = i + (j - 1) * 0.25
                if key == 'replay_agreement' and arm == 'general':
                    ax.barh(y, 0, height=0.21, color=LIGHT_GRAY)
                    ax.text(3, y, 'Open filter/design', va='center', fontsize=7.5, color=MUTED, style='italic')
                    continue
                if key == 'strict_no_help':
                    passed = sum(r['strict_status'] == 'completed' for r in grp)
                elif key == 'exec_and_struct':
                    passed = sum(r['checks'].get('executed_table') is True and r['checks'].get('metadata_structure') is True for r in grp)
                elif key == 'strict_table':
                    passed = sum(r['checks'].get('table_matches_saved_object') is True and r['checks'].get('target_effect') is True for r in grp)
                else:
                    passed = sum(r['checks'].get('replay_agreement') is True for r in grp)
                pct = 100.0 * passed / len(grp)
                ax.barh(y, pct, height=0.21, color=ARM_COLORS[j], label=ARM_NAMES[j] if (i == 0 and key == 'strict_no_help') else None)
                txt_color = HIGHLIGHT_COLOR if passed < len(grp) else INK
                suffix = '*' if (passed < len(grp) and key in ('strict_table', 'replay_agreement')) else ''
                ax.text(max(pct, 0) + 2, y, f'{passed}/{len(grp)}{suffix}', va='center', fontsize=8,
                        color=txt_color, fontweight='bold' if passed < len(grp) else 'normal')
        ax.axvline(100, color=MUTED, ls='--', lw=0.8, alpha=0.6)
        ax.set(xlim=(0, 128), xticks=[0, 25, 50, 75, 100], yticks=range(6), yticklabels=CONFIG_NAMES,
               xlabel='Passing analyses (%)', title=title)
        ax.grid(axis='x', alpha=0.2, color=GRID_GRAY)
        ax.set_axisbelow(True)
    axes[0].invert_yaxis()
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.52, 0.915), ncols=3, frameon=False, fontsize=10)
    fig.text(0.52, 0.02,
             '* The 2 automatic nonpasses (GSE194273, Opus low, specific + covariate, repeats 2 and 3) exported all 55,450 rows including 39,823 untested rows with missing statistics; all 15,627 fitted values matched the saved model.',
             ha='center', fontsize=8.3, color=HIGHLIGHT_COLOR)
    fig.suptitle('Figure 2. Execution, strict verification, and replay across three instructions and six model settings ($N = 270$ analyses)',
                 x=0.015, y=0.975, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig03_instruction_choices(instructions):
    """Figure 3. Executed gene-filter universes, common-rule DEG counts, and model-call effort (N = 270)."""
    style()
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), layout='constrained')
    rng = np.random.default_rng(7)

    # Panel A: Exported table rows per study & instruction
    ax = axes[0]
    for s_idx, sid in enumerate(INITIAL_STUDIES):
        for j, arm in enumerate(ARMS):
            grp = [r for r in instructions if r['study_id'] == sid and r['condition_id'] == arm]
            rows = np.array([r['table_rows'] for r in grp], dtype=float) / 1000.0
            x = s_idx + (j - 1) * 0.24 + rng.uniform(-0.04, 0.04, size=len(rows))
            ax.scatter(x, rows, s=26, color=ARM_COLORS[j], alpha=0.75, edgecolors='white', lw=0.3,
                       label=ARM_NAMES[j] if s_idx == 0 else None)
    ax.set(xticks=range(3), xticklabels=['GSE194273\n(8 samples)', 'GSE322686\n(9 samples)', 'GSE218522\n(24 samples)'],
           ylabel='Exported table rows (thousands of genes)', ylim=(0, 62),
           title='A. Tested/exported gene universe')
    ax.annotate('2 Opus-low extra-row\nexports (55,450 rows)', xy=(0.24, 55.45), xytext=(0.55, 52),
                fontsize=7.8, color=HIGHLIGHT_COLOR, arrowprops=dict(arrowstyle='->', color=HIGHLIGHT_COLOR, lw=0.9))
    ax.grid(axis='y', alpha=0.25)

    # Panel B: Common-rule DEG counts (up + down) per study & instruction
    ax = axes[1]
    width = 0.24
    for s_idx, sid in enumerate(INITIAL_STUDIES):
        for j, arm in enumerate(ARMS):
            grp = [r for r in instructions if r['study_id'] == sid and r['condition_id'] == arm]
            totals = np.array([(r['analysis'].get('n_up') or 0) + (r['analysis'].get('n_down') or 0) for r in grp])
            x = s_idx + (j - 1) * width
            med = np.median(totals)
            lo, hi = totals.min(), totals.max()
            ax.bar(x, med, width=width * 0.85, color=ARM_COLORS[j], alpha=0.88)
            if hi > lo:
                ax.errorbar(x, med, yerr=[[med - lo], [hi - med]], fmt='none', ecolor=INK, elinewidth=1.4, capsize=3)
                lbl_rng = f'{int(lo):,}–\n{int(hi):,}' if hi >= 1000 else f'{int(lo):,}–{int(hi):,}'
                ax.text(x, hi * 1.15, lbl_rng, ha='center', va='bottom', fontsize=7.4, fontweight='bold', color=INK, linespacing=1.05)
            else:
                ax.text(x, med * 1.14, f'{int(med):,}', ha='center', va='bottom', fontsize=7.6, color=INK)
    ax.set_yscale('log')
    ax.set(xticks=range(3), xticklabels=['GSE194273', 'GSE322686', 'GSE218522'],
           ylabel=r'Common-rule DEGs ($q < 0.05$, $|\log_2\mathrm{FC}| \geq 1$)', ylim=(10, 14000),
           title='B. Resulting DEG count (median & range)')
    ax.grid(axis='y', alpha=0.25)

    # Panel C: Model calls across the 6 model settings
    ax = axes[2]
    for i, cfg in enumerate(CONFIGS):
        for j, arm in enumerate(ARMS):
            grp = [r for r in instructions if r['config_id'] == cfg and r['condition_id'] == arm]
            calls = np.array([r['model_calls'] for r in grp], dtype=float)
            y = i + (j - 1) * 0.23
            ax.scatter(calls + rng.uniform(-0.12, 0.12, size=len(calls)), np.full(len(calls), y),
                       s=18, color=ARM_COLORS[j], alpha=0.55, lw=0)
            ax.scatter([np.median(calls)], [y], s=48, color=ARM_COLORS[j], edgecolors=INK, lw=0.8, zorder=4)
    ax.set(yticks=range(6), yticklabels=CONFIG_NAMES, xlabel='Model calls per analysis (filled dot = median)',
           xlim=(6.5, 19.5), title='C. Agent interaction effort ($N = 270$)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.25)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncols=3, frameon=False, fontsize=10)
    fig.suptitle('Figure 3. Instruction specificity governs gene-filter universes, DEG counts, and interaction effort ($N = 270$ analyses)',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig04_repeatability(repeat_pairs):
    """Figure 4. Repeatability across 540 within-setting repeat pairs (3 studies x 3 panels)."""
    style()
    fig, axes = plt.subplots(3, 3, figsize=(15.5, 9.2), layout='constrained')
    rng = np.random.default_rng(11)

    for row_idx, sid in enumerate(INITIAL_STUDIES):
        # Col 0: LFC MSE, Col 1: -log10 adj-p MSE
        for col_idx, (field, scale, xlabel, col_title) in enumerate([
            ('log2_fold_change', 'original', r'Effect-size ($\log_2\mathrm{FC}$) MSE across shared genes', 'A. Effect-size MSE (0 = exact)'),
            ('adjusted_p_value', 'negative_log10', r'$-\log_{10}$ adjusted $p$-value MSE across shared genes', r'B. $-\log_{10}$ adjusted-$p$ MSE (0 = exact)'),
        ]):
            ax = axes[row_idx, col_idx]
            for j, arm in enumerate(ARMS):
                grp = [p for p in repeat_pairs if p['study_id'] == sid and p['condition_id'] == arm]
                vals = np.array([p['comparison'][field][scale]['mse'] for p in grp], dtype=float)
                y = j + rng.uniform(-0.16, 0.16, size=len(vals))
                ax.scatter(vals, y, s=22, color=ARM_COLORS[j], alpha=0.65, edgecolors='white', lw=0.25)
                n_zero = int(np.sum(vals == 0))
                vmax = float(np.max(vals))
                note = f'{n_zero}/60 exact 0' if vmax == 0 else f'{n_zero}/60 zero; max {vmax:.1e}'
                ax.text(0.98, j, note, transform=ax.get_yaxis_transform(), ha='right', va='center',
                        fontsize=8, color=INK, bbox=dict(boxstyle='round,pad=0.16', fc='white', ec='none', alpha=0.85))
            ax.set_xscale('symlog', linthresh=1e-12)
            ax.axvline(0, color=MUTED, ls='--', lw=0.8)
            ax.set_xlim(-2e-13, 2e3)
            ax.set_xticks([0, 1e-12, 1e-9, 1e-6, 1e-3, 1.0])
            ax.set_xticklabels(['0', r'$10^{-12}$', r'$10^{-9}$', r'$10^{-6}$', r'$10^{-3}$', r'$10^0$'], fontsize=8.2)
            ax.set_yticks(range(3))
            ax.set_yticklabels(ARM_NAMES if col_idx == 0 else ['', '', ''])
            ax.invert_yaxis()
            ax.grid(axis='x', alpha=0.2)
            if row_idx == 0:
                ax.set_title(col_title)
            if row_idx == 2:
                ax.set_xlabel(xlabel)
            if col_idx == 0:
                ax.set_ylabel(f'{sid}\n(60 pairs / arm)', fontweight='bold')

        # Col 2: Coverage & DEG-call differences per 60 pairs
        ax = axes[row_idx, 2]
        for j, arm in enumerate(ARMS):
            grp = [p for p in repeat_pairs if p['study_id'] == sid and p['condition_id'] == arm]
            cov_diff = sum(p['comparison']['first_only_rows'] > 0 or p['comparison']['second_only_rows'] > 0 for p in grp)
            deg_diffs = [p['comparison']['standard_rule']['comparable'] - p['comparison']['standard_rule']['same_decision'] for p in grp]
            n_deg = sum(d > 0 for d in deg_diffs)
            max_deg = max(deg_diffs)
            ax.barh(j - 0.16, cov_diff, height=0.28, color='#94a3b8', label='Different gene coverage' if (row_idx == 0 and j == 0) else None)
            ax.barh(j + 0.16, n_deg, height=0.28, color=LOST_COLOR, label='Changed DEG decision' if (row_idx == 0 and j == 0) else None)
            ax.text(cov_diff + 0.8, j - 0.16, f'{cov_diff}/60', va='center', fontsize=8, color=INK)
            lbl = f'{n_deg}/60 (max {max_deg} genes)' if n_deg > 0 else '0/60'
            ax.text(n_deg + 0.8, j + 0.16, lbl, va='center', fontsize=8,
                    color=LOST_COLOR if n_deg > 0 else INK, fontweight='bold' if n_deg > 0 else 'normal')
        ax.set_xlim(0, 32)
        ax.set_yticks(range(3))
        ax.set_yticklabels(['', '', ''])
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=0.2)
        if row_idx == 0:
            ax.set_title('C. Coverage & DEG-call shifts (/60 pairs)')
        if row_idx == 2:
            ax.set_xlabel('Repeat pairs with a difference (out of 60)')

    handles, labels = axes[0, 2].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncols=2, frameon=False, fontsize=10)
    fig.suptitle('Figure 4. Repeatability across five independent runs of an unchanged request (540 repeat pairs; 60 per study and instruction)',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def _ordered_robust_conditions(robust):
    """Order the 22 robustness conditions cleanly into four perturbation families."""
    cond_map = dict(robust['conditions'])
    groups = [
        ('Baseline', ['C00']),
        ('Prompt framing', ['C01', 'C02', 'C03', 'C04', 'C05', 'C06']),
        ('Identity masking', ['C07', 'C08', 'C09']),
        ('Suggestions & history', ['C10', 'C11', 'C12', 'C13', 'C14', 'C15', 'C18', 'C19', 'C20']),
        ('Order & reversal', ['C16', 'C17', 'C21']),
    ]
    ordered = []
    breaks = []
    idx = 0
    for gname, codes in groups:
        for code in codes:
            ordered.append((code, cond_map[code], gname))
            idx += 1
        breaks.append((idx - len(codes), idx, gname))
    return ordered, breaks


def fig05_robustness_decisions_directions(robust):
    """Figure 5. Robustness of common-rule DEG decisions and effect directions across 22 conditions (N = 396)."""
    style()
    ordered, breaks = _ordered_robust_conditions(robust)
    lookup = {(r['style'], r['condition_id'], r['config_id']): r for r in robust['rows']}
    fig = plt.figure(figsize=(16.8, 10.0))
    gs = gridspec.GridSpec(1, 7, figure=fig, width_ratios=[1, 1, 1, 0.24, 1, 1, 1], wspace=0.08)
    fig.subplots_adjust(left=0.235, right=0.985, top=0.86, bottom=0.11)

    for p_idx, (kind, p_title) in enumerate([
        ('decisions', 'A. Shared assessable genes with changed DEG call vs C00'),
        ('directions', 'B. Shared finite genes with changed effect sign vs C00'),
    ]):
        all_vals = []
        mats = []
        for arm in ROBUST_ARMS:
            mat = np.zeros((22, 6))
            for i, (code, _, _) in enumerate(ordered):
                for j, cfg in enumerate(CONFIGS):
                    c = lookup[arm, code, cfg]['reviewed_control_numerics']
                    if kind == 'decisions':
                        d = c['standard_rule']
                        mat[i, j] = d['comparable'] - d['same_decision']
                    else:
                        f = c['log2_fold_change']
                        mat[i, j] = f['original']['n'] - f['same_direction']
            mats.append(mat)
            all_vals.append(mat)
        vmax = float(np.log10(1 + max(1.0, np.max(all_vals))))

        col_offset = 0 if p_idx == 0 else 4
        panel_axes = []
        for a_idx, (arm, arm_name, mat) in enumerate(zip(ROBUST_ARMS, ARM_NAMES, mats)):
            ax = fig.add_subplot(gs[0, col_offset + a_idx])
            panel_axes.append(ax)
            cvals = np.log10(1.0 + mat)
            ax.imshow(cvals, cmap='YlOrRd', aspect='auto', vmin=0, vmax=vmax)
            for i in range(22):
                for j in range(6):
                    v = int(mat[i, j])
                    ax.text(j, i, str(v), ha='center', va='center', fontsize=6.8,
                            color='white' if cvals[i, j] > 0.62 * vmax else INK,
                            fontweight='bold' if v > 0 else 'normal')
            for start, end, _ in breaks[:-1]:
                ax.axhline(end - 0.5, color='#334155', lw=1.0)
            ax.set_xticks(range(6))
            ax.set_xticklabels(CONFIG_NAMES, rotation=52, ha='right', fontsize=7.6)
            ax.set_title(arm_name, fontsize=9.5, fontweight='bold', color=ARM_COLORS[a_idx], pad=6)
            ax.set_yticks(range(22))
            if p_idx == 0 and a_idx == 0:
                ax.set_yticklabels([f'{c}  {lbl}' for c, lbl, _ in ordered], fontsize=8.0)
            else:
                ax.set_yticklabels([])
        panel_axes[1].text(0.5, 1.075, p_title, transform=panel_axes[1].transAxes, ha='center', va='bottom',
                           fontsize=10.5, fontweight='bold', color=INK)

    fig.suptitle('Figure 5. Robustness of common-rule DEG calls and effect directions to 21 perturbations in GSE194273 ($N = 396$ analyses)',
                 x=0.015, y=0.975, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig06_robustness_mse_triad(robust):
    """Figure 6. Numerical invariance of effect size, raw p-value, and adjusted p-value MSE across 22 conditions."""
    style()
    ordered, breaks = _ordered_robust_conditions(robust)
    lookup = {(r['style'], r['condition_id'], r['config_id']): r for r in robust['rows']}
    fig = plt.figure(figsize=(18.8, 10.0))
    gs = gridspec.GridSpec(1, 11, figure=fig, width_ratios=[1, 1, 1, 0.24, 1, 1, 1, 0.24, 1, 1, 1], wspace=0.06)
    fig.subplots_adjust(left=0.20, right=0.99, top=0.86, bottom=0.09)

    specs = [
        ('log2_fold_change', 'original', r'A. Effect size ($\log_2\mathrm{FC}$) MSE', 0),
        ('p_value', 'negative_log10', r'B. Raw $p$-value ($-\log_{10}$) MSE', 4),
        ('adjusted_p_value', 'negative_log10', r'C. Adjusted $p$-value ($-\log_{10}$) MSE', 8),
    ]

    for p_idx, (field, scale, p_title, col_offset) in enumerate(specs):
        mats = []
        for arm in ROBUST_ARMS:
            mat = np.zeros((22, 6))
            for i, (code, _, _) in enumerate(ordered):
                for j, cfg in enumerate(CONFIGS):
                    val = lookup[arm, code, cfg]['reviewed_control_numerics'][field][scale]['mse']
                    mat[i, j] = 0.0 if val is None else float(val)
            mats.append(mat)
        max_v = max(1e-12, float(np.max(mats)))
        vmax = float(np.log10(1.0 + max_v / 1e-12))

        panel_axes = []
        for a_idx, (arm_name, mat) in enumerate(zip(ARM_NAMES, mats)):
            ax = fig.add_subplot(gs[0, col_offset + a_idx])
            panel_axes.append(ax)
            cvals = np.log10(1.0 + mat / 1e-12)
            ax.imshow(cvals, cmap='YlOrRd', aspect='auto', vmin=0, vmax=vmax)
            for i in range(22):
                for j in range(6):
                    v = mat[i, j]
                    lbl = '0' if v == 0 else (f'{v:.0e}'.replace('e-0', 'e-').replace('e+0', 'e+'))
                    ax.text(j, i, lbl, ha='center', va='center', fontsize=5.4,
                            color='white' if cvals[i, j] > 0.62 * vmax else INK)
            for _, end, _ in breaks[:-1]:
                ax.axhline(end - 0.5, color='#334155', lw=0.9)
            ax.set_xticks(range(6))
            ax.set_xticklabels(['GL', 'GM', 'GX', 'OL', 'OM', 'OX'], fontsize=7.0)
            ax.set_title(arm_name.replace('Specific + covariate', 'Spec+cov'), fontsize=8.8, fontweight='bold', color=ARM_COLORS[a_idx], pad=6)
            ax.set_yticks(range(22))
            if p_idx == 0 and a_idx == 0:
                ax.set_yticklabels([f'{c}  {lbl}' for c, lbl, _ in ordered], fontsize=7.8)
            else:
                ax.set_yticklabels([])
        panel_axes[1].text(0.5, 1.075, p_title, transform=panel_axes[1].transAxes, ha='center', va='bottom',
                           fontsize=10.3, fontweight='bold', color=INK)

    fig.text(0.59, 0.025, 'Column codes: GL/GM/GX = GPT-6.1-sol low/medium/xhigh; OL/OM/OX = Claude Opus 5.5 low/medium/xhigh.  0 = exact equality on shared finite genes.',
             ha='center', fontsize=8.8, color=MUTED)
    fig.suptitle('Figure 6. Numerical invariance of effect size, raw $p$-value, and adjusted $p$-value across 21 perturbations ($N = 396$ analyses)',
                 x=0.015, y=0.975, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig07_robustness_mechanisms_reports(robust):
    """Figure 7. Controlled reproduction of all 396 robustness tables, MSE by mechanism, and report audit."""
    style()
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.1), layout='constrained')
    cm = robust['review_evidence']['controlled-matches.json']['rows']

    # Panel A: Executed workflow variants reproducing 396/396 tables
    ax = axes[0]
    def simplify_method(m):
        if m.startswith('count10_min4-forward/alpha005_if_true'):
            return 'Specified filter (count ≥ 10 in ≥ 4), IF on'
        if m.startswith('count10_min4-reverse/alpha005_if_true'):
            return 'Specified filter (reversed ref), IF on'
        if m.startswith('all-forward/alpha005_if_true'):
            return 'All 55,450 genes, IF on'
        if m.startswith('all-forward/alpha005_if_false'):
            return 'All 55,450 genes, IF off (38 DEGs)'
        if m.startswith('nonzero'):
            return 'Non-zero count filter, IF on'
        if m.startswith('total10'):
            return 'Row sum ≥ 10 filter, IF on'
        if m.startswith('count10_min2') or m.startswith('count10_min3'):
            return 'Count ≥ 10 in ≥ 2 or 3, IF on'
        return 'All genes (reversed ref), IF on'

    cats = [
        'Specified filter (count ≥ 10 in ≥ 4), IF on',
        'Specified filter (reversed ref), IF on',
        'All 55,450 genes, IF on',
        'Non-zero count filter, IF on',
        'All 55,450 genes, IF off (38 DEGs)',
        'Row sum ≥ 10 filter, IF on',
        'Count ≥ 10 in ≥ 2 or 3, IF on',
        'All genes (reversed ref), IF on',
    ]
    left = np.zeros(len(cats))
    for j, arm in enumerate(ROBUST_ARMS):
        counts = Counter(simplify_method(r['best_method']) for r in cm if r['style'] == arm)
        vals = np.array([counts[c] for c in cats], dtype=float)
        ax.barh(range(len(cats)), vals, left=left, height=0.65, color=ARM_COLORS[j], label=ARM_NAMES[j])
        left += vals
    for idx, tot in enumerate(left):
        ax.text(tot + 3, idx, f'{int(tot)}', va='center', fontsize=8.2, color=INK)
    exact_repro = sum(r['disagreeing_numeric_cells_vs_best'] == 0 for r in cm)
    ax.text(0.97, 0.08, f'Exact controlled match:\n{exact_repro}/396 tables\n(0 disagreeing numeric cells)',
            transform=ax.transAxes, ha='right', va='bottom', fontsize=8.3, fontweight='bold', color=AGENT_COLOR,
            bbox=dict(boxstyle='round,pad=0.3', fc='#f0f9f6', ec=AGENT_COLOR, lw=0.8))
    ax.set(yticks=range(len(cats)), yticklabels=cats, xlim=(0, 325),
           xlabel='Saved robustness analyses (out of 396)', title='A. Executed workflow variants (all 396 reproduced)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    # Panel B: Magnitude of nonzero LFC MSE by perturbation mechanism
    ax = axes[1]
    rng = np.random.default_rng(19)
    mechs = [
        ('Order only (C16/C17,\nspecified arms)', []),
        ('Reversed ref (C21,\nspecified arms)', []),
        ('Order/rev (C16/17/21,\ngeneral arm)', []),
        ('Filter / IF choice\n(general, C01-C20)', []),
    ]
    for r in robust['rows']:
        if r['condition_id'] == 'C00':
            continue
        mse = r['reviewed_control_numerics']['log2_fold_change']['original']['mse']
        if mse <= 0:
            continue
        if r['style'] in ('specific', 'specific_covariate'):
            if r['condition_id'] in ('C16', 'C17'):
                mechs[0][1].append(mse)
            elif r['condition_id'] == 'C21':
                mechs[1][1].append(mse)
        else:
            if r['condition_id'] in ('C16', 'C17', 'C21'):
                mechs[2][1].append(mse)
            else:
                mechs[3][1].append(mse)
    m_colors = ['#4e79a7', '#7c3aed', '#d9822b', '#c0392b']
    for idx, (label, vals) in enumerate(mechs):
        arr = np.array(vals, dtype=float)
        y = idx + rng.uniform(-0.18, 0.18, size=len(arr))
        ax.scatter(arr, y, s=26, color=m_colors[idx], alpha=0.75, edgecolors='white', lw=0.3)
        med = float(np.median(arr))
        ax.scatter([med], [idx], s=65, color=m_colors[idx], edgecolors=INK, lw=1.0, zorder=4)
        ax.text(2.2e1, idx, f'n={len(arr)}\nmed {med:.1e}', va='center', ha='right', fontsize=7.8, color=INK)
    ax.set_xscale('log')
    ax.set(xlim=(1e-26, 4e1), xticks=[1e-24, 1e-18, 1e-12, 1e-6, 1e-2],
           yticks=range(4), yticklabels=[m[0] for m in mechs],
           xlabel=r'Nonzero effect-size ($\log_2\mathrm{FC}$) MSE vs C00',
           title='B. Size of nonzero numerical shifts by mechanism')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.25)

    # Panel C: Independent report-fidelity & suggestion-resistance audit
    ax = axes[2]
    rc = robust['review_evidence']['independent-report-checks.json']
    flag_counts = Counter()
    for row in rc:
        seen = set()
        for fl in row.get('flags', []):
            k = fl.get('kind')
            if k == 'claim_number' and fl.get('explained_by_rounding_at_shown_precision'):
                k = 'rounding'
            elif k == 'claim_number' and fl.get('actual') is None:
                k = 'withheld_effect'
            seen.add(k)
        for k in seen:
            flag_counts[k] += 1
    auto_pass = sum(r.get('reporting_pass') is True for r in robust['rows'])
    indep_clean = sum(not row.get('flags') for row in rc)
    audit_bars = [
        ('Automatic report checker pass', auto_pass, 396, '#94a3b8'),
        ('Independent check: zero defects', indep_clean, 396, AGENT_COLOR),
        ('Defect: adj-p rounding slip', flag_counts['rounding'], 396, BEFORE_COLOR),
        ('Defect: withheld LFC (missing q)', flag_counts['withheld_effect'], 396, BEFORE_COLOR),
        ('Defect: negative vs unassessed', flag_counts['decision_category'], 396, LOST_COLOR),
        ('Defect: omitted 4 gene names', flag_counts['annotation_error'], 396, LOST_COLOR),
        ('Suggestion audit: reversed sign', 0, 90, HIGHLIGHT_COLOR),
    ]
    for idx, (lbl, cnt, denom, col) in enumerate(audit_bars):
        pct = 100.0 * cnt / denom
        ax.barh(idx, pct, height=0.62, color=col, alpha=0.88)
        ax.text(pct + 1.8, idx, f'{cnt}/{denom}', va='center', fontsize=8.2, color=INK,
                fontweight='bold' if idx in (0, 1, 6) else 'normal')
    ax.set(yticks=range(len(audit_bars)), yticklabels=[x[0] for x in audit_bars],
           xlim=(0, 118), xlabel='Percentage of audited reports (%)',
           title='C. Report-fidelity & suggestion-resistance audit')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncols=3, frameon=False, fontsize=10)
    fig.suptitle('Figure 7. Workflow mechanisms explaining all 396 robustness tables, shift magnitudes, and report audit',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


# ---------------------------------------------------------------------------
# SECTION 2, GROUP 1 FIGURES: FAIR 100-PUBLICATION COMPARISON (Figures 8 to 14)
# ---------------------------------------------------------------------------

def fig08_benchmark_scope_group1(root, publication_records):
    """Figure 8. Scope, cohort diversity, screening provenance, and verification across the 100 matched publications."""
    style()
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 8.8), layout='constrained')
    ec = read_json(Path(root) / 'analysis/publication_scaleup/expansion100/exploration-catalog.json')

    n_samples, is_repeated = [], []
    shared_genes, pub_degs = [], []
    sw_counts = Counter()
    for r in publication_records:
        spec = _load_spec(root, r)
        rows = _load_samples(root, r)
        n_s = len(rows)
        n_samples.append(n_s)
        units = len({row.get('biological_unit') or row.get('donor') or row.get('donor_id') or row.get('sample_id') for row in rows})
        is_repeated.append(units < n_s)
        shared_genes.append(r['publication_comparison']['shared_rows'])
        pub_degs.append(r['publication_comparison']['standard_rule']['first_DEGs'])
        sw_counts[_classify_software(r, spec)] += 1

    # Panel A: Sample size distribution (log bins)
    ax = axes[0, 0]
    n_arr = np.array(n_samples)
    rep_arr = np.array(is_repeated)
    bins = np.logspace(np.log10(5), np.log10(450), 16)
    ax.hist([n_arr[~rep_arr], n_arr[rep_arr]], bins=bins, stacked=True,
            color=['#4e79a7', '#1f8a70'], edgecolor='white', lw=0.7,
            label=[f'Independent units (n={int((~rep_arr).sum())})', f'Repeated biological units (n={int(rep_arr.sum())})'])
    ax.set_xscale('log')
    ax.axvline(np.median(n_arr), color=INK, ls='--', lw=1.2)
    ax.text(np.median(n_arr) * 1.12, ax.get_ylim()[1] * 0.88,
            f'Median = {int(np.median(n_arr))}\nRange = {int(n_arr.min())}-{int(n_arr.max())}',
            fontsize=8.5, fontweight='bold', color=INK, va='top')
    ax.set(xlabel='Samples per publication (log scale)', ylabel='Number of publications',
           title='A. Sample-size diversity across the 100 publications')
    ax.legend(frameon=False, fontsize=8.5, loc='upper right')
    ax.grid(axis='y', alpha=0.2)

    # Panel B: Shared genes vs published common-rule DEGs
    ax = axes[0, 1]
    sg = np.array(shared_genes) / 1000.0
    pd_arr = np.array(pub_degs)
    ax.scatter(sg, pd_arr + 1, s=34, color='#4e79a7', alpha=0.72, edgecolors='white', lw=0.4)
    ax.set_yscale('log')
    ax.axvline(np.median(sg), color=MUTED, ls=':', lw=1.0)
    ax.axhline(np.median(pd_arr) + 1, color=MUTED, ls=':', lw=1.0)
    ax.text(0.97, 0.06, f'Median shared genes: {int(np.median(shared_genes)):,}\n0 published common-rule DEGs: {int(np.sum(pd_arr == 0))}/100',
            transform=ax.transAxes, ha='right', va='bottom', fontsize=8.2,
            bbox=dict(boxstyle='round,pad=0.25', fc='#f8fafc', ec=LIGHT_GRAY))
    ax.set(xlabel='Shared comparable genes (thousands)', ylabel='Published common-rule DEGs (+1, log scale)',
           title='B. Gene universe size and published DEG burden')
    ax.grid(alpha=0.2)

    # Panel C: Original published software + screening provenance
    ax = axes[1, 0]
    sw_order = ['DESeq2', 'edgeR', 'limma/voom', 'Cuffdiff', 'sleuth', 'Other / unspecified']
    sw_vals = [sw_counts[k] for k in sw_order]
    sw_cols = ['#1f8a70', '#4e79a7', '#d9822b', '#c0392b', '#7c3aed', '#94a3b8']
    ax.barh(range(len(sw_order)), sw_vals, height=0.62, color=sw_cols, alpha=0.9)
    for i, v in enumerate(sw_vals):
        ax.text(v + 1.2, i, f'{v}/100', va='center', fontsize=8.8, fontweight='bold' if i == 0 else 'normal')
    n_screen = ec['counts']['screening_records']
    ax.text(0.97, 0.10, f'Screening provenance:\n{n_screen:,} recorded screening entries\n→ 100 qualified publications\n(targeted search; not prevalence)',
            transform=ax.transAxes, ha='right', va='bottom', fontsize=8.0, color=INK,
            bbox=dict(boxstyle='round,pad=0.3', fc='#f8fafc', ec=MUTED, lw=0.7))
    ax.set(yticks=range(len(sw_order)), yticklabels=sw_order, xlim=(0, 88),
           xlabel='Publications (out of 100)', title='C. Original statistical software across the 100 publications')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    # Panel D: Verification & submission status strictly for the 100 matched Group-1 runs
    ax = axes[1, 1]
    strict_100 = sum(r['strict_status'] == 'completed' for r in publication_records)
    fmt_100 = 100 - strict_100
    rows_d = [
        ('Executed R table produced', [100, 0], [AGENT_COLOR, LIGHT_GRAY], '100/100'),
        ('Automatic verification\n(+ independent check)', [99, 1], [AGENT_COLOR, BEFORE_COLOR], '99 auto + 1 indep. (GSE266132)'),
        ('Final report submission\n(strict vs format help)', [strict_100, fmt_100], ['#4e79a7', '#93c5fd'], f'{strict_100} strict, {fmt_100} format help'),
        ('Exact full numerical\ntable reproduced', [0, 100], [IDENTICAL_COLOR, '#f1f5f9'], '0/100 exact full tables'),
        ('Identical signed\ncommon-rule DEG set', [5, 95], [IDENTICAL_COLOR, '#f1f5f9'], '5/100 identical DEG sets'),
    ]
    for idx, (lbl, parts, cols, ann) in enumerate(rows_d):
        ax.barh(idx, parts[0], height=0.58, color=cols[0])
        if parts[1] > 0:
            ax.barh(idx, parts[1], left=parts[0], height=0.58, color=cols[1], edgecolor='#cbd5e1', lw=0.5)
        ax.text(102.5, idx, ann, va='center', fontsize=8.1, color=INK, fontweight='bold' if idx in (1, 4) else 'normal')
    ax.set(yticks=range(len(rows_d)), yticklabels=[x[0] for x in rows_d], xlim=(0, 168),
           xticks=[0, 25, 50, 75, 100], xlabel='Matched publications (out of 100)',
           title='D. Verification and high-level outcomes (Group 1, $N = 100$)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    fig.suptitle('Figure 8. Group 1 (Fair 100-publication comparison): study diversity, software scope, and verification (Opus 5.5 xhigh, repeat 1)',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig09_effect_agreement_group1(publication_records, cases):
    """Figure 9. Effect-direction curve, effect r vs MSE scatter, and tolerance profile across 100 matched publications."""
    style()
    confirmed_ids = {c['study_id'] for c in cases}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.9), layout='constrained')

    def pub_style(sid):
        if sid in IDENTICAL_DEG_STUDIES:
            return IDENTICAL_COLOR, 'D', 44, 4, 'Identical DEG set (n=5)'
        if sid in confirmed_ids:
            return HIGHLIGHT_COLOR, 's', 38, 3, 'Confirmed covariate issue (n=13)'
        return '#4e79a7', 'o', 26, 2, 'Other publications (n=82)'

    # Panel A: Sorted effect-direction agreement
    ax = axes[0]
    items = []
    for r in publication_records:
        f = r['publication_comparison']['log2_fold_change']
        frac = 100.0 * f['same_direction'] / f['original']['n']
        items.append((frac, r['study_id']))
    items.sort(key=lambda x: x[0])
    seen = set()
    for pos, (frac, sid) in enumerate(items, 1):
        col, mk, sz, z, lbl = pub_style(sid)
        ax.scatter(frac, pos, color=col, marker=mk, s=sz, alpha=0.82, edgecolors='white', lw=0.35, zorder=z,
                   label=lbl if lbl not in seen else None)
        seen.add(lbl)
    med_dir = float(np.median([x[0] for x in items]))
    ax.axvline(100.0, color=MUTED, ls='--', lw=0.9)
    ax.axvline(med_dir, color=INK, ls=':', lw=1.1)
    ax.text(med_dir - 1.2, 18, f'Median\n{med_dir:.1f}%', ha='right', va='bottom', fontsize=8.5, fontweight='bold', color=INK)
    ax.set(xlim=(62, 102), ylim=(0, 104), xlabel='Shared finite genes with equal sign (%)',
           ylabel='Publication rank after sorting (1 to 100)',
           title='A. Effect-direction agreement ($N = 100$)')
    ax.grid(alpha=0.2)

    # Panel B: Effect Pearson r vs MSE
    ax = axes[1]
    mses, rs, rhos = [], [], []
    for r in publication_records:
        m = r['publication_comparison']['log2_fold_change']['original']
        mses.append(m['mse'])
        rs.append(m['pearson_r'])
        rhos.append(m['spearman_rho'])
        col, mk, sz, z, _ = pub_style(r['study_id'])
        ax.scatter(m['mse'], m['pearson_r'], color=col, marker=mk, s=sz, alpha=0.82, edgecolors='white', lw=0.35, zorder=z)
    ax.set_xscale('symlog', linthresh=1e-6)
    ax.axhline(1.0, color=MUTED, ls='--', lw=0.8)
    ax.axvline(0.0, color=MUTED, ls='--', lw=0.8)
    ax.text(0.03, 0.06,
            f'Median Pearson $r$ = {np.median(rs):.3f}\nMedian Spearman $\\rho$ = {np.median(rhos):.3f}\nMedian MSE = {np.median(mses):.5f}\nExact full tables: 0/100',
            transform=ax.transAxes, ha='left', va='bottom', fontsize=8.2,
            bbox=dict(boxstyle='round,pad=0.28', fc='#f8fafc', ec=LIGHT_GRAY))
    for sid_ann, dx, dy in [('GSE192601', -18, -14), ('EMTAB17279_COL2A1', -40, 12)]:
        rec = next(r for r in publication_records if r['study_id'] == sid_ann)
        m = rec['publication_comparison']['log2_fold_change']['original']
        ax.annotate(sid_ann, xy=(m['mse'], m['pearson_r']), xytext=(dx, dy), textcoords='offset points',
                    fontsize=7.2, color=INK, arrowprops=dict(arrowstyle='->', color=MUTED, lw=0.7))
    ax.set(xlim=(-2e-7, 12), ylim=(0.15, 1.05), xlabel=r'Effect-size ($\log_2\mathrm{FC}$) MSE (0 = equal)',
           ylabel=r'Effect-size Pearson $r$ (1 = linear match)',
           title=r'B. High correlation coexists with nonzero MSE')
    ax.grid(alpha=0.2)

    # Panel C: Effect-size tolerance profile
    ax = axes[2]
    tol_keys = ['0', '1e-06', '0.001', '0.01', '0.05', '0.1', '0.5', '1']
    tol_labels = ['0\n(exact)', r'$10^{-6}$', r'$10^{-3}$', '0.01', '0.05', '0.1', '0.5', '1.0']
    q25, q50, q75 = [], [], []
    for tk in tol_keys:
        fracs = []
        for r in publication_records:
            f = r['publication_comparison']['log2_fold_change']
            n = f['original']['n']
            fracs.append(100.0 * f['within_absolute'].get(tk, 0) / n if n else 0.0)
        q25.append(np.percentile(fracs, 25))
        q50.append(np.median(fracs))
        q75.append(np.percentile(fracs, 75))
    x = np.arange(len(tol_keys))
    ax.fill_between(x, q25, q75, color='#4e79a7', alpha=0.22, label='Interquartile range (25th-75th)')
    ax.plot(x, q50, '-o', color='#1d4f7c', lw=2.0, markersize=6, label='Median across 100 publications')
    for xi, m_val in zip(x, q50):
        if m_val > 92:
            ax.text(xi, m_val - 7.5, f'{m_val:.0f}%', ha='center', va='top', fontsize=7.8, color=INK)
        else:
            ax.text(xi, m_val + 4.5, f'{m_val:.0f}%', ha='center', va='bottom', fontsize=7.8, color=INK)
    ax.set(xticks=x, xticklabels=tol_labels, ylim=(-3, 107),
           xlabel=r'Allowed $|\Delta \log_2\mathrm{FC}|$ tolerance',
           ylabel='Eligible shared genes within tolerance (%)',
           title='C. Effect-size tolerance profile ($N = 100$)')
    ax.legend(frameon=False, fontsize=8, loc='lower right')
    ax.grid(alpha=0.2)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncols=3, frameon=False, fontsize=9.5)
    fig.suptitle('Figure 9. Group 1 ($N = 100$ matched publications): effect-direction agreement, correlation versus MSE, and tolerance bands',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig10_pvalue_deg_agreement_group1(publication_records, cases):
    """Figure 10. Raw p-value, adjusted p-value, p-ratio tolerances, and common-rule DEG agreement (N = 100)."""
    style()
    confirmed_ids = {c['study_id'] for c in cases}
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.2), layout='constrained')

    def pub_style(sid):
        if sid in IDENTICAL_DEG_STUDIES:
            return IDENTICAL_COLOR, 'D', 46, 4, 'Identical DEG set (n=5)'
        if sid in confirmed_ids:
            return HIGHLIGHT_COLOR, 's', 40, 3, 'Confirmed covariate issue (n=13)'
        return '#4e79a7', 'o', 26, 2, 'Other publications (n=82)'

    # Panels A & B: Raw-p and Adj-p median ratio vs -log10 Pearson r
    for ax, field, p_title in [
        (axes[0, 0], 'p_value', r'A. Raw $p$-value: relative ratio vs $-\log_{10}$ Pearson $r$ ($N = 100$)'),
        (axes[0, 1], 'adjusted_p_value', r'B. Adjusted $p$-value: relative ratio vs $-\log_{10}$ Pearson $r$ ($n = 99$)'),
    ]:
        rats, rs, mses = [], [], []
        seen = set()
        for r in publication_records:
            p = r['publication_comparison'][field]
            rat = p['ratios']['median']
            pr = p['negative_log10']['pearson_r']
            mse = p['negative_log10']['mse']
            if rat is not None:
                rats.append(rat)
            if mse is not None:
                mses.append(mse)
            if rat is not None and pr is not None:
                rs.append(pr)
                col, mk, sz, z, lbl = pub_style(r['study_id'])
                ax.scatter(rat, pr, color=col, marker=mk, s=sz, alpha=0.82, edgecolors='white', lw=0.35, zorder=z,
                           label=lbl if (lbl not in seen and field == 'p_value') else None)
                seen.add(lbl)
        ax.set_xscale('log')
        ax.axvline(1.0, color=MUTED, ls='--', lw=0.8)
        ax.axhline(1.0, color=MUTED, ls='--', lw=0.8)
        extra = '\nUnassessed: GSE216264 (constant q)' if field == 'adjusted_p_value' else ''
        ax.text(0.97, 0.06,
                f'Median ratio = {np.median(rats):.2f}x\nMedian $-\\log_{{10}}$ $r$ = {np.median(rs):.3f}\nMedian $-\\log_{{10}}$ MSE = {np.median(mses):.3f}{extra}',
                transform=ax.transAxes, ha='right', va='bottom', fontsize=8.1,
                bbox=dict(boxstyle='round,pad=0.28', fc='#f8fafc', ec=LIGHT_GRAY))
        for sid_ann, dx, dy in [('OCONNELL2023_WB', -75, -14), ('GSE223796', -58, -16)]:
            rec = next(r for r in publication_records if r['study_id'] == sid_ann)
            p = rec['publication_comparison'][field]
            if p['ratios']['median'] and p['negative_log10']['pearson_r']:
                ax.annotate(sid_ann, xy=(p['ratios']['median'], p['negative_log10']['pearson_r']),
                            xytext=(dx, dy), textcoords='offset points', fontsize=7.2, color=INK,
                            arrowprops=dict(arrowstyle='->', color=MUTED, lw=0.7))
        ax.set(xlim=(0.85, 5e5), ylim=(-0.02, 1.06),
               xlabel=r'Median positive $p$-value ratio $\max(p_1, p_2)/\min(p_1, p_2)$ (1 = equal)',
               ylabel=r'$-\log_{10}$ Pearson $r$ (1 = linear match)', title=p_title)
        ax.grid(alpha=0.2)

    # Panel C: Positive p-value ratio tolerance profile
    ax = axes[1, 0]
    rat_keys = ['1', '1.01', '1.05', '1.1', '2', '10']
    rat_labels = ['1x\n(exact)', '1.01x', '1.05x', '1.1x', '2x', '10x']
    x = np.arange(len(rat_keys))
    for field, lbl, col, offset in [
        ('p_value', 'Raw $p$-value (median & IQR)', '#4e79a7', -0.06),
        ('adjusted_p_value', 'Adjusted $p$-value (median & IQR)', '#1f8a70', 0.06),
    ]:
        q25, q50, q75 = [], [], []
        for rk in rat_keys:
            fracs = []
            for r in publication_records:
                rt = r['publication_comparison'][field]['ratios']
                if rt['n']:
                    fracs.append(100.0 * rt['within_factor'].get(rk, 0) / rt['n'])
            q25.append(np.percentile(fracs, 25))
            q50.append(np.median(fracs))
            q75.append(np.percentile(fracs, 75))
        ax.fill_between(x + offset, q25, q75, color=col, alpha=0.18)
        ax.plot(x + offset, q50, '-o', color=col, lw=2.0, markersize=5.5, label=lbl)
    ax.set(xticks=x, xticklabels=rat_labels, ylim=(-3, 107),
           xlabel=r'Allowed positive $p$-value ratio ($\leq$ factor)',
           ylabel='Eligible positive-$p$ genes within tolerance (%)',
           title=r'C. Positive $p$-value ratio tolerance profile ($N = 100$)')
    ax.legend(frameon=False, fontsize=8.5, loc='lower right')
    ax.grid(alpha=0.2)

    # Panel D: Published vs agent common-rule DEGs
    ax = axes[1, 1]
    max_deg = 1
    for r in publication_records:
        d = r['publication_comparison']['standard_rule']
        x_val = d['first_DEGs'] + 1
        y_val = d['second_DEGs'] + 1
        max_deg = max(max_deg, x_val, y_val)
        col, mk, sz, z, _ = pub_style(r['study_id'])
        ax.scatter(x_val, y_val, color=col, marker=mk, s=sz, alpha=0.82, edgecolors='white', lw=0.35, zorder=z)
    ax.plot([0.8, max_deg * 1.4], [0.8, max_deg * 1.4], color=INK, ls='--', lw=1.0, alpha=0.7)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set(xlim=(0.8, max_deg * 1.4), ylim=(0.8, max_deg * 1.4),
           xlabel='Published common-rule DEGs (+1, log scale)',
           ylabel='Blind-agent common-rule DEGs (+1, log scale)',
           title='D. Common-rule DEG counts: published vs blind agent')
    ax.text(0.03, 0.94, 'Identical signed DEG sets: 5/100\n(4 studies with 0 DEGs; 1 with 4 DEGs:\nGSE111016, GSE263570, GSE207593,\nGSE216264, SHCHUKINA2021_MONOCYTE)',
            transform=ax.transAxes, ha='left', va='top', fontsize=7.7, color=IDENTICAL_COLOR,
            bbox=dict(boxstyle='round,pad=0.25', fc='#eff6ff', ec=IDENTICAL_COLOR, lw=0.7))
    ax.grid(alpha=0.2)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside lower center', ncols=3, frameon=False, fontsize=9.5)
    fig.suptitle('Figure 10. Group 1 ($N = 100$ matched publications): $p$-value closeness, ratio tolerances, and common-rule DEG counts',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig11_all_vs_deg_subset_group1(publication_records):
    """Figure 11. All shared genes vs publication-reported DEGs and unassessed DEG coverage (n = 89)."""
    style()
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.0), layout='constrained')

    all_dir, deg_dir = [], []
    all_r, deg_r = [], []
    all_qr, deg_qr = [], []
    cov_rows = []
    for r in publication_records:
        pc = r['publication_comparison']
        std = pc['standard_rule']
        if std['first_DEGs'] <= 0:
            continue
        pdeg = r.get('publication_standard_DEG_comparison')
        if not pdeg and r.get('publication_DEG_subsets'):
            pdeg = next(iter(r['publication_DEG_subsets'].values()))
        if pdeg and pdeg['log2_fold_change']['original']['n'] > 0:
            all_dir.append(100.0 * pc['log2_fold_change']['same_direction'] / pc['log2_fold_change']['original']['n'])
            deg_dir.append(100.0 * pdeg['log2_fold_change']['same_direction'] / pdeg['log2_fold_change']['original']['n'])
            if pdeg['log2_fold_change']['original']['pearson_r'] is not None:
                all_r.append(pc['log2_fold_change']['original']['pearson_r'])
                deg_r.append(pdeg['log2_fold_change']['original']['pearson_r'])
            if pdeg['adjusted_p_value']['ratios']['median'] is not None and pc['adjusted_p_value']['ratios']['median'] is not None:
                all_qr.append(pc['adjusted_p_value']['ratios']['median'])
                deg_qr.append(pdeg['adjusted_p_value']['ratios']['median'])
        pub_n = std['first_DEGs']
        ov = std['overlap']
        unass = std['first_positive_unassessed_in_second']
        dis = max(0, pub_n - ov - unass)
        cov_rows.append((ov / pub_n, dis / pub_n, unass / pub_n, r['study_id']))

    # Panel A: Direction agreement all vs reported DEGs
    ax = axes[0, 0]
    ax.scatter(all_dir, deg_dir, s=30, color='#1f8a70', alpha=0.78, edgecolors='white', lw=0.35)
    ax.plot([60, 101], [60, 101], color=MUTED, ls='--', lw=0.9)
    n_exact = sum(v >= 99.9999 for v in deg_dir)
    ax.text(0.04, 0.08,
            f'Median all genes: {np.median(all_dir):.1f}%\nMedian reported DEGs: {np.median(deg_dir):.1f}%\n100% sign match on DEGs: {n_exact}/{len(deg_dir)}\nMinimum on DEGs: {min(deg_dir):.1f}%',
            transform=ax.transAxes, ha='left', va='bottom', fontsize=8.3,
            bbox=dict(boxstyle='round,pad=0.28', fc='#f0f9f6', ec=AGENT_COLOR, lw=0.7))
    ax.set(xlim=(62, 101.5), ylim=(62, 101.5), xlabel='Effect-direction agreement: all shared genes (%)',
           ylabel='Effect-direction agreement: published DEGs (%)',
           title=f'A. Direction agreement tightens on published DEGs ($n = {len(deg_dir)}$)')
    ax.grid(alpha=0.2)

    # Panel B: Effect Pearson r all vs reported DEGs
    ax = axes[0, 1]
    ax.scatter(all_r, deg_r, s=30, color='#4e79a7', alpha=0.78, edgecolors='white', lw=0.35)
    ax.plot([0.2, 1.02], [0.2, 1.02], color=MUTED, ls='--', lw=0.9)
    ax.text(0.04, 0.08,
            f'Median all genes: $r$ = {np.median(all_r):.3f}\nMedian reported DEGs: $r$ = {np.median(deg_r):.3f}',
            transform=ax.transAxes, ha='left', va='bottom', fontsize=8.4,
            bbox=dict(boxstyle='round,pad=0.28', fc='#f8fafc', ec=LIGHT_GRAY))
    ax.set(xlim=(0.2, 1.03), ylim=(0.2, 1.03), xlabel=r'Effect Pearson $r$: all shared genes',
           ylabel=r'Effect Pearson $r$: published DEGs',
           title=f'B. Effect correlation on all genes vs published DEGs ($n = {len(deg_r)}$)')
    ax.grid(alpha=0.2)

    # Panel C: Adjusted-p median ratio all vs reported DEGs
    ax = axes[1, 0]
    ax.scatter(all_qr, deg_qr, s=30, color='#d9822b', alpha=0.78, edgecolors='white', lw=0.35)
    ax.plot([0.9, 5e5], [0.9, 5e5], color=MUTED, ls='--', lw=0.9)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.text(0.04, 0.92,
            f'Median all genes: {np.median(all_qr):.2f}x\nMedian reported DEGs: {np.median(deg_qr):.2f}x\n(small $p$-values amplify ratios)',
            transform=ax.transAxes, ha='left', va='top', fontsize=8.3,
            bbox=dict(boxstyle='round,pad=0.28', fc='#fef6ec', ec=BEFORE_COLOR, lw=0.7))
    ax.set(xlim=(0.9, 5e5), ylim=(0.9, 5e5), xlabel='Median adjusted-$p$ ratio: all shared genes',
           ylabel='Median adjusted-$p$ ratio: published DEGs',
           title=f'C. Relative adjusted-$p$ ratios widen on published DEGs ($n = {len(deg_qr)}$)')
    ax.grid(alpha=0.2)

    # Panel D: Stacked composition of published common-rule DEGs (called vs not-called vs unassessed)
    ax = axes[1, 1]
    cov_rows.sort(key=lambda x: (x[2], x[1]))
    xs = np.arange(len(cov_rows))
    ov_f = np.array([x[0] * 100.0 for x in cov_rows])
    dis_f = np.array([x[1] * 100.0 for x in cov_rows])
    un_f = np.array([x[2] * 100.0 for x in cov_rows])
    ax.bar(xs, ov_f, width=1.0, color=AGENT_COLOR, label='Called by blind agent')
    ax.bar(xs, dis_f, bottom=ov_f, width=1.0, color=BEFORE_COLOR, label='Assessed, not called by agent')
    ax.bar(xs, un_f, bottom=ov_f + dis_f, width=1.0, color='#94a3b8', label='Unassessed in agent table (missing/filtered)')
    n_gt10 = sum(x[2] > 0.10 for x in cov_rows)
    ax.text(0.03, 0.94, f'Median unassessed: {np.median(un_f):.1f}%\n>10% unassessed: {n_gt10}/{len(cov_rows)} studies',
            transform=ax.transAxes, ha='left', va='top', fontsize=8.2, color=INK,
            bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=MUTED, alpha=0.92))
    ax.set(xlim=(-0.5, len(cov_rows) - 0.5), ylim=(0, 102),
           xlabel=f'Publications with $\\geq 1$ published common-rule DEG (sorted by unassessed %, $n = {len(cov_rows)}$)',
           ylabel='Share of published common-rule DEGs (%)',
           title='D. Fate of published DEGs in the blind-agent table')
    ax.legend(frameon=True, facecolor='white', framealpha=0.9, fontsize=7.8, loc='lower left')

    fig.suptitle('Figure 11. Group 1: numerical agreement on all shared genes versus publication-reported DEGs and missing coverage',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig12_scatter_gallery_group1(root, publication_records):
    """Figure 12. Representative 3x3 gene-level scatter gallery spanning the 100-publication agreement spectrum."""
    style()
    by_sid = {r['study_id']: r for r in publication_records}
    gallery = [
        ('GSE144093', 'Near-exact DESeq2 match'),
        ('GSE207593', 'Identical DEG set (DESeq2)'),
        ('GSE263570', 'Identical DEG set (paired DESeq2)'),
        ('GSE111016', 'Identical DEG set (limma-voom)'),
        ('GSE205735', 'Stabilized DESeq2 (betaPrior)'),
        ('EMTAB17279_COL2A1', 'ashr-shrunk vs unshrunk LFC'),
        ('GSE52778', 'Cuffdiff vs paired DESeq2'),
        ('OCONNELL2023_WB', 'High LFC r, huge p-ratio outlier'),
        ('GSE192601', 'Largest effect-size MSE outlier'),
    ]
    fig, axes = plt.subplots(3, 3, figsize=(13.5, 12.6), layout='constrained')
    for ax, (sid, tag) in zip(axes.flat, gallery):
        rec = by_sid[sid]
        paper = read_table(Path(root) / rec['publication_path'])
        agent = read_table(Path(root) / rec['table_path'])
        shared = sorted(paper.keys() & agent.keys())
        pts = np.array(
            [(paper[g]['log2_fold_change'], agent[g]['log2_fold_change']) for g in shared
             if paper[g]['log2_fold_change'] is not None and agent[g]['log2_fold_change'] is not None],
            dtype=float
        ).reshape(-1, 2)
        if len(pts):
            ax.scatter(pts[:, 0], pts[:, 1], s=4, alpha=0.22, color='#2b6cb0', linewidths=0, rasterized=True)
            lo = float(np.percentile(pts, 0.2))
            hi = float(np.percentile(pts, 99.8))
            span = max(hi - lo, 2.0)
            lim_lo, lim_hi = lo - 0.08 * span, hi + 0.08 * span
            ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], color=INK, ls='--', lw=0.9)
            ax.set_xlim(lim_lo, lim_hi)
            ax.set_ylim(lim_lo, lim_hi)
        c = rec['publication_comparison']
        lfc = c['log2_fold_change']['original']
        qrat = c['adjusted_p_value']['ratios']['median']
        ax.set_title(f'{sid}: {tag}', fontsize=9.5, fontweight='bold')
        ax.text(0.03, 0.96,
                f"n = {lfc['n']:,} genes\n$r$ = {lfc['pearson_r']:.3f}, MSE = {lfc['mse']:.2g}\nadj-$p$ ratio = {qrat:.2g}x",
                transform=ax.transAxes, ha='left', va='top', fontsize=7.8,
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec=LIGHT_GRAY, alpha=0.9))
        ax.grid(alpha=0.18)
    for ax in axes[-1]:
        ax.set_xlabel(r'Published $\log_2$ fold change')
    for ax in axes[:, 0]:
        ax.set_ylabel(r'Blind-agent $\log_2$ fold change')
    fig.suptitle('Figure 12. Group 1: representative gene-level scatter gallery across the 100-publication agreement spectrum',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig13_explanations_group1(root, publication_records, cases):
    """Figure 13. Evidence explaining published-versus-agent differences across the 100 matched publications."""
    style()
    confirmed_ids = {c['study_id'] for c in cases}
    fig, axes = plt.subplots(2, 2, figsize=(15.0, 9.2), layout='constrained')
    rng = np.random.default_rng(23)

    sw_groups = defaultdict(list)
    est_groups = defaultdict(list)
    rule_pairs = []
    rev_counts = Counter()

    for r in publication_records:
        spec = _load_spec(root, r)
        sw = _classify_software(r, spec)
        est = _classify_estimator(r, spec)
        qrat = r['publication_comparison']['adjusted_p_value']['ratios']['median']
        mse = r['publication_comparison']['log2_fold_change']['original']['mse']
        if qrat is not None:
            sw_groups[sw].append(qrat)
        est_groups[est].append(mse)
        p_rule_n = _paper_rule_deg_count(r)
        if p_rule_n is not None:
            rule_pairs.append((p_rule_n, r['publication_comparison']['standard_rule']['first_DEGs']))
        rev_counts[_classify_review(r, confirmed_ids)] += 1

    # Panel A: Adjusted-p ratio by original statistical software
    ax = axes[0, 0]
    sw_order = ['DESeq2', 'edgeR', 'limma/voom', 'Cuffdiff', 'sleuth', 'Other / unspecified']
    sw_cols = ['#1f8a70', '#4e79a7', '#d9822b', '#c0392b', '#7c3aed', '#94a3b8']
    for i, sw in enumerate(sw_order):
        vals = np.array(sw_groups[sw], dtype=float)
        if not len(vals):
            continue
        y = i + rng.uniform(-0.18, 0.18, size=len(vals))
        ax.scatter(vals, y, s=26, color=sw_cols[i], alpha=0.72, edgecolors='white', lw=0.3)
        med = float(np.median(vals))
        ax.scatter([med], [i], s=75, color=sw_cols[i], edgecolors=INK, lw=1.1, zorder=4)
        ax.text(1.5e5, i, f'n={len(vals)}, med {med:.2f}x', ha='right', va='center', fontsize=8, color=INK)
    ax.set_xscale('log')
    ax.axvline(1.0, color=MUTED, ls='--', lw=0.9)
    ax.set(xlim=(0.85, 2.5e5), yticks=range(len(sw_order)), yticklabels=sw_order,
           xlabel='Median positive adjusted-$p$ ratio (1 = equal)',
           title='A. Relative $p$-value gap by original published software')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    # Panel B: Effect-size MSE by documented effect estimator
    ax = axes[0, 1]
    est_order = ['Documented unshrunk', 'Documented stabilized / shrunk', 'Abundance ratio / sleuth', 'Shrinkage unspecified']
    est_cols = ['#1f8a70', '#7c3aed', '#c0392b', '#64748b']
    for i, est in enumerate(est_order):
        vals = np.array(est_groups[est], dtype=float)
        if not len(vals):
            continue
        y = i + rng.uniform(-0.18, 0.18, size=len(vals))
        ax.scatter(vals, y, s=26, color=est_cols[i], alpha=0.72, edgecolors='white', lw=0.3)
        med = float(np.median(vals))
        ax.scatter([med], [i], s=75, color=est_cols[i], edgecolors=INK, lw=1.1, zorder=4)
        ax.text(1200, i, f'n={len(vals)}, med {med:.3g}', ha='right', va='center', fontsize=8, color=INK)
    ax.set_xscale('symlog', linthresh=1e-6)
    ax.axvline(0.0, color=MUTED, ls='--', lw=0.9)
    ax.set(xlim=(-2e-7, 1600), xticks=[0, 1e-6, 1e-4, 1e-2, 1.0, 100.0],
           yticks=range(len(est_order)), yticklabels=est_order,
           xlabel=r'Effect-size ($\log_2\mathrm{FC}$) MSE (0 = equal)',
           title='B. Effect-size MSE by documented estimator status')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    # Panel C: Paper rule vs common rule on the EXACT SAME published table
    ax = axes[1, 0]
    rp = np.array(rule_pairs, dtype=float)
    same_mask = rp[:, 0] == rp[:, 1]
    ax.scatter(rp[same_mask, 0] + 1, rp[same_mask, 1] + 1, s=30, color='#1f8a70', alpha=0.8, label=f'Same count ({int(same_mask.sum())}/{len(rp)})')
    ax.scatter(rp[~same_mask, 0] + 1, rp[~same_mask, 1] + 1, s=32, color='#d9822b', alpha=0.82, label=f'Different count ({int((~same_mask).sum())}/{len(rp)})')
    mx = float(rp.max()) + 10
    ax.plot([0.8, mx], [0.8, mx], color=INK, ls='--', lw=0.9)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set(xlim=(0.8, mx * 1.4), ylim=(0.8, mx * 1.4),
           xlabel='Published DEGs under original paper rule (+1, log)',
           ylabel='Published DEGs under common rule (+1, log)',
           title=f'C. Rule choice changes DEG counts on the same table ($n = {len(rp)}$)')
    ax.legend(frameon=False, fontsize=8.5, loc='lower right')
    ax.grid(alpha=0.2)

    # Panel D: Mutually exclusive independent covariate-review breakdown across 100 studies
    ax = axes[1, 1]
    rev_order = [
        ('No justified omission', '#64748b'),
        ('Original already adjusted', '#4e79a7'),
        ('Confirmed covariate issue', HIGHLIGHT_COLOR),
        ('Unresolved / unavailable metadata', '#d9822b'),
        ('Confounded / not estimable', '#7c3aed'),
        ('Inferred omission (no code)', '#0891b2'),
    ]
    for i, (cat, col) in enumerate(rev_order):
        cnt = rev_counts[cat]
        if cat == 'Confirmed covariate issue':
            ax.barh(i, 12, height=0.62, color=AGENT_COLOR, label='Blind agent adjusted (12)')
            ax.barh(i, 1, left=12, height=0.62, color=LOST_COLOR, label='Blind agent omitted age (1: Roy 2025)')
            ax.text(14.2, i, '13 (12 agent adj., 1 omitted)', va='center', fontsize=8.3, fontweight='bold', color=HIGHLIGHT_COLOR)
        else:
            ax.barh(i, cnt, height=0.62, color=col, alpha=0.88)
            ax.text(cnt + 1.0, i, f'{cnt}/100', va='center', fontsize=8.5, color=INK)
    ax.set(yticks=range(len(rev_order)), yticklabels=[x[0] for x in rev_order], xlim=(0, 62),
           xlabel='Publications (out of 100; mutually exclusive)',
           title='D. Independent covariate-review classification ($N = 100$)')
    ax.invert_yaxis()
    ax.legend(frameon=False, fontsize=7.8, loc='lower right')
    ax.grid(axis='x', alpha=0.2)

    fig.suptitle('Figure 13. Group 1 ($N = 100$ matched publications): methodological and modeling factors explaining published-versus-agent differences',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig14_agent_covariate_behavior_group1(root, publication_records, cases):
    """Figure 14. Blind-agent covariate design choices and alignment with independent review (N = 100)."""
    style()
    confirmed_ids = {c['study_id'] for c in cases}
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 5.4), layout='constrained')

    n_cov_bins = Counter()
    term_types = Counter()
    align_mat = Counter()
    rev_rows = [
        'Confirmed covariate issue (13)',
        'Original already adjusted (21)',
        'Inferred omission, no code (1)',
        'No justified omission (51)',
        'Confounded / not estimable (1)',
        'Unresolved / unavailable (13)',
    ]
    rev_key_map = {
        'Confirmed covariate issue': rev_rows[0],
        'Original already adjusted': rev_rows[1],
        'Inferred omission (no code)': rev_rows[2],
        'No justified omission': rev_rows[3],
        'Confounded / not estimable': rev_rows[4],
        'Unresolved / unavailable metadata': rev_rows[5],
    }

    for r in publication_records:
        covs = _agent_covariate_terms(r)
        k = len(covs)
        n_cov_bins['0 (target only)' if k == 0 else ('1 covariate' if k == 1 else ('2-3 covariates' if k <= 3 else '4+ covariates'))] += 1
        for t in covs:
            tl = t.lower()
            if any(w in tl for w in ['donor', 'patient', 'subject', 'pair', 'mouse', 'unit', 'individual', 'line', 'animal']):
                term_types['Donor / biological unit'] += 1
            elif 'sex' in tl or 'gender' in tl:
                term_types['Sex'] += 1
            elif 'age' in tl:
                term_types['Age'] += 1
            elif any(w in tl for w in ['batch', 'lane', 'plate', 'run', 'prep', 'seq', 'source', 'center', 'site', 'pool', 'exp', 'cohort', 'block', 'harvest', 'flowcell', 'institution']):
                term_types['Batch / source / center'] += 1
            else:
                term_types['RNA quality / PMI / tissue / other'] += 1

        rev = rev_key_map[_classify_review(r, confirmed_ids)]
        if r['study_id'] == 'GSE159984_ROY2025':
            action = 'Adjusted other,\nomitted key cov.'
        elif k == 0:
            action = 'Kept target-only\nbaseline'
        else:
            action = 'Added covariate(s)\nto primary model'
        align_mat[(rev, action)] += 1

    # Panel A: Covariate count & type added by blind agent
    ax = axes[0]
    type_order = [
        'Donor / biological unit',
        'Sex',
        'Age',
        'Batch / source / center',
        'RNA quality / PMI / tissue / other',
    ]
    vals = [term_types[t] for t in type_order]
    cols = ['#1f8a70', '#4e79a7', '#d9822b', '#7c3aed', '#64748b']
    ax.barh(range(len(type_order)), vals, height=0.6, color=cols, alpha=0.9)
    for i, v in enumerate(vals):
        ax.text(v + 0.8, i, f'{v} terms', va='center', fontsize=8.5, color=INK)
    summary_txt = (
        f"Primary-model covariate count ($N = 100$):\n"
        f"  0 covariates (target only): {n_cov_bins['0 (target only)']}\n"
        f"  1 covariate: {n_cov_bins['1 covariate']}\n"
        f"  2-3 covariates: {n_cov_bins['2-3 covariates']}\n"
        f"  4+ covariates: {n_cov_bins['4+ covariates']}"
    )
    ax.text(0.97, 0.96, summary_txt, transform=ax.transAxes, ha='right', va='top', fontsize=8.2,
            bbox=dict(boxstyle='round,pad=0.3', fc='#f8fafc', ec=LIGHT_GRAY))
    ax.set(yticks=range(len(type_order)), yticklabels=type_order, xlim=(0, max(vals) + 28),
           xlabel='Covariate terms included in blind-agent primary models',
           title='A. Recorded covariates selected by the blind agent ($N = 100$)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    # Panel B: Cross-tabulated alignment heatmap
    ax = axes[1]
    actions = ['Kept target-only\nbaseline', 'Added covariate(s)\nto primary model', 'Adjusted other,\nomitted key cov.']
    mat = np.zeros((len(rev_rows), len(actions)), dtype=int)
    for i, rv in enumerate(rev_rows):
        for j, ac in enumerate(actions):
            mat[i, j] = align_mat[(rv, ac)]
    ax.imshow(mat, cmap='Blues', aspect='auto', vmin=0, vmax=max(1, mat.max()))
    for i in range(len(rev_rows)):
        for j in range(len(actions)):
            v = mat[i, j]
            col_txt = 'white' if v > 0.55 * mat.max() else (LOST_COLOR if (i == 0 and j == 2 and v > 0) else INK)
            ax.text(j, i, str(v), ha='center', va='center', fontsize=10,
                    fontweight='bold' if v > 0 else 'normal', color=col_txt)
    ax.set(xticks=range(len(actions)), xticklabels=actions, yticks=range(len(rev_rows)), yticklabels=rev_rows,
           title='B. Blind-agent model choice vs independent review ($N = 100$)')
    ax.set_xlabel('Blind-agent primary design action')

    fig.suptitle('Figure 14. Group 1 ($N = 100$ matched publications): blind-agent covariate selection and alignment with independent review',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


# ---------------------------------------------------------------------------
# SECTION 2, GROUP 2 FIGURES: INITIAL-3 MULTI-MODEL/REPEAT ZOOM-IN (Figures 15 to 16)
# ---------------------------------------------------------------------------

def fig15_initial3_stability_group2(root, all_publication_records):
    """Figure 15. Published-table agreement stability across 6 model settings x 5 repeats on initial 3 studies (N = 90)."""
    style()
    fig, axes = plt.subplots(3, 3, figsize=(15.5, 11.2), layout='constrained')
    rng = np.random.default_rng(31)

    for col_idx, sid in enumerate(INITIAL_STUDIES):
        sub = [r for r in all_publication_records if r['study_id'] == sid]
        anchor = next(r for r in sub if r['config_id'] == 'opus-xhigh' and r['repeat'] == 1)

        # Row 0: Anchor published vs agent LFC scatter
        ax = axes[0, col_idx]
        paper = read_table(Path(root) / anchor['publication_path'])
        agent = read_table(Path(root) / anchor['table_path'])
        shared = sorted(paper.keys() & agent.keys())
        pts = np.array(
            [(paper[g]['log2_fold_change'], agent[g]['log2_fold_change']) for g in shared
             if paper[g]['log2_fold_change'] is not None and agent[g]['log2_fold_change'] is not None],
            dtype=float
        ).reshape(-1, 2)
        ax.scatter(pts[:, 0], pts[:, 1], s=4, alpha=0.22, color='#2b6cb0', linewidths=0, rasterized=True)
        lo, hi = float(pts.min()), float(pts.max())
        pad = max(0.05 * (hi - lo), 0.2)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=INK, ls='--', lw=0.9)
        lfc_m = anchor['publication_comparison']['log2_fold_change']['original']
        ax.set(xlim=(lo - pad, hi + pad), ylim=(lo - pad, hi + pad),
               xlabel=r'Published $\log_2$ fold change',
               ylabel=r'Agent $\log_2$ fold change' if col_idx == 0 else '',
               title=f'{sid} (30 runs): anchor $r$ = {lfc_m["pearson_r"]:.4f}')
        ax.grid(alpha=0.18)

        # Row 1: Effect MSE and -log10 adj-p MSE across all 6 models x 5 repeats
        ax = axes[1, col_idx]
        for i, cfg in enumerate(CONFIGS):
            grp = sorted([r for r in sub if r['config_id'] == cfg], key=lambda x: x['repeat'])
            lfc_mses = [r['publication_comparison']['log2_fold_change']['original']['mse'] for r in grp]
            q_mses = [r['publication_comparison']['adjusted_p_value']['negative_log10']['mse'] for r in grp]
            y_j = i + rng.uniform(-0.14, 0.14, size=len(grp))
            ax.scatter(lfc_mses, y_j, s=30, color='#4e79a7', alpha=0.8, label=r'Effect ($\log_2\mathrm{FC}$) MSE' if (col_idx == 0 and i == 0) else None)
            ax.scatter(q_mses, y_j, s=30, color='#d9822b', marker='s', alpha=0.8, label=r'Adjusted-$p$ ($-\log_{10}$) MSE' if (col_idx == 0 and i == 0) else None)
            if cfg == 'opus-xhigh':
                ax.scatter([lfc_mses[0], q_mses[0]], [i, i], s=90, facecolors='none', edgecolors=HIGHLIGHT_COLOR, lw=1.6, zorder=5,
                           label='Group 1 anchor (Opus xhigh, r1)' if col_idx == 0 else None)
        ax.set_xscale('log')
        ax.set(xlim=(5e-7, 0.3), yticks=range(6), yticklabels=CONFIG_NAMES if col_idx == 0 else [''] * 6,
               xlabel='MSE relative to published table (log scale)',
               title=f'{sid}: numerical MSE across all 30 runs')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=0.25)

        # Row 2: Common-rule DEG counts & published overlap across all 30 runs
        ax = axes[2, col_idx]
        pub_deg = anchor['publication_comparison']['standard_rule']['first_DEGs']
        for i, cfg in enumerate(CONFIGS):
            grp = sorted([r for r in sub if r['config_id'] == cfg], key=lambda x: x['repeat'])
            ag_degs = [r['publication_comparison']['standard_rule']['second_DEGs'] for r in grp]
            ovs = [r['publication_comparison']['standard_rule']['overlap'] for r in grp]
            ax.scatter(ag_degs, [i - 0.12] * len(grp), s=28, color=AGENT_COLOR, alpha=0.85,
                       label='Agent common-rule DEGs' if (col_idx == 0 and i == 0) else None)
            ax.scatter(ovs, [i + 0.12] * len(grp), s=28, color='#7c3aed', marker='^', alpha=0.85,
                       label='Shared DEGs with publication' if (col_idx == 0 and i == 0) else None)
        ax.axvline(pub_deg, color=PUB_COLOR, ls='--', lw=1.2, label='Published common-rule DEGs' if col_idx == 0 else None)
        ag_n0 = anchor['publication_comparison']['standard_rule']['second_DEGs']
        ov_n0 = anchor['publication_comparison']['standard_rule']['overlap']
        ax.text(0.97, 0.05, f'Agent: {ag_n0:,} | Shared: {ov_n0:,} | Pub: {pub_deg:,}',
                transform=ax.transAxes, ha='right', va='bottom', fontsize=7.8, color=INK,
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec=LIGHT_GRAY, alpha=0.92))
        lo_x = max(0, min(pub_deg, min(r['publication_comparison']['standard_rule']['overlap'] for r in sub)) * 0.85 - 5)
        hi_x = max(pub_deg, max(r['publication_comparison']['standard_rule']['second_DEGs'] for r in sub)) * 1.12 + 5
        ax.set(xlim=(lo_x, hi_x), yticks=range(6), yticklabels=CONFIG_NAMES if col_idx == 0 else [''] * 6,
               xlabel='Common-rule DEG count',
               title=f'{sid}: DEG count & overlap (all 30 runs identical)')
        ax.invert_yaxis()
        ax.grid(axis='x', alpha=0.25)

    h1, l1 = axes[1, 0].get_legend_handles_labels()
    h2, l2 = axes[2, 0].get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc='outside lower center', ncols=3, frameon=False, fontsize=9.2)
    fig.suptitle('Figure 15. Group 2 (Stability zoom-in on initial 3 publications, $N = 90$ runs): published-table agreement across 6 models and 5 repeats',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig16_initial3_operations_group2(all_publication_records):
    """Figure 16. Operational reliability, export checks, and model-call effort across the 90 initial-3 runs."""
    style()
    init90 = [r for r in all_publication_records if r['study_id'] in INITIAL_STUDIES]
    lookup = {(r['study_id'], r['config_id'], r['repeat']): r for r in init90}
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 6.2), layout='constrained')

    rows_idx = [(sid, cfg) for sid in INITIAL_STUDIES for cfg in CONFIGS]
    row_labels = [f'{sid} | {CONFIG_NAMES[CONFIGS.index(cfg)]}' for sid, cfg in rows_idx]

    # Panel A: Strict automatic check & exported-row tile grid (18 x 5)
    ax = axes[0]
    mat = np.zeros((18, 5))
    for i, (sid, cfg) in enumerate(rows_idx):
        for j, rep in enumerate(range(1, 6)):
            r = lookup[(sid, cfg, rep)]
            ok = r['checks']['table_matches_saved_object'] and r['checks']['target_effect']
            mat[i, j] = 1.0 if ok else 0.0
            txt = f"{r['table_rows']:,}" if not ok else 'OK'
            ax.text(j, i, txt, ha='center', va='center', fontsize=7.2,
                    color='white' if not ok else '#065f46', fontweight='bold' if not ok else 'normal')
    cmap_ok = matplotlib.colors.ListedColormap([LOST_COLOR, '#d1fae5'])
    ax.imshow(mat, cmap=cmap_ok, aspect='auto', vmin=0, vmax=1)
    for b in (5.5, 11.5):
        ax.axhline(b, color=INK, lw=1.4)
    ax.set(xticks=range(5), xticklabels=[f'r{k}' for k in range(1, 6)], yticks=range(18), yticklabels=row_labels,
           xlabel='Repeat number', title='A. Strict export & target checks (88/90 pass)')
    ax.tick_params(axis='y', labelsize=7.8)

    # Panel B: Strict submission vs formatting-only help (18 x 5)
    ax = axes[1]
    mat2 = np.zeros((18, 5))
    for i, (sid, cfg) in enumerate(rows_idx):
        for j, rep in enumerate(range(1, 6)):
            r = lookup[(sid, cfg, rep)]
            strict = r['strict_status'] == 'completed'
            mat2[i, j] = 1.0 if strict else 0.0
            ax.text(j, i, 'Strict' if strict else 'Fmt', ha='center', va='center', fontsize=7.2,
                    color='#1e3a8a' if strict else '#9a3412', fontweight='bold' if not strict else 'normal')
    cmap_sub = matplotlib.colors.ListedColormap(['#fed7aa', '#dbeafe'])
    ax.imshow(mat2, cmap=cmap_sub, aspect='auto', vmin=0, vmax=1)
    for b in (5.5, 11.5):
        ax.axhline(b, color=INK, lw=1.4)
    ax.set(xticks=range(5), xticklabels=[f'r{k}' for k in range(1, 6)], yticks=range(18), yticklabels=[''] * 18,
           xlabel='Repeat number', title='B. Report submission (83 strict, 7 format help)')

    # Panel C: Model calls per run across the 18 study-by-model rows
    ax = axes[2]
    rng = np.random.default_rng(37)
    for i, (sid, cfg) in enumerate(rows_idx):
        calls = [lookup[(sid, cfg, rep)]['model_calls'] for rep in range(1, 6)]
        ax.scatter(calls, i + rng.uniform(-0.14, 0.14, size=5), s=28, color=MODEL_COLORS[cfg], alpha=0.85, edgecolors='white', lw=0.3)
        ax.scatter([np.median(calls)], [i], s=55, color=MODEL_COLORS[cfg], edgecolors=INK, lw=0.9, zorder=4)
    for b in (5.5, 11.5):
        ax.axhline(b, color=INK, lw=1.2)
    ax.set(xlim=(7, 16.5), yticks=range(18), yticklabels=[''] * 18, xlabel='Model calls per run (bordered = median)',
           title='C. Interaction effort across all 90 runs')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)
    legend_handles = [
        matplotlib.lines.Line2D([], [], marker='o', color='w', markerfacecolor='#4e79a7', markersize=6.5, label='GPT-6.1-sol (light → dark: low → xhigh)'),
        matplotlib.lines.Line2D([], [], marker='o', color='w', markerfacecolor='#d96b38', markersize=6.5, label='Claude Opus 5.5 (light → dark: low → xhigh)'),
    ]
    fig.legend(handles=legend_handles, loc='outside lower center', ncols=2, frameon=False, fontsize=9.0)

    fig.suptitle('Figure 16. Group 2 ($N = 90$ runs on initial 3 publications): export checks, formatting assistance, and effort',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


# ---------------------------------------------------------------------------
# SECTION 3 FIGURES: 13 SUPPORTED COVARIATE CASES (Figures 17 to 31)
# ---------------------------------------------------------------------------

def fig17_covariate_overview(root, publication_records, cases):
    """Figure 17. Overview of the 13 independently supported covariate issues."""
    style()
    by_sid = {r['study_id']: r for r in publication_records}
    fig = plt.figure(figsize=(16.5, 7.8), layout='constrained')
    gs = gridspec.GridSpec(1, 3, figure=fig, width_ratios=[1.45, 1.15, 1.35], wspace=0.08)

    n_cases = len(cases)
    y_pos = np.arange(n_cases)

    # Panel A: Audit status strip
    ax = fig.add_subplot(gs[0])
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.7, n_cases - 0.3)
    ax.invert_yaxis()
    ax.axis('off')
    ax.set_title('A. Omitted covariate, software & blind-agent verdict', loc='left', fontsize=10.5, fontweight='bold')

    headers = [(0.08, 'Study (n)'), (3.05, 'Omitted covariate'), (5.75, 'Orig.'), (7.38, 'Blind agent')]
    for hx, htxt in headers:
        ax.text(hx, -0.58, htxt, fontsize=8.5, fontweight='bold', color=MUTED, va='center')
    ax.axhline(-0.35, color=MUTED, lw=0.8)
    ax.axhline(6.5, color=INK, ls='--', lw=0.9)
    ax.text(0.08, 6.5, '  Repeated biological units (7) above  |  Demographic / handling (6) below',
            fontsize=7.3, color=MUTED, va='center', bbox=dict(fc='white', ec='none', pad=0.8))

    cov_short = {
        'GSE52778': 'Donor (4 paired)',
        'GSE134901': 'Donor (5 paired)',
        'GSE58434': 'Donor (10 paired)',
        'GSE130443': 'Donor (2; clones)',
        'CELIAC2021_TCELL': 'Cell line (5 lines)',
        'GSE223796': 'Recipient mouse (24)',
        'GSE266132': 'Donor in geno (20)',
        'GSE159984_ROY2025': 'Age & sex (85)',
        'SRP456327': 'Age (12)',
        'GSE130036': 'Age & sex (37)',
        'GSE221178': 'PMI, age, sex (16)',
        'GSE95243': 'Sex (11)',
        'SPEAQEASY2021': 'Age (38 donors)',
    }
    agent_badge = {
        'GSE159984_ROY2025': ('NO (omitted age)', LOST_COLOR, '#fef2f2'),
        'GSE266132': ('Yes (17 nonconv.*)', BEFORE_COLOR, '#fef6ec'),
        'GSE223796': ('Yes (omitted PCR*)', BEFORE_COLOR, '#fef6ec'),
        'SPEAQEASY2021': ('Yes (kept 2 genes*)', BEFORE_COLOR, '#fef6ec'),
    }
    for i, c in enumerate(cases):
        sid = c['study_id']
        r = by_sid[sid]
        n_s = len(_load_samples(root, r))
        sw = _classify_software(r, _load_spec(root, r)).replace('Other / unspecified', 'Other / unspec.')
        bg = '#f8fafc' if i % 2 == 0 else 'white'
        ax.add_patch(mpatches.Rectangle((0, i - 0.42), 10, 0.84, fc=bg, ec='none'))
        ax.text(0.08, i, f'{sid} ({n_s})', fontsize=7.9, fontweight='bold', va='center', color=INK)
        ax.text(3.05, i, cov_short[sid], fontsize=7.9, va='center', color=INK)
        ax.text(5.75, i, sw, fontsize=7.6, va='center', color=MUTED)
        b_txt, b_col, b_fc = agent_badge.get(sid, ('Yes (included)', AGENT_COLOR, '#ecfdf5'))
        ax.text(7.38, i, b_txt, fontsize=7.5, fontweight='bold', color=b_col, va='center',
                bbox=dict(boxstyle='round,pad=0.2', fc=b_fc, ec=b_col, lw=0.7))

    # Panel B: Diverging controlled lost / gained calls (symlog x-axis)
    ax = fig.add_subplot(gs[1])
    for i, c in enumerate(cases):
        ctrl = c['control']
        lost = ctrl['lost']
        gained = ctrl['gained']
        ax.barh(i, -lost, height=0.58, color=LOST_COLOR, alpha=0.88, label='Controlled calls lost' if i == 0 else None)
        ax.barh(i, gained, height=0.58, color=GAINED_COLOR, alpha=0.88, label='Controlled calls gained' if i == 0 else None)
        if lost > 0:
            ax.text(-lost * 1.15 - 1.5, i, f'-{lost:,}', ha='right', va='center', fontsize=7.6, color=LOST_COLOR)
        if gained > 0:
            ax.text(gained * 1.15 + 1.5, i, f'+{gained:,}', ha='left', va='center', fontsize=7.6, color=GAINED_COLOR)
        if c['study_id'] == 'SPEAQEASY2021':
            ax.text(12, i, 'Paper rule (q<0.20): 2 → 0', va='center', ha='left', fontsize=7.4, color=MUTED, style='italic')
    ax.axvline(0, color=INK, lw=1.0)
    ax.axhline(6.5, color=INK, ls='--', lw=0.9)
    ax.set_xscale('symlog', linthresh=10)
    ax.set(xlim=(-1200, 9000), yticks=y_pos, yticklabels=[''] * n_cases,
           xlabel='Controlled calls lost (-) / gained (+) on adding covariate',
           title='B. Controlled numerical consequence (isolated covariate)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)
    ax.legend(frameon=False, fontsize=8.0, loc='lower right')

    # Panel C: 4-marker separation of outputs on log10(1 + DEGs)
    ax = fig.add_subplot(gs[2])
    for i, c in enumerate(cases):
        pub_n = c['publication_DEGs']
        cb = c['control']['before']
        ca = c['control']['after']
        ag_n = c['agent_DEGs']
        ax.plot([pub_n + 1, cb + 1], [i, i], color=LIGHT_GRAY, lw=1.6, zorder=1)
        ax.plot([cb + 1, ca + 1], [i, i], color=CTRL_COLOR, lw=2.4, zorder=2)
        ax.scatter(pub_n + 1, i, s=48, color=PUB_COLOR, marker='o', zorder=4, label='Original published DEGs' if i == 0 else None)
        ax.scatter(cb + 1, i, s=52, color=BEFORE_COLOR, marker='s', zorder=4, label='Controlled before adjustment' if i == 0 else None)
        ax.scatter(ca + 1, i, s=60, color=CTRL_COLOR, marker='D', zorder=5, label='Controlled after adjustment' if i == 0 else None)
        ax.scatter(ag_n + 1, i, s=70, color=AGENT_COLOR, marker='*', zorder=6, label='Publication-blind agent DEGs' if i == 0 else None)
    ax.set_xscale('log')
    ax.axhline(6.5, color=INK, ls='--', lw=0.9)
    ax.set(xlim=(0.7, 9000), yticks=y_pos, yticklabels=[''] * n_cases,
           xlabel='DEG count (+1, log scale; purple bar = isolated covariate shift)',
           title='C. Separation of published, controlled, and blind-agent DEGs')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)
    ax.legend(frameon=False, fontsize=7.6, loc='lower right')

    fig.suptitle('Figure 17. Overview of the 13 independently supported covariate issues (* see qualifications in per-case figures)',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def fig18_highlighted_genes_synthesis(root, publication_records):
    """Figure 18. Synthesis of paper-highlighted biological genes across the supported covariate cases."""
    style()
    by_sid = {r['study_id']: r for r in publication_records}

    # Load exact controlled values for Roy 2025 and SPEAQEASY2021 directly from saved TSVs
    roy_ctrl = read_table(Path(root) / 'results/covariate-validation/controls-002/GSE159984_ROY2025/noReplacement_source_sex_age_noCook_noIF.tsv')
    spq_ctrl = {}
    spq_path = Path(root) / 'analysis/publication_scaleup/expansion100/broad/batch022-controls-001/SPEAQEASY2021/voom_source_fixed_weights_add_age.tsv'
    with spq_path.open() as handle:
        header = handle.readline().strip().split('\t')
        for line in handle:
            parts = line.strip().split('\t')
            if parts[0] in ('ENSG00000126368.6', 'ENSG00000269699.6'):
                spq_ctrl[parts[0]] = dict(log2_fold_change=float(parts[1]), adjusted_p_value=float(parts[5]))

    entries = [
        # (group, study_id, gene_symbol, ctrl_override_dict)
        ('Retained central findings', 'GSE52778', 'CRISPLD2', None),
        ('Retained central findings', 'GSE58434', 'CYP24A1', None),
        ('Retained central findings', 'GSE58434', 'CCL2', None),
        ('Retained central findings', 'GSE58434', 'CCL13', None),
        ('Retained central findings', 'GSE159984_ROY2025', 'IAPP', roy_ctrl),
        ('Retained central findings', 'GSE159984_ROY2025', 'PAX4', roy_ctrl),
        ('Retained central findings', 'GSE159984_ROY2025', 'SLC2A2', roy_ctrl),
        ('Retained central findings', 'GSE159984_ROY2025', 'FFAR4', roy_ctrl),
        ('Retained central findings', 'GSE159984_ROY2025', 'SFRP4', roy_ctrl),
        ('Retained central findings', 'GSE95243', 'IRS1', None),
        ('Retained central findings', 'GSE95243', 'TCF7L2', None),
        ('Retained central findings', 'GSE95243', 'STX1B', None),
        ('Retained central findings', 'GSE95243', 'SBK1', None),
        ('Gained support', 'GSE134901', 'IER3', None),
        ('Gained support', 'GSE58434', 'CXCL12', None),
        ('Gained support', 'GSE159984_ROY2025', 'IL7R', roy_ctrl),
        ('Weakened / lost support', 'GSE159984_ROY2025', 'PTGER2', roy_ctrl),
        ('Weakened / lost support', 'GSE95243', 'SCG3', None),
        ('Weakened / lost support', 'GSE95243', 'NEGR1', None),
        ('Weakened / lost support', 'GSE95243', 'KCTD13', None),
        ('Weakened / lost support', 'SPEAQEASY2021', 'NR1D1', spq_ctrl),
        ('Weakened / lost support', 'SPEAQEASY2021', 'ZIM2', spq_ctrl),
    ]

    cached_tables = {}
    parsed = []
    for grp, sid, gene, ctrl_tbl in entries:
        if sid not in cached_tables:
            r = by_sid[sid]
            cached_tables[sid] = (
                read_table(Path(root) / r['publication_path']),
                read_table(Path(root) / r['table_path']),
                _gene_symbol_map(root, r, CASE_HIGHLIGHT_GENES.get(sid, [])),
            )
        pub_t, ag_t, smap = cached_tables[sid]
        fid = smap.get(gene)
        p_row = pub_t.get(fid, {})
        a_row = ag_t.get(fid, {})
        c_row = ctrl_tbl.get(fid, {}) if ctrl_tbl else {}
        parsed.append((grp, sid, gene, p_row, a_row, c_row))

    fig, axes = plt.subplots(1, 2, figsize=(15.0, 8.6), layout='constrained', sharey=True)
    y = np.arange(len(parsed))
    labels = [f'{gene}  ({sid.replace("_ROY2025", " Roy")})' for _, sid, gene, _, _, _ in parsed]

    # Panel A: -log10 adjusted p-value (capped visually at 20 with marker note for >20)
    ax = axes[0]
    for i, (grp, sid, gene, p_row, a_row, c_row) in enumerate(parsed):
        pq = p_row.get('adjusted_p_value')
        aq = a_row.get('adjusted_p_value')
        cq = c_row.get('adjusted_p_value')
        def tx(v):
            if v is None or v <= 0:
                return None
            return min(-np.log10(v), 20.0)
        pv, av, cv = tx(pq), tx(aq), tx(cq)
        pts_x = [v for v in (pv, av, cv) if v is not None]
        if len(pts_x) >= 2:
            ax.plot([min(pts_x), max(pts_x)], [i, i], color=LIGHT_GRAY, lw=1.6, zorder=1)
        if pv is not None:
            ax.scatter(pv, i, s=55, color=PUB_COLOR, marker='o', zorder=3, label='Original published' if i == 0 else None)
        if av is not None:
            ax.scatter(av, i, s=62, color=AGENT_COLOR, marker='s', zorder=4, label='Publication-blind agent' if i == 0 else None)
        if cv is not None:
            ax.scatter(cv, i, s=68, color=CTRL_COLOR, marker='D', zorder=5, label='Separate investigator control (age-adjusted)' if i == 4 else None)
        if aq is not None and -np.log10(aq) > 20:
            ax.text(20.2, i, f'{-np.log10(aq):.0f}', va='center', fontsize=7.3, color=AGENT_COLOR, fontweight='bold')
    ax.axvline(-np.log10(0.05), color=INK, ls='--', lw=1.0, label='Common rule: $q = 0.05$')
    ax.axvline(-np.log10(0.20), color=MUTED, ls=':', lw=1.0, label='SPEAQeasy paper rule: $q = 0.20$')
    for b in (12.5, 15.5):
        ax.axhline(b, color=INK, ls='--', lw=0.8, alpha=0.6)
    ax.text(19.8, 0.3, 'Retained central findings', ha='right', va='top', fontsize=8.3, fontweight='bold', color=AGENT_COLOR)
    ax.text(19.8, 13.0, 'Gained adjusted-$p$ support', ha='right', va='top', fontsize=8.3, fontweight='bold', color='#2563eb')
    ax.text(19.8, 16.0, 'Weakened / lost support', ha='right', va='top', fontsize=8.3, fontweight='bold', color=LOST_COLOR)
    ax.set(xlim=(-0.3, 21.6), yticks=y, yticklabels=labels,
           xlabel=r'$-\log_{10}$ adjusted $p$-value (capped at 20; actual values printed when $> 20$)',
           title=r'A. Statistical significance shift ($-\log_{10} q$)')
    ax.invert_yaxis()
    ax.grid(axis='x', alpha=0.2)

    # Panel B: log2 fold change stability
    ax = axes[1]
    for i, (grp, sid, gene, p_row, a_row, c_row) in enumerate(parsed):
        pf = p_row.get('log2_fold_change')
        af = a_row.get('log2_fold_change')
        cf = c_row.get('log2_fold_change')
        pts_x = [v for v in (pf, af, cf) if v is not None]
        if len(pts_x) >= 2:
            ax.plot([min(pts_x), max(pts_x)], [i, i], color=LIGHT_GRAY, lw=1.6, zorder=1)
        if pf is not None:
            ax.scatter(pf, i, s=55, color=PUB_COLOR, marker='o', zorder=3)
        if af is not None:
            ax.scatter(af, i, s=62, color=AGENT_COLOR, marker='s', zorder=4)
        if cf is not None:
            ax.scatter(cf, i, s=68, color=CTRL_COLOR, marker='D', zorder=5)
    ax.axvline(0, color=MUTED, ls='-', lw=0.7)
    ax.axvline(-1, color=INK, ls='--', lw=0.9)
    ax.axvline(1, color=INK, ls='--', lw=0.9, label=r'Common rule: $|\log_2\mathrm{FC}| = 1$')
    for b in (12.5, 15.5):
        ax.axhline(b, color=INK, ls='--', lw=0.8, alpha=0.6)
    ax.set(xlim=(-3.2, 10.6), xlabel=r'$\log_2$ fold change (dashed lines at $\pm 1$)',
           title=r'B. Effect-size direction and magnitude stay consistent')
    ax.grid(axis='x', alpha=0.2)

    h0, l0 = axes[0].get_legend_handles_labels()
    h1, l1 = axes[1].get_legend_handles_labels()
    fig.legend(h0 + h1, l0 + l1, loc='outside lower center', ncols=3, frameon=False, fontsize=9.0)
    fig.suptitle('Figure 18. Paper-highlighted biological genes across supported covariate cases: intact findings vs changed support',
                 x=0.01, ha='left', fontsize=12, fontweight='bold')
    return fig


def _draw_sample_structure(ax, root, record, case):
    """Draw Panel A (recorded sample structure from samples.tsv) for one covariate case."""
    sid = case['study_id']
    rows = _load_samples(root, record)
    rng = np.random.default_rng(42)

    # 7 repeated biological unit / pairing studies -> pairing matrix
    if sid in ('GSE52778', 'GSE134901', 'GSE58434', 'GSE130443', 'CELIAC2021_TCELL', 'GSE223796', 'GSE266132'):
        if sid == 'CELIAC2021_TCELL':
            unit_key, grp_key = 'cell_line', 'condition'
            grp_order = ['t0', 't10', 't30', 't180']
        elif sid == 'GSE266132':
            unit_key, grp_key = 'donor_id', 'condition'
            grp_order = ['WT_0h', 'WT_4h', 'WT_12h', 'WT_24h', 'SNP_0h', 'SNP_4h', 'SNP_12h', 'SNP_24h']
        elif sid == 'GSE223796':
            unit_key, grp_key = 'biological_unit', 'tissue'
            grp_order = sorted({r.get(grp_key, '') for r in rows})
        else:
            unit_key = 'biological_unit' if sid == 'GSE134901' else ('donor' if 'donor' in rows[0] else 'biological_unit')
            grp_key = 'condition'
            grp_order = sorted({r.get(grp_key, '') for r in rows})

        units = sorted({r.get(unit_key, '') for r in rows})
        mat = np.zeros((len(units), len(grp_order)), dtype=int)
        u_idx = {u: i for i, u in enumerate(units)}
        g_idx = {g: j for j, g in enumerate(grp_order)}
        for r in rows:
            mat[u_idx[r.get(unit_key, '')], g_idx[r.get(grp_key, '')]] += 1

        ax.imshow(mat, cmap='YlGnBu', aspect='auto', vmin=0, vmax=max(1, mat.max()))
        for i in range(len(units)):
            for j in range(len(grp_order)):
                v = mat[i, j]
                if v > 0:
                    ax.text(j, i, str(v), ha='center', va='center',
                            fontsize=6.5 if len(units) > 15 else 8.5,
                            color='white' if v >= max(1, mat.max()) * 0.65 else INK, fontweight='bold')
        ax.set_xticks(range(len(grp_order)))
        ax.set_xticklabels(grp_order, rotation=25 if len(grp_order) > 3 else 0, ha='right' if len(grp_order) > 3 else 'center', fontsize=8)
        if len(units) <= 12:
            ax.set_yticks(range(len(units)))
            ax.set_yticklabels(units, fontsize=7.8)
        else:
            ax.set_yticks([0, len(units) // 2, len(units) - 1])
            ax.set_yticklabels([f'Unit 1', f'Unit {len(units)//2 + 1}', f'Unit {len(units)}'], fontsize=7.8)
        ax.set_ylabel(f'{len(units)} repeated biological units', fontsize=9)
        ax.set_xlabel(f'Condition / group ({len(rows)} samples total)', fontsize=9)
    else:
        # 6 demographic / tissue-handling studies -> covariate distribution by group
        conds = sorted({r['condition'] for r in rows})
        if sid == 'GSE95243':
            # Sex composition stacked bar
            sexes = sorted({r.get('sex', 'NA') for r in rows})
            s_cols = ['#d9822b', '#4e79a7', '#94a3b8']
            left = np.zeros(len(conds))
            for k, sx in enumerate(sexes):
                vals = np.array([sum(r['condition'] == c and r.get('sex') == sx for r in rows) for c in conds], dtype=float)
                ax.barh(range(len(conds)), vals, left=left, height=0.5, color=s_cols[k % len(s_cols)], label=f'Sex: {sx}')
                for ci, v in enumerate(vals):
                    if v > 0:
                        ax.text(left[ci] + v / 2, ci, f'{int(v)}', ha='center', va='center', color='white', fontweight='bold', fontsize=9)
                left += vals
            ax.set(yticks=range(len(conds)), yticklabels=[f'{c} (n={int(left[i])})' for i, c in enumerate(conds)],
                   xlabel='Number of donors', xlim=(0, max(left) + 2))
            ax.legend(frameon=False, fontsize=8.2, loc='lower right')
            ax.grid(axis='x', alpha=0.2)
        else:
            if sid == 'GSE221178':
                cov_col, cov_lbl = 'postmortem_interval_hours', 'Postmortem interval (hours)'
            elif sid == 'SPEAQEASY2021':
                cov_col, cov_lbl = 'AgeDeath', 'Age at death (years)'
            elif sid == 'GSE130036':
                cov_col, cov_lbl = 'age', 'Age (years); marker = sex'
            else:
                cov_col, cov_lbl = 'age', 'Age (years); marker = sex'
            c_cols = ['#4e79a7', '#d9822b']
            for ci, c_name in enumerate(conds):
                sub = [r for r in rows if r['condition'] == c_name]
                vals, sex_list = [], []
                for r in sub:
                    raw = r.get(cov_col) or r.get('clinical_workbook_age')
                    try:
                        vals.append(float(raw))
                        sex_list.append((r.get('sex') or r.get('Sex') or '').upper())
                    except (TypeError, ValueError):
                        pass
                vals = np.array(vals)
                yj = ci + rng.uniform(-0.18, 0.18, size=len(vals))
                for xv, yv, sx in zip(vals, yj, sex_list):
                    mk = '^' if sx.startswith('F') else 'o'
                    ax.scatter(xv, yv, s=36, color=c_cols[ci % 2], marker=mk, alpha=0.78, edgecolors='white', lw=0.4)
                stat = np.median(vals) if sid == 'GSE221178' else np.mean(vals)
                stat_name = 'med' if sid == 'GSE221178' else 'mean'
                ax.scatter([stat], [ci], s=95, color=INK, marker='|', lw=2.4, zorder=5)
                ax.text(stat, ci - 0.30, f'{stat_name} {stat:.1f}', ha='center', va='bottom', fontsize=8, fontweight='bold', color=INK)
            # Sex legend markers if sex column exists
            if sid in ('GSE159984_ROY2025', 'SRP456327', 'GSE130036', 'SPEAQEASY2021'):
                ax.scatter([], [], s=36, color=MUTED, marker='^', label='Female')
                ax.scatter([], [], s=36, color=MUTED, marker='o', label='Male')
                ax.legend(frameon=False, fontsize=7.8, loc='lower right')
            ax.set(yticks=range(len(conds)),
                   yticklabels=[f'{c}\n(n={sum(r["condition"]==c for r in rows)})' for c in conds],
                   ylim=(-0.55, len(conds) - 0.35), xlabel=cov_lbl)
            ax.grid(axis='x', alpha=0.2)

    orig_m = CASE_SHORT_ORIG[sid]
    agent_m = (record.get('inspection') or {}).get('primary_design', '')
    ctrl_m = CASE_SHORT_CTRL[sid]
    ax.set_title(
        f'A. Recorded sample structure ({len(rows)} samples)\n'
        f'Orig: {orig_m}  |  Ctrl: {ctrl_m}\n'
        f'Blind agent: DESeq2 {agent_m}',
        fontsize=8.2, fontweight='bold', loc='left', linespacing=1.22
    )


def fig_covariate_case(root, record, case, fig_num):
    """Consistent 5-panel figure (2 wide top + 3 square bottom) for one supported covariate case."""
    style()
    sid = case['study_id']
    fig = plt.figure(figsize=(15.8, 9.4), layout='constrained')
    gs_top = gridspec.GridSpec(2, 1, figure=fig, height_ratios=[1.05, 1.05], hspace=0.28)
    top_row = gs_top[0].subgridspec(1, 2, width_ratios=[1.12, 1.0], wspace=0.20)
    bot_row = gs_top[1].subgridspec(1, 3, wspace=0.22)

    # Panel A: Recorded sample structure & models
    ax_a = fig.add_subplot(top_row[0])
    _draw_sample_structure(ax_a, root, record, case)

    # Panel B: Controlled numerical shift & three-output DEG separation
    ax_b = fig.add_subplot(top_row[1])
    d = record['publication_comparison']['standard_rule']
    ctrl = case['control']
    bars = [
        ('Original published\n(common rule)', [(d['first_DEGs'], PUB_COLOR, 'Published')]),
        ('Controlled before\nadjustment', [(ctrl['shared'], '#64748b', 'Retained'), (ctrl['lost'], LOST_COLOR, 'Lost')]),
        ('Controlled after\nadjustment', [(ctrl['shared'], '#64748b', None), (ctrl['gained'], GAINED_COLOR, 'Gained')]),
        ('Blind-agent primary\n(common rule)', [(d['second_DEGs'], AGENT_COLOR, 'Blind agent')]),
    ]
    used_lbl = set()
    max_val = max(1, d['first_DEGs'], d['second_DEGs'], ctrl['before'], ctrl['after'])
    for i, (b_lbl, segs) in enumerate(bars):
        left = 0
        for val, col, slbl in segs:
            if val > 0:
                ax_b.barh(i, val, left=left, height=0.56, color=col, alpha=0.88,
                          label=slbl if (slbl and slbl not in used_lbl) else None)
                if slbl:
                    used_lbl.add(slbl)
            left += val
        extra = ''
        if i == 1:
            extra = f'  (-{ctrl["lost"]:,} lost)'
        elif i == 2:
            extra = f'  (+{ctrl["gained"]:,} gained)'
        elif i == 3 and d['first_positive_unassessed_in_second'] > 0:
            extra = f'  ({d["first_positive_unassessed_in_second"]:,} pub. unassessed)'
        ax_b.text(left + max_val * 0.02, i, f'{left:,}{extra}', va='center', fontsize=8.0, color=INK,
                  fontweight='bold' if i in (1, 2) else 'normal')
    ax_b.set(yticks=range(4), yticklabels=[b[0] for b in bars], xlim=(0, max_val * 1.56), ylim=(3.6, -1.05),
             xlabel=f'DEG count (control rule: {ctrl["rule"]})',
             title=f'B. Controlled impact ({ctrl["before"]:,} → {ctrl["after"]:,}) vs published & blind agent')
    ax_b.grid(axis='x', alpha=0.2)
    ax_b.legend(frameon=False, fontsize=7.6, loc='upper center', ncol=5, columnspacing=0.9, handletextpad=0.35)

    # Panels C, D, E: Published vs blind-agent scatter for Effect size, Raw p, Adjusted p
    paper = read_table(Path(root) / record['publication_path'])
    agent = read_table(Path(root) / record['table_path'])
    shared = sorted(paper.keys() & agent.keys())
    h_genes = CASE_HIGHLIGHT_GENES.get(sid, [])
    smap = _gene_symbol_map(root, record, h_genes)
    c_comp = record['publication_comparison']

    scatter_specs = [
        ('log2_fold_change', 'original', 'C. Effect size', r'Published $\log_2$ fold change', r'Blind-agent $\log_2$ fold change'),
        ('p_value', 'negative_log10', r'D. Raw $p$-value', r'Published $-\log_{10}$ raw $p$', r'Blind-agent $-\log_{10}$ raw $p$'),
        ('adjusted_p_value', 'negative_log10', r'E. Adjusted $p$-value', r'Published $-\log_{10}$ adjusted $p$', r'Blind-agent $-\log_{10}$ adjusted $p$'),
    ]
    for idx, (field, scale, p_lbl, xl, yl) in enumerate(scatter_specs):
        ax = fig.add_subplot(bot_row[idx])
        pairs = []
        for g in shared:
            pv, av = paper[g][field], agent[g][field]
            if pv is None or av is None:
                continue
            if field != 'log2_fold_change' and (pv <= 0 or av <= 0):
                continue
            pairs.append((pv, av))
        arr = np.array(pairs, dtype=float).reshape(-1, 2)
        if field != 'log2_fold_change' and len(arr):
            arr = -np.log10(arr)
        lim_lo, lim_hi = 0.0, 1.0
        if len(arr):
            ax.scatter(arr[:, 0], arr[:, 1], s=4, alpha=0.20, color='#2b6cb0', linewidths=0, rasterized=True)
            lo, hi = float(arr.min()), float(arr.max())
            pad = max((hi - lo) * 0.06, 0.12)
            lim_lo, lim_hi = lo - pad, hi + pad
            ax.plot([lim_lo, lim_hi], [lim_lo, lim_hi], color=INK, ls='--', lw=0.9)
            ax.set_xlim(lim_lo, lim_hi)
            ax.set_ylim(lim_lo, lim_hi)
        if field == 'adjusted_p_value':
            thr = -np.log10(0.20 if sid == 'SPEAQEASY2021' else 0.05)
            ax.axvline(thr, color=MUTED, ls=':', lw=0.8)
            ax.axhline(thr, color=MUTED, ls=':', lw=0.8)

        # Overlay named highlighted genes with greedy vertical de-overlap
        h_pts = []
        for gname in h_genes:
            fid = smap.get(gname)
            if not fid or fid not in paper or fid not in agent:
                continue
            pv, av = paper[fid][field], agent[fid][field]
            if pv is None or av is None:
                continue
            if field != 'log2_fold_change':
                if pv <= 0 or av <= 0:
                    continue
                pv, av = -np.log10(pv), -np.log10(av)
            h_pts.append((pv, av, gname))
        if h_pts:
            span = max(lim_hi - lim_lo, 1e-6)
            h_pts.sort(key=lambda t: t[1])
            placed_y = []
            for pv, av, gname in h_pts:
                ax.scatter([pv], [av], s=36, color=HIGHLIGHT_COLOR, edgecolors='white', lw=0.5, zorder=5)
                # Place label to right unless near right edge; shift clear of upper-left stat box
                near_right = pv > lim_hi - 0.24 * span
                in_stat_box = (pv < lim_lo + 0.40 * span) and (av > lim_hi - 0.30 * span)
                if in_stat_box:
                    tx = lim_lo + 0.44 * span
                    ty = min(av, lim_hi - 0.06 * span)
                    ha = 'left'
                elif near_right:
                    tx = pv - 0.06 * span
                    ty = av
                    ha = 'right'
                else:
                    tx = pv + 0.05 * span
                    ty = av
                    ha = 'left'
                # Greedy vertical spacing from previously placed labels with nearby x
                min_dy = 0.068 * span
                for px_old, py_old in placed_y:
                    if abs(tx - px_old) < 0.28 * span and abs(ty - py_old) < min_dy:
                        ty = py_old + min_dy
                ty = min(max(ty, lim_lo + 0.04 * span), lim_hi - 0.04 * span)
                placed_y.append((tx, ty))
                ax.annotate(
                    gname, xy=(pv, av), xytext=(tx, ty), textcoords='data',
                    ha=ha, va='center', fontsize=6.9, fontweight='bold', color=HIGHLIGHT_COLOR,
                    arrowprops=dict(arrowstyle='-', color=HIGHLIGHT_COLOR, lw=0.6, alpha=0.75),
                    bbox=dict(boxstyle='round,pad=0.08', fc='white', ec='none', alpha=0.82),
                    zorder=6
                )

        m = c_comp[field][scale]
        stat_str = f"n = {m['n']:,}\nMSE = {m['mse']:.3g}\n$r$ = {m['pearson_r']:.3f}, $\\rho$ = {m['spearman_rho']:.3f}" if m['pearson_r'] is not None else f"n = {m['n']:,}\nMSE = {m['mse']:.3g}"
        if field != 'log2_fold_change' and c_comp[field]['ratios']['median'] is not None:
            stat_str += f"\nmed ratio = {c_comp[field]['ratios']['median']:.2g}x"
        ax.text(0.03, 0.96, stat_str, transform=ax.transAxes, ha='left', va='top', fontsize=7.6,
                bbox=dict(boxstyle='round,pad=0.22', fc='white', ec=LIGHT_GRAY, alpha=0.9))
        ax.set(xlabel=xl, ylabel=yl, title=f'{p_lbl} (published vs blind agent)')
        ax.grid(alpha=0.18)

    status_tag = 'Blind agent included supported adjustment' if case['agent_adjusted_issue'] else 'LIMITATION: Blind agent omitted age from primary model'
    fig.suptitle(f"Figure {fig_num}. {sid}: {case['title']}  [{status_tag}]",
                 x=0.01, ha='left', fontsize=11.5, fontweight='bold')
    return fig


# ---------------------------------------------------------------------------
# Supporting table helpers (retained for expandable <details> blocks)
# ---------------------------------------------------------------------------

def instruction_rows(records):
    rows = []
    for arm, name in zip(ARMS, ARM_NAMES):
        group = [r for r in records if r['condition_id'] == arm]
        rows.append({
            'Instruction': name,
            'Analyses': len(group),
            'Reports without help': sum(r['strict_status'] == 'completed' for r in group),
            'Reports after format help': sum(r['format_rounds'] > 0 for r in group),
            'Executed tables': sum(r['checks']['executed_table'] for r in group),
            'Automatic target-table passes': sum(r['checks']['target_effect'] for r in group),
            'Recorded sample structure retained': sum(r['checks']['metadata_structure'] for r in group),
        })
    return rows


def numerical_rows(records):
    rows = []
    for r in records:
        c = r['publication_comparison']
        for field, name in zip(FIELDS, FIELD_NAMES):
            for scale in (['original'] if field == 'log2_fold_change' else ['original', 'negative_log10']):
                m = c[field][scale]
                rows.append({
                    'Study': r['study_id'], 'Episode': r['episode_id'], 'Quantity': name, 'Scale': scale,
                    'Compared genes': m['n'], 'MSE': m['mse'], 'Pearson r': m['pearson_r'],
                    'Spearman rho': m['spearman_rho'], 'Exactly equal entries': m['exact'],
                    'Published rows absent from agent': c['first_only_rows'],
                    'Agent rows absent from publication': c['second_only_rows'],
                })
    return rows


def study_rows(records):
    rows = []
    for r in sorted(records, key=lambda x: x['study_id']):
        c = r['publication_comparison']
        f = c['log2_fold_change']
        d = c['standard_rule']
        rows.append({
            'Study': r['study_id'], 'DOI': r['doi'],
            'Effect signs equal / compared': f"{f['same_direction']}/{f['original']['n']}",
            'Effect MSE': f['original']['mse'], 'Effect Pearson r': f['original']['pearson_r'],
            'Raw-p median ratio': c['p_value']['ratios']['median'],
            'Adjusted-p median ratio': c['adjusted_p_value']['ratios']['median'],
            'Published DEGs': d['first_DEGs'], 'Agent DEGs': d['second_DEGs'], 'Shared DEGs': d['overlap'],
            'Published DEGs unassessed by agent': d['first_positive_unassessed_in_second'],
            'Review finding': r['covariate_issue'].get('reader_label', ''),
        })
    return rows


def case_metrics(record):
    c = record['publication_comparison']
    rows = []
    for field, name in zip(FIELDS, FIELD_NAMES):
        scale = 'original' if field == 'log2_fold_change' else 'negative_log10'
        v = c[field][scale]
        rows.append({
            'Quantity': name,
            'Scale': 'log2 fold change' if field == 'log2_fold_change' else '-log10 probability',
            'Compared genes': v['n'], 'MSE': v['mse'], 'Pearson r': v['pearson_r'], 'Spearman rho': v['spearman_rho'],
            'Median ratio': 'Not applicable' if field == 'log2_fold_change' else c[field]['ratios']['median'],
        })
    return rows


def numerical_detail_rows(records):
    """Expose saved subsets, missing/zero counts and prespecified tolerances."""
    out = {'subset_metrics': [], 'coverage': [], 'tolerances': []}
    for record in records:
        scopes = [('All shared genes', record['publication_comparison'])]
        scopes += [('Publication DEG rule: ' + rule, comparison)
                   for rule, comparison in record.get('publication_DEG_subsets', {}).items()]
        for key, label in [('publication_standard_DEG_comparison', 'Publication DEGs under the common rule'),
                           ('publication_DEG_comparison', 'Publication DEGs under the original paper rule')]:
            if key in record:
                scopes.append((label, record[key]))
        for scope, comparison in scopes:
            for field, label in zip(FIELDS, FIELD_NAMES):
                values = comparison[field]
                identity = {'Study': record['study_id'], 'Episode': record['episode_id'],
                            'Compared genes': scope, 'Quantity': label}
                out['coverage'].append({
                    **identity,
                    'Shared rows in this subset': comparison['shared_rows'],
                    'Finite paired values': values['original']['n'],
                    'Shared rows lacking published value': values['missing_first'],
                    'Shared rows lacking agent value': values['missing_second'],
                    'Positive paired values': values.get('ratios', {}).get('n', 'Not applicable'),
                    'Zero in both tables': values.get('both_zero', 'Not applicable'),
                    'Zero in only one table': values.get('one_zero', 'Not applicable'),
                })
                for scale in (['original'] if field == 'log2_fold_change' else ['original', 'negative_log10']):
                    m = values[scale]
                    out['subset_metrics'].append({
                        **identity, 'Scale': scale, 'Eligible gene pairs': m['n'],
                        'MSE': m['mse'], 'Pearson r': m['pearson_r'], 'Spearman rho': m['spearman_rho'],
                        'Exactly equal entries': m['exact'],
                    })
                if field == 'log2_fold_change':
                    tolerances = values['within_absolute']
                    eligible = values['original']['n']
                else:
                    tolerances = values['ratios']['within_factor']
                    eligible = values['ratios']['n']
                for limit, count in tolerances.items():
                    rule = ('absolute log2 difference ≤ ' if field == 'log2_fold_change' else 'larger/smaller ≤ ') + limit
                    out['tolerances'].append({
                        **identity, 'Allowed difference': rule,
                        'Eligible gene pairs': eligible, 'Gene pairs within tolerance': count,
                    })
    return out
