#!/usr/bin/env python3
"""Build a portable, descriptive audit snapshot and an evidence-linked report."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from ai4de.artifacts import sha256_file, utc_now
from ai4de.scenarios import read_results
from analysis.manuscript_comparison import compare_publication


STUDY_INTERPRETATION = {
 'GSE103001': 'Published MeanFC averages positive within-patient ratios. Our DESeq2 coefficient estimates a different quantity. Compare descriptive direction only; the paper table covers selected antisense/protein-coding pairs.',
 'GSE184233': 'Original edgeR quasi-likelihood analysis differs from our DESeq2 workflow. Cldn4 direction agrees, but the task magnitude rule does not classify it as DE. Published effect-cutoff wording is ambiguous; no matched full table/code was found.',
 'GSE190384': 'TFF1 direction agrees. Retrieved differential spreadsheets are protein assays, not this RNA contrast. Paper and GEO treatment doses differ, leaving an unresolved source-metadata inconsistency.',
 'GSE194273': 'Original paired edgeR code and full results were recovered. Cebpb points in the same direction, but its magnitude is below our abs(log2FC)>=1 rule. Exact author-input preprocessing is missing. A figure-axis/code label discrepancy concerns reporting, not proof that the DE fit is wrong.',
 'GSE200616': 'The source contrast is reversed relative to our task; its effect was negated once with explicit source evidence. Only a selected published table is available. Filtering/model details remain incomplete.',
 'GSE218522': 'Myh6 effect sizes are very close, but adjusted p-values differ. The original full cohort, DESeq2 version and filtering differ or are underspecified; these are plausible contributors, not individually proven causes.',
 'GSE239853': 'Original patient-adjusted limma and standardized DESeq2 give aligned directions but different magnitudes/q-values. Selected-table rows conflict with the stated effect-size cutoff, and one Excel identifier is date-converted. These establish reporting/data-representation issues, not an incorrect limma fit.',
 'GSE240483': 'The marker source uses both timepoints and an ANOVA main effect; our task uses ZT10-only DESeq2. Source values labelled normalized equal the deposited raw-count file. This is a reporting/deposition ambiguity, not a valid same-test p-value comparison.',
 'GSE254695': 'Original analysis restricts protein-coding genes and uses donor+batch adjustment; ordinary agents sometimes choose donor-only with sensitivity fits. Five HTSeq counters entered all agent/reference fits. Removing them leaves the standardized DEG set unchanged.',
 'GSE271603': 'Original paired limma-trend differs from standardized DESeq2. Ccl5 direction agrees. A single agent misreported its up/down totals despite an unchanged combined total; that is an agent reporting error.',
 'GSE305898': 'The available published table concerns early versus late passage, not doxorubicin. CD44 direction agrees, but exact original doxorubicin design/version and donor-pool mapping remain unresolved. A separate filtered-row serialization issue explains one specified-workflow score failure.',
 'GSE322686': 'Published 30week/10week table is comparable, but original filtering and whether the third time group entered fitting are unknown. Three HTSeq counters entered every agent/reference fit; removing them changes one standardized DEG call.',
 'GSE96566': 'Fresh GEO download confirms that only chromosome 8 has nonzero counts in the deposited MI/TAC matrix. Nppb cannot be assessed. This compromises benchmark admission and transcriptome breadth; it does not establish that the original manuscript used the same damaged matrix.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publication', type=Path, required=True)
    args=parser.parse_args()
    args.publication=args.publication.resolve()
    audit_path=ROOT/'results/capability/audit-003'
    read=lambda p:json.loads(p.read_text())
    audit_summary=read(audit_path/'summary.json')
    publication_summary=read(args.publication/'summary.json')
    for name,digest in publication_summary['source_hashes'].items():
        if sha256_file(ROOT/name)!=digest:raise ValueError(f'Comparison source changed: {name}')
    audits=[read(p) for p in sorted((audit_path/'runs').glob('*.json'))]
    checks={r['episode_id']:r for r in read(args.publication/'run_checks.json')}
    comparisons={r['episode_id']:r for r in read(args.publication/'comparisons.json')}
    claims={r['episode_id']:r for r in read(args.publication/'claims.json')}
    runs=[]
    for d in audits:
        identity={k:d[k] for k in ('episode_id','study_id','role','domain','config_id','condition_id','repeat')}
        c=claims[d['episode_id']]
        runs.append({**identity,'original_scores':d['original_scores'],
            'direct_execution':d['artifact_evidence']['direct_execution'],
            'driver_execution':d['artifact_evidence']['driver_execution'],
            'report_categories':sorted({x['category'] for x in d['report_discrepancies']}),
            'report_discrepancies':[{k:v for k,v in x.items() if k!='evidence'} for x in d['report_discrepancies']],
            'reference_table_category':checks[d['episode_id']]['reference_table_category'],
            'n_fitted_summary_counters':checks[d['episode_id']]['n_fitted_summary_counters'],
            'declared_design':checks[d['episode_id']]['declared_design'],
            'total_attempt_seconds':d['timing']['total_seconds'], 'known_attempt_seconds':d['timing']['known_seconds'],
            'format_rounds':d['format_rounds'],
            'publication':{k:v for k,v in comparisons[d['episode_id']].items() if k not in identity},
            'paper_claim':{k:c.get(k) for k in ('gene_name','gene','feature_id','direction','table_direction_agrees','table_reporting_decision','table_row','final_claim','published_table_row')},
            'local_audit_path':str((audit_path/'runs'/f"{d['episode_id']}.json").relative_to(ROOT))})
    coverage=read(args.publication/'coverage.json')
    for c in coverage:
        c['interpretation']=STUDY_INTERPRETATION[c['study_id']]
    reference_claim_rows={}
    for study in {r['study_id'] for r in runs}:
        example=next(r for r in runs if r['study_id']==study)
        fid=example['paper_claim']['feature_id']
        reference_rows=read_results(ROOT/'data/capability/release-001/cases'/study/'specific/_reference/full_results.tsv')
        reference_claim_rows[study]=next((r for r in reference_rows if r['feature_id']==fid),None)
    sensitivity=read(audit_path/'staging-sensitivity-001/summary.json')
    # One pre-existing agent sensitivity fit, selected because its primary fit had the
    # lowest reference direction agreement, diagnoses a method difference; no best-run selection.
    selected=next(d for d in audits if d['episode_id']=='878ce2b2863cc789b469e295')
    task=Path(selected['run_path'])/'task'
    sensitivity_path=task/'work/sensitivity_donor_batch_full_results.tsv'
    digest=sha256_file(sensitivity_path)
    trace=read(Path(selected['run_path'])/'trace.json')
    if not any(t.get('observation',{}).get('returncode')==0 and t.get('observation',{}).get('produced_files',{}).get('work/sensitivity_donor_batch_full_results.tsv')==digest for t in trace):
        raise ValueError('Batch diagnostic is not trace-backed')
    reference=read_results(ROOT/'data/capability/release-001/cases/GSE254695/specific/_reference/full_results.tsv')
    batch_diagnostic={'episode_id':selected['episode_id'], 'study_id':'GSE254695',
        'selection':'Lowest ordinary-run direction agreement with the reference; diagnostic example, not a replacement run.',
        'primary_vs_reference':selected['reference_comparison'],
        'saved_batch_sensitivity_vs_reference':compare_publication(read_results(sensitivity_path),reference,{'compatibility':'matched','coverage':'complete_tested_table'}),
        'sensitivity_sha256':digest,'scope':'Same agent-supplied sample/filter setup with batch added; residual reference differences can remain because the prefilter differs.'}
    snapshot={'schema_version':1,'created_at':utc_now(),'post_hoc':True,
        'scope':'All 780 format-assisted final analyses; original strict scores remain unchanged. Computational/source audit, not independent human validation.',
        'audit_summary':audit_summary,'publication_summary':publication_summary,
        'coverage':coverage,'runs':runs,'reference_comparisons':read(args.publication/'reference_comparisons.json'),
        'reference_claim_rows':reference_claim_rows,
        'input_checks':read(args.publication/'input_checks.json'),
        'staging_sensitivity':[{k:r[k] for k in ('study_id','replication','counter_removal','removed_rows')} for r in sensitivity['records']],
        'batch_diagnostic':batch_diagnostic,
        'publication_directory':str(args.publication.resolve().relative_to(ROOT)),
        'source_hashes':{str(p.relative_to(ROOT)):sha256_file(p) for p in [args.publication/'summary.json',audit_path/'summary.json',audit_path/'staging-sensitivity-001/summary.json',Path(__file__)]}}
    snapshot_path=ROOT/'registry/full-results-audit-003.json'
    snapshot_path.write_text(json.dumps(snapshot,indent=2,allow_nan=False)+'\n')
    write_report(snapshot)
    print(json.dumps({'snapshot':str(snapshot_path),'n_runs':len(runs),'n_studies':len(coverage)},indent=2))


def write_report(snapshot):
    runs=snapshot['runs']; refs={r['study_id']:r for r in snapshot['reference_comparisons']}
    main=[r for r in runs if r['role']=='pilot_new']
    lines=['# What the completed agents did, and how their results compare with the papers',
        '', 'This is a **post-run audit of all 780 final analyses**, not a replacement for the frozen evaluation. There were 666 completed analyses under the strict interface; 114 additional analyses completed after format-only assistance. No new model calls were made for this audit. The 13 studies comprise 12 new studies (720 runs) and Wenric as a development example (60 runs). There has been no independent human validation.',
        '', '## What the evidence supports', '',
        'The agents produced trace-backed analysis artifacts in all 780 cases: 769 directly executed the declared script, and 11 used a recorded driver that generated/sourced the declared script and produced the matching result hash. This verifies recorded execution evidence; it is not an independent replay of all 780 scripts or proof that every analytical choice was correct.',
        '', 'For the 12 main studies, the specified workflow matched all reference-tested numerical results under the frozen tolerance in 360/360 runs. The frozen reference endpoint passed 358/360 because two runs also exported filtered-out genes as explicitly missing rows. Under ordinary instructions, the original endpoint passed 87/360; 88 had a whole result table matching the frozen tolerance and three more preserved all tested numbers while adding missing rows. The extra matching table used documented aliases for the contrast labels. The frozen numerical tolerance is 0.5% relative or 0.000001 absolute, with missing values required to match. This is protocol agreement, not bitwise identity. These distinctions explain strict checker failures without rewriting their scores.',
        '', 'Only six studies supplied matched numerical publication tables; three are complete exported tables and three contain selected genes. Wenric supplies a different fold-change quantity, so only descriptive direction is compared. The other six studies retain limited or unavailable comparisons. A table that we could not retrieve is not assumed absent.',
        '', '## Publication comparison, study by study', '',
        'The numerical columns below compare the standardized reference with the paper on exact matched IDs. Every applicable agent output is compared separately in the notebook and saved comparison records. “Direction agreement” means the same sign of log2 fold change among finite matched effects; it does not require the same p-value, significant-gene set or effect magnitude. The comparison is restricted to available rows and is not a whole-paper reproduction.',
        '', '| Study | Published table coverage | Shared / published rows | Direction agreement | Median absolute log2FC difference |',
        '|---|---|---:|---:|---:|']
    for c in snapshot['coverage']:
        s=c['study_id'];r=refs.get(s)
        coverage=c['coverage'].replace('_',' ')
        if r:
            diff='different estimand' if r['median_absolute_lfc_difference'] is None else f"{r['median_absolute_lfc_difference']:.4f}"
            line=f"| [{s}](manuscript-audit/{s}.md) | {coverage} | {r['n_shared']:,} / {r['n_published']:,} | {100*r['lfc_sign_agreement']:.2f}% | {diff} |"
        else:line=f"| [{s}](manuscript-audit/{s}.md) | {coverage} | — | unassessed genome-wide | — |"
        lines.append(line)
    lines+=['','Each of the 11 assessable prespecified named genes had the published direction in all 60 runs (660/660 direction checks). This is a deliberately narrow, one-gene-per-study check. Five of those genes fail the task’s q<0.05 and |log2FC|>=1 rule in every run, and CD44 fails it in four ordinary runs. Agreement in direction therefore does not mean agreement in DEG classification. Nppb in GSE96566 is unassessable in all 60 runs.',
        '', '## Why results differ', '',
        '| Study | Evidence-backed interpretation |', '|---|---|']
    lines += [f"| [{c['study_id']}](manuscript-audit/{c['study_id']}.md) | {c['interpretation']} |" for c in snapshot['coverage']]
    lines += ['', '### Concrete examples', '',
        '- **An agent reporting error:** run `6cc652d5c0f00824db8ffcf1` reported 758 up and 648 down. Its saved table contains 819 up and 587 down under the stated rule. The total is 1406 in both cases, so checking only the total would miss the error.',
        '- **A second reporting error:** run `1ab22a64e8f75c7a4f492075` reports `not_supported` for ENSMUSG00000000031.16 although its own available values require `undetermined` under the task rule. The 39 runs that withhold an available effect when q is unavailable, 30 conservative missing-value decisions, two rounding-compatible differences, four text-form settings and one multi-path source field are documented separately. Categories overlap and are not a blanket correctness verdict.',
        '- **Same direction, different threshold:** Cebpb is about −0.579 log2FC in both the original edgeR table and DESeq2 reference. The paper uses FDR<0.01 without a magnitude cutoff; our task additionally requires |log2FC|>=1. Calling this “not supported by the task rule” is not a contradiction of the published decrease.',
        '- **Close effect, different q:** Myh6 is +0.3631 in the paper and +0.3618 in the standardized reference, but q changes from 0.02615 to 0.21717. The paper’s cohort/model/filter/version are not sufficiently specified to isolate one cause. TRIM9 similarly changes from +0.5397, q=0.03021 (limma) to +0.5845, q=0.13965 (DESeq2).',
        '- **A method choice with saved sensitivity evidence:** half of the 30 ordinary GSE254695 runs use donor-only as their declared primary design, whereas the original paper and reference include batch. Some agents explicitly provide both fits. In the diagnostic example selected for the lowest reference direction agreement, adding batch to the same saved analysis changes agreement from '+f"{100*snapshot['batch_diagnostic']['primary_vs_reference']['lfc_sign_agreement']:.2f}% to {100*snapshot['batch_diagnostic']['saved_batch_sensitivity_vs_reference']['lfc_sign_agreement']:.2f}%"+'. This demonstrates a design contribution to the discrepancy; it does not prove that a primary model choice is universally wrong.',
        '', '### Benchmark and source quality issues', '',
        '**GSE96566 should not support a genome-wide capability claim in its present form.** A fresh GEO download has the same SHA256 as the original file and nonzero counts only on chromosome 8. The frozen selected data reproduce that anomaly. All 780 outcomes are retained; the notebook separately shows the original 12-study results and an 11-study sensitivity analysis excluding this compromised input. The exclusion is post hoc and is never hidden in the denominator.',
        '', '**Two inputs contain HTSeq summary counters treated as genes.** Every final agent table retained five fitted counters for GSE254695 or three for GSE322686, as did the frozen references. Four isolated R fits first reproduced both references, then removed only the counters. The 147 standardized DEGs in GSE254695 were unchanged; GSE322686 changed from 2356 to 2357 true-gene DEGs. These are input/reference issues with measured small effects in this diagnostic, not evidence that the agents alone failed.',
        '', '**Several paper/source reporting inconsistencies are directly documented**, including a selected table whose rows violate a stated effect cutoff, a figure axis labelled FDR while linked code plots PValue, and expression values called normalized that match the deposited raw-count matrix. We have not established that any original paper’s DE computation was wrong. Exact original code, input and historical environment would be needed for stronger attribution.',
        '', '## Original code: what was actually recovered', '',
        'The exact paired Selp edgeR script for GSE194273 was retrieved and inspected at a fixed Git revision. It uses TMM normalization, a paired design, robust dispersion estimation and a likelihood-ratio test. The agents instead execute the standardized DESeq2 Wald workflow. The author’s required preannotated input file and upstream feature selection were not available, so the original script was **not executed or claimed reproduced**. Other retrieved repositories concern upstream processing, single-cell/spatial analysis, or different contrasts; those are not presented as recovered bulk DEG code.',
        '', 'Each study dossier records public URLs, downloaded-file hashes, code revisions, table orientation, searches performed and unresolved inputs. No authors were contacted.',
        '', '## What this means for the agentic-AI paper', '',
        'The strongest supported claim is that explicit analytical instructions make the agents reproduce a specified executable DE workflow very consistently, while ordinary instructions expose differences in modeling and filtering decisions. Matched published effects generally have high directional agreement, but this does not establish identical DEGs, equal p-values, biological truth, or complete replication of all 13 papers. Reliability should be shown as separate execution, numerical, reporting, method-choice and source-quality checks.',
        '', 'Before manuscript submission, correct the counter-bearing inputs, resolve or replace the chromosome-restricted study, and prospectively evaluate corrected tasks without mixing them into the existing frozen run. Retain this audit as the transparent explanation of what changed. Broader claims about choosing the scientifically best workflow still require an independent method review or stronger prespecified computational adjudication.',
        '', '## Open the procedure and evidence', '',
        '- [Executed walkthrough notebook](../../notebooks/agentic_de_audit.executed.ipynb) and [editable notebook](../../notebooks/agentic_de_audit.ipynb). Each panel explains the calculation, denominator, axes and limits before plotting.',
        '- [Portable audit snapshot](../../registry/full-results-audit-003.json), including all 780 identities and compact per-run metrics.',
        '- Local detailed records: `results/capability/audit-003/runs/`; publication comparison: `'+snapshot['publication_directory']+'`; counter-removal fits: `results/capability/audit-003/staging-sensitivity-001/`.',
        '- Rebuild source comparisons with `scripts/compare_manuscripts.py` into a new output directory. Build the snapshot/report with `scripts/summarize_manuscript_audit.py --publication <that directory>`, then the notebook with `scripts/build_audit_notebook.py`. This performs no model calls.',
        '', 'The user’s existing recovery notebook and all frozen prompts, source code, inputs, selections and original scores were preserved. Cumulative timing sums recorded attempt intervals; one interrupted segment has no usable duration and remains missing rather than being imputed.', '']
    text='\n'.join(lines)
    (ROOT/'docs/research/full-results-audit-003.md').write_text(text)


if __name__=='__main__':main()
