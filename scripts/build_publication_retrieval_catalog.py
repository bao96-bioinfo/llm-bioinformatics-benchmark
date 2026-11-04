#!/usr/bin/env python3
"""Collect the 13 original-publication investigations and publish their evidence index."""
import hashlib
import datetime
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
READ = lambda p: json.loads(p.read_text())
SHA = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

NOTES = {
    'GSE103001': 'The workbook reports average patient ratios and DEG labels. Its p-values test correlations, not differential expression. The full PDF supplement and author repositories did not supply fitted gene effects or DE p-values.',
    'GSE190384': 'All four supplements were retrieved. The numerical workbooks report proteins and RIME measurements, not RNA differential expression. No matched RNA effect/p/q table was found.',
    'GSE184233': 'Both original supplements were retrieved. Their adjusted p-values concern metabolite rhythmicity or pathway enrichment. GEO supplies raw counts. No original gene-level edgeR result table was found.',
    'GSE271603': 'All four identified supplementary PDFs were retrieved and inspected; they contain figures rather than a numerical DEG table. GEO supplies counts. The complete ScienceDirect attachment inventory remains inaccessible (HTTP 403).',
    'GSE305898': 'All 18 workbooks (76 sheets) were checked. A 10,629-gene table has effects and p-values for early versus late passage, which is a different comparison from the agents’ doxorubicin task. No matched doxorubicin DEG table was found.',
    'GSE240483': 'All three data workbooks (34 sheets) were checked. Figure 2H supplies Nppa/Nppb expression and ANOVA p-values across two collection times. The authors explicitly confirm using both times in their peer-review response. No gene-level NR/MQ result table for the agents’ single time point was found.',
    'GSE200616': 'Original effects, raw p-values and adjusted p-values are available for 1,317 of 1,320 selected rows. The list combines genes selected across three comparisons. We negate the source effect once to match the task group order and preserve the printed value separately.',
    'GSE239853': 'All three statistics are available for 467 selected rows. One gene identifier was damaged by Excel; its literal serial is retained as unmatched. The list is not the full tested gene family.',
    'GSE322686': 'The complete exported table has 17,342 genes; raw and adjusted p-values are available for 17,340. The target contrast matches, while the original fit used nine mice and the agents received six.',
    'GSE218522': 'The complete exported table has 19,864 genes, 19,855 raw p-values and 16,393 adjusted p-values. Missing adjusted values stay missing. The target contrast matches, while the original fit used 24 mice and agents received 12.',
    'GSE254695': 'All 1,170 selected EPA-response genes were extracted from the original PDF. Gene identities and statistics occupy different page blocks and are joined by the authors’ explicit row number. The printed precision is retained.',
    'GSE96566': 'Original Table S2 has 13,939 rows, with 13,937 effects and adjusted p-values. It does not report raw p-values. Gene-and-locus mapping preserves 13,937 matched identifiers and two unresolved rows. Most original genes lack usable counts in the input supplied to agents.',
    'GSE194273': 'The complete 22,286-gene table reports effects, raw p-values and adjusted p-values. Versionless original identifiers are mapped uniquely to the versioned agent identifiers, with both retained. A second source sheet duplicates this table and is not counted twice.',
}


def build():
    bundle = READ(ROOT/'registry/published-reanalysis-notebook-001.json')
    direct = READ(ROOT/'registry/paper-agent-comparison-001.json')
    verified = READ(ROOT/'registry/publication-source-verification-001.json')
    destination = ROOT/'registry/publication_results'
    destination.mkdir(exist_ok=True)
    output = dict(schema_version=1, compiled_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  numerical_source_values_checked_at=verified['checked_at'],
                  scope='Original-author source retrieval and comparison of unchanged saved agent outputs. No new model calls or fits.',
                  studies={}, user_access_checks=[])
    for paper in bundle['studies']:
        sid = paper['study_id'];folder = ROOT/'data/publication_results'/sid
        receipt = folder/'retrieval.json'
        retrieval=READ(receipt)  # fail if any study has no completed research record
        portable = destination/f'{sid}-retrieval.json'
        shutil.copyfile(receipt, portable)
        if (folder/'findings.md').exists():
            findings=(folder/'findings.md').read_text().replace('](retrieval.json)', f']({sid}-retrieval.json)')
            findings+=f'\nOriginal downloads and detailed local inspection files are under `data/publication_results/{sid}/`.\n'
            (destination/f'{sid}-findings.md').write_text(findings)
        (folder/'incoming').mkdir(exist_ok=True)
        original = verified['studies'].get(sid)
        state = ('effect_raw_p_adjusted_p' if original and original['available']['p_value'] else
                 'effect_adjusted_p_only' if original else 'ratios_and_labels_only' if sid == 'GSE103001'
                 else 'matched_gene_statistics_not_found')
        note=NOTES[sid]
        if sid=='GSE271603' and retrieval.get('publisher_inventory_resolved'):
            note='The user downloaded the complete publisher attachment list: four PDFs and one MP4. The PDFs match the four already inspected figure supplements; the video shows microscopy rather than a gene-result table. The inventory check is resolved. No matched numerical DEG table was found in those five attachments or the deposited GEO count files.'
        record = dict(study_id=sid, paper=paper['source']['paper'], comparison=paper['source']['comparison'],
                      status=state, summary=note, publisher_inventory_resolved=retrieval.get('publisher_inventory_resolved', False),
                      receipt_path=str(portable.relative_to(ROOT)), receipt_sha256=SHA(portable),
                      incoming_directory=str((folder/'incoming').relative_to(ROOT)),
                      incoming_directory_absolute=str(folder/'incoming'),
                      comparison_export=direct['exports'].get(sid), source_value_verification=original,
                      source_tables=paper['source'].get('result_tables', []))
        if (destination/f'{sid}-findings.md').exists():
            record['findings_path'] = f'registry/publication_results/{sid}-findings.md'
        output['studies'][sid] = record
    output['user_access_checks'] = [dict(study_id='GSE271603',
        url='https://www.sciencedirect.com/science/article/pii/S0896841124001264',
        status='Attachment inventory returned HTTP 403. No additional numerical file is yet verified.',
        instruction='Open Appendix A / Supplementary data. If there is an additional Excel/CSV/ZIP gene-result file, retain its original filename and exact download URL. The four known PDF supplements are already retrieved and inspected.',
        directory=output['studies']['GSE271603']['incoming_directory_absolute'])]
    if output['studies']['GSE271603']['publisher_inventory_resolved']:
        output['user_access_checks']=[]
    output['counts'] = dict(studies=13, matched_numerical_tables=7, matched_tables_with_raw_p=6,
                           matched_original_rows=sum(x['rows'] for x in verified['studies'].values()),
                           saved_agent_analyses=780, source_value_mismatches=0,
                           verified_additional_DEG_files_awaiting_download=0, pending_user_access_checks=len(output['user_access_checks']))
    (ROOT/'registry/publication-retrieval-001.json').write_text(json.dumps(output, indent=2)+'\n')
    write_report(output)
    print(json.dumps(output['counts'], indent=2))


def write_report(catalog):
    lines = ['# Original publication results', '',
        'Checked all 13 studies individually. Seven provide numerical gene-result tables for the requested comparison; six of those include raw p-values. Every extracted statistic in those seven tables was checked against the original workbook or PDF: **76,388 rows, zero discrepancies**.', '',
        'The updated [published-study notebook](../../notebooks/02_published_studies.ipynb) compares the original effects, raw p-values and adjusted p-values with the saved agents. Blank source fields remain blank. Investigator refits, protein statistics, correlation tests and results for a different group comparison do not fill missing publication values.', '',
        '| Study | Available original gene-level results | Gene-by-gene comparison |',
        '| --- | --- | --- |']
    for sid, record in catalog['studies'].items():
        check = record['source_value_verification'];exp = record['comparison_export']
        if check:
            a=check['available'];desc=f"{check['rows']:,} rows; effects {a['log2_fold_change']:,}, raw p {a['p_value']:,}, adjusted p {a['adjusted_p_value']:,}"
        else:
            desc='Average patient ratios and DEG labels; no fitted effect or DE p-values' if sid=='GSE103001' else 'No matched numerical DEG table located'
        link=f"[Download TSV](../../{exp['path']})" if exp else 'Named findings only; see notebook'
        lines.append(f"| [{sid}]({record['paper']['url']}) | {desc} | {link} |")
    if catalog['user_access_checks']:
        lines += ['', '## One useful manual access check', '',
        'The B-cell paper’s full attachment inventory is blocked here. This is **not confirmation that another DEG file exists**. The four known PDFs have already been downloaded and contain figures only.', '',
        '1. Open the [ScienceDirect article](https://www.sciencedirect.com/science/article/pii/S0896841124001264) and inspect **Appendix A / Supplementary data**.',
        '2. If an additional numerical gene-result workbook, CSV or archive is listed, download it without renaming and retain its exact download URL.',
        '3. Save it in this existing directory:', '', '```text', catalog['user_access_checks'][0]['directory'], '```', '',
        'If the page lists only the four PDFs, no further download is needed. Other inaccessible search leads and their relevance are documented in the individual records; none currently identifies a missing matched DEG file.', '']
    else:
        lines += ['', '## Publisher attachment check completed', '',
            'The user supplied all five [ScienceDirect attachments](https://www.sciencedirect.com/science/article/pii/S0896841124001264) for GSE271603: four PDFs and one MP4. The PDFs match those already inspected. The video shows microscopy; no attachment contains a numerical DEG table. The prior HTTP 403 and the successful user-assisted check are both retained in the source record.', '',
            '**No further user download is currently needed.** No identified matched DEG file is awaiting retrieval. The remaining gaps require original-author gene-result exports that were not located in the inspected public material. Their filenames and direct download links are unknown; expression matrices and investigator refits do not replace them.', '']
    lines += [
        '## What the comparison tables contain', '',
        '- One row per original reported gene, including source genes that agents could not assess.',
        '- Original identifier and printed effect, plus the effect oriented to the agent task. For Wenric, the printed quantity is an average patient ratio; its log2 is a descriptive ratio, not a fitted coefficient.',
        '- Original raw p-value and adjusted p-value in separate columns. Missing quantities are not inferred.',
        '- Median effect, raw p-value and adjusted p-value across 30 general-request runs and 30 detailed-instruction runs, with the number of available values for each median.',
        '- Counts of actual runs with the published direction or satisfying the task DEG rule. The medians are descriptive summaries, not a new fitted analysis or a combined significance test.', '',
        '## Findings for each publication', '']
    for sid, r in catalog['studies'].items():
        lines += [f'### {sid}', '', f"[Original paper]({r['paper']['url']}). {r['summary']}", '',
                  f"[Complete source-search and file-inspection record](../../{r['receipt_path']}).", '']
        if r.get('findings_path'):
            lines += [f"[Detailed findings](../../{r['findings_path']}).", '']
        lines += [f"Original downloads and any newly obtained author output belong in `{r['incoming_directory']}/`.", '']
    lines += ['## Reproduce the numerical checks', '',
        'From the repository root, with `openpyxl` and `pypdf` available:', '',
        '```sh', 'python scripts/verify_published_numerical_sources.py',
        '.venv/bin/python scripts/build_paper_agent_comparison.py',
        '.venv/bin/python scripts/build_publication_retrieval_catalog.py',
        '.venv/bin/python scripts/build_readable_notebooks.py --only papers', '```', '',
        'These commands read original source files and the saved agent tables. They make no model calls and perform no statistical refits. Source files and full agent outputs are local; the notebook can also replay from the portable registry evidence alone.', '']
    (ROOT/'docs/research/original-publication-results.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    build()
