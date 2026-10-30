"""Publish the completed Table S2 investigation as portable notebook evidence."""
from pathlib import Path
import hashlib
import json
import shutil

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'results/manuscript_reanalysis/GSE96566'
DATA = ROOT / 'data/manuscript_reanalysis/GSE96566'
REGISTRY = ROOT / 'registry/manuscript_reanalysis'
READ = lambda p: json.loads(Path(p).read_text())
SHA = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def main():
    prep = READ(BASE / 'table_s2_preparation.json')
    comparison = READ(BASE / 'table_s2/comparison_summary.json')
    execution = READ(BASE / 'execution_table_s2.json')
    assert execution['returncode'] == 0 and comparison['n_saved_agents'] == 60
    source_path = ROOT / 'registry/manuscript_audit/GSE96566.json'
    source = READ(source_path)
    original = ROOT / prep['workbook']['path']
    raw = pd.read_csv(ROOT/'data/raw/GSE96566/GSE96561_MI_TAC_raw_counts.txt.gz',sep='\t').set_index('gene_id')
    fitted = []
    for path in sorted((BASE/'table_s2').glob('DESeq*.tsv')):
        table = pd.read_csv(path,sep='\t')
        table.insert(0,'fit',path.stem)
        table.insert(2,'gene',table.feature_id.map(raw.gene))
        fitted.append(table)
    pd.concat(fitted,ignore_index=True).to_csv(BASE/'table_s2/diagnostic_gene_results.tsv',sep='\t',index=False)
    portable = []
    for src, name, role in [(original,'GSE96566-table-s2.xlsx','Byte-identical original user-supplied supplementary workbook'),
                             (DATA/'published_full.tsv','GSE96566-published-table.tsv','All published rows with checked canonical identifiers and explicit infinite effects'),
                             (DATA/'publication_feature_mapping.tsv','GSE96566-feature-mapping.tsv','Complete mapping including unresolved rows and Excel source row numbers'),
                             (BASE/'table_s2/gene_summary.tsv','GSE96566-agent-gene-summary.tsv','All 754 source chr8 rows summarized separately over 30 ordinary and 30 specified runs'),
                             (BASE/'table_s2/diagnostic_gene_results.tsv','GSE96566-diagnostic-gene-results.tsv','Complete gene-level results of the 12 investigator diagnostic fits')]:
        dest = REGISTRY / name
        if src.resolve() != dest.resolve():
            shutil.copyfile(src, dest)
        portable.append(dict(path=str(dest.relative_to(ROOT)),sha256=SHA(dest),role=role))
    source['result_tables'] = [dict(status='retrieved_user_supplied_and_compared',local_path=prep['workbook']['path'],
        portable_path=portable[0]['path'],source_url=prep['workbook']['source_url'],sha256=prep['workbook']['sha256'],
        format='xlsx',sheet=prep['workbook']['sheet'],header_row=4,id_column='gene_id (mapped by gene and locus, never XLOC alone)',
        effect_column='Log2FC(TACjq1 / TACveh)',p_column=None,q_column='TACveh vs TACjq1 Padj',
        direction='TAC-JQ1 / TAC-vehicle',comparison_compatibility='Matched contrast with chromosome-restricted deposited counts',
        mapping_notes='13,937/13,939 rows mapped by gene and locus, including 17 Excel date conversions. All 754 chr8 rows map. Two non-chr8 ambiguities stay explicit. Six =-Inf cells are read literally and checked against zero group means.',
        coverage='13,939 published rows, 754 on chromosome 8',analysis_ready_path='data/manuscript_reanalysis/GSE96566/published_full.tsv')]
    source['summary'] = ('Uploaded Table S2 resolves the original-result comparison. It reproduces the paper\'s 725 up/401 down stress counts after six =-Inf cells are interpreted. Under the shared JQ1/vehicle rule it contains 1,497 DEGs: 63 on chr8 and 1,434 outside. All 60 agents recover 62/63 assessable source DEGs; Adam32 is just below the twofold cutoff. The supplied count matrix cannot assess the other 1,434. Controlled DESeq1/DESeq2 fits explain additional uncertainty differences.')
    source['limitations'] = [
        'Table S2 contains group means, log2 fold changes and adjusted P, but no per-sample counts or raw P. Group means are not independent biological replicates.',
        'Deposited MI/TAC counts have no nonzero values outside chr8. Exact genome-wide fitting requires the original full counts or a same-animal raw-read recount; this does not block the completed saved-agent comparison.',
        'Original downstream study code was not found. Unmodified DESeq 1.25.0 package source was retrieved and executed in a separately recorded modern R environment.',
        'The conditional reconstruction uses inferred sample size factors and the published 754-gene chr8 family. It is post hoc investigator work and does not reproduce every published q value.']
    source['discrepancies'] = [x for x in source['discrepancies'] if x['category'] != 'original_analysis_error_not_established']
    source['discrepancies'] = [x for x in source['discrepancies'] if not x['category'].startswith('table_s2_')]
    source['discrepancies'] += [
        dict(category='table_s2_deposit_coverage',status='established',finding='The source table has positive expression outside chr8, including Nppb and Ctgf, while the deposited MI/TAC matrix has zeros there. Missing publication replication is attributable to source export/coverage and benchmark admission.',evidence='Uploaded workbook; checked gene/locus mapping; fresh deposited-count audit.'),
        dict(category='table_s2_identifier_and_excel_representation',status='established',finding='12,646 of 13,185 naive same-XLOC matches have the wrong locus. Exact gene/locus matching plus 17 date conversions maps 13,937 rows. Six negative infinities are stored as Excel formulas; reading them restores the reported 725/401 stress counts.',evidence='table_s2_preparation.json; complete feature-mapping TSV.'),
        dict(category='table_s2_effect_cutoff_and_engine',status='established',finding='All 60 agents recover 62/63 assessable source DEGs. Adam32 alone fails the effect cutoff. Fixed-input DESeq1 versus DESeq2 changes Star q from .11215 to .00005213; the source q is .19177.',evidence='All60 original tables; 12 isolated fit controls.')]
    source['sources'] = [s for s in source['sources'] if s.get('retrieval_mode') != 'user_supplied_original_table']
    source['sources'].append(dict(url=prep['workbook']['source_url'],local_path=prep['workbook']['path'],sha256=prep['workbook']['sha256'],
                                  access_date='2026-10-30',retrieval_mode='user_supplied_original_table',what_it_establishes='Original Table S2, all rows and exact spreadsheet representation'))
    source['reference_comparison_summary_path'] = 'results/manuscript_reanalysis/GSE96566/table_s2/comparison_summary.json'
    write(source_path, source)

    findings = [
        ('The uploaded table closes the source-result gap.',
         'Table S2 contains 13,939 rows. Exact gene/locus matching maps 13,937, including all 754 chr8 rows. Naive XLOC joins would mismatch the locus in 12,646 of 13,185 apparent matches. Seventeen gene names are Excel dates; six negative infinities are stored as =-Inf formulas.',
         'Map by biological identity, preserve unresolved rows, and inspect spreadsheet representations before computing agreement.'),
        ('The original stress-response gene counts are reproduced.',
         'Reading the six explicit negative-infinity cells, and verifying their zero/nonzero group means, gives 725 upregulated and 401 downregulated TAC/vehicle-versus-sham genes, exactly as the paper reports. A values-only Excel reader would lose two downregulated genes.',
         'This apparent paper/table discrepancy is an export representation issue, resolved without changing a statistical result.'),
        ('Source coverage explains the large genome-wide deficit.',
         'Applying q<.05 and |log2FC|>=1 to the JQ1/vehicle source contrast yields 1,497 DEGs: 63 on chr8 and 1,434 elsewhere. All non-chr8 deposited counts are zero. Nppb is -1.373827 with q=.000159539; Ctgf is -2.394800 with q=.00365662 in the source, but both are unassessed in every saved agent analysis.',
         'The deposit and benchmark admission prevent those genes from being analyzed. The original table demonstrably contains expression that the supplied count matrix does not.'),
        ('Every agent recovers 62 of the 63 assessable source DEGs.',
         'All 60 outputs recover the same 62 source positives. Adam32 is the only assessed source DEG missed: published log2FC 1.002439 versus 0.993779–0.996015 in agents, with significant q throughout. Shared finite-effect direction agreement is 97.88–98.14%, effect-rank correlation is 0.999927–0.999932, and specific-run sign differences concern source |log2FC|<=.016405.',
         'A hard twofold threshold converts a tiny numerical change into a label disagreement. The 1,434 unassessed source positives are reported separately.'),
        ('Published chr8 group means and effects are reconstructed from deposited counts.',
         'Three positive sample weights per group fitted on 377 chr8 genes predict the other 377; all 2,262 group means have relative residual <1e-12. The same inferred sample factors in DESeq 1.25.0 recover all 754 source log2 effects with maximum absolute residual <2.1e-14.',
         'The chr8 counts belong to the published analysis. Despite FPKM headers, these chr8 means numerically equal DESeq normalized-count means, with no gene-length term.'),
        ('Additional agent discoveries reflect identifiable statistical choices.',
         'For Star, holding six samples and 789 genes fixed gives DESeq1 q=.112149 and DESeq2 q=.000052134; dispersions are 1.743918 and .474460. A nine-sample, published-family DESeq1 reconstruction gives q=.191726 versus source .191771. Agent additional calls also include genes absent from the source table and threshold-boundary Tox3.',
         'Separate dispersion/test changes, reporting-family differences and effect cutoffs. A source-table omission is not a published negative result.'),
        ('Conditional set recovery is complete, but adjusted values are not identical.',
         'The nine-sample DESeq1 fit with inferred source factors and the published 754-gene family recovers exactly the 63 combined-rule source DEGs with no extras. It yields 311 q<.05 genes versus 296 in the source; median absolute log10(q) difference is .07486 and maximum absolute q difference is .05816.',
         'This diagnoses the role of method and family. It is conditional post hoc reconstruction, not independent genome-wide replication or a new achievement of the evaluated agents.')]
    conclusions = [dict(finding=a,evidence=b,implication=c) for a,b,c in findings]
    guides = [
        'Panel A: We apply the same q<0.05 and |log2FC|>=1 rule to Table S2. The x-axis counts source DEGs and the rows separate genes with chr8 counts from genes outside chr8. Of 1,497 source DEGs, 1,434 cannot be assessed from the supplied matrix. This is an input-coverage measurement.',
        'Panel B: Each dot is one of 753 shared finite gene effects. The x-axis is the original published log2 fold change and the y-axis is the specified-workflow agent estimate. All 30 specified runs agree with this checked reference within the frozen tolerance. Points near the diagonal show close quantitative agreement; one additional source chr8 row is filtered out but is not a source DEG.',
        'Panel C: We zoom in on Adam32, the sole assessable source DEG missed by every agent. The x-axis is log2 fold change; the dashed line is the twofold cutoff at 1. The original estimate lies just above it and all agents just below it. Bars show the range over 30 runs, not confidence intervals.',
        'Panel D: We hold the six mice and 789 genes fixed and change DESeq1 to DESeq2. Star moves from q=.112 to q=.000052. Its fold-change direction remains the same. The extra nine-sample point also changes family and uses source-inferred size factors; it is labeled conditional and is not an engine-only control.',
        'Panel E: We estimate one sample-scaling weight per sample using half the chr8 genes and predict the held-out half. The x-axis contains published means and the y-axis contains means reconstructed from deposited counts. Exact alignment shows these columns behave as normalized count means despite their FPKM labels.',
        'Panel F: Using the reconstructed sample factors and the historical DESeq1 effect definition recovers all 754 source effects. Panel G compares adjusted values from the same conditional fit. The combined-rule DEG set is exactly recovered, while the q values retain measurable differences; both facts are reported.']
    genes = json.loads(pd.read_csv(BASE / 'table_s2/gene_summary.tsv',sep='\t').to_json(orient='records'))
    fit_rows = []
    for name, values in comparison['fit_comparisons'].items():
        x = values['vs_published_chr8']
        fit_rows.append(dict(Fit=name, Genes=x['n_output_a'], Shared=x['n_shared'],
                             Median_absolute_effect_difference=x['median_absolute_lfc_difference'],
                             Median_absolute_log10_q_difference=x['adjusted_p_value']['median_absolute_log10_difference'],
                             Maximum_absolute_q_difference=x['adjusted_p_value']['max_absolute_difference'],
                             Source_DEGs_recovered=x['q005_abs_lfc1']['n_intersection'],
                             Total_fit_DEGs=x['q005_abs_lfc1']['n_a'],
                             Union_DEG_overlap=x['q005_abs_lfc1']['jaccard_union']))
    artifacts = [p for p in (ROOT/'analysis/reanalysis/GSE96566').glob('*') if p.is_file()]
    artifacts += [BASE/'table_s2_preparation.json',BASE/'table_s2/comparison_summary.json',BASE/'execution_table_s2.json',
                  BASE/'diagnostic_summary.png',BASE/'table_s2_reconstruction.png']
    commands = [
        'analysis/reanalysis/GSE194273/.venv/bin/python analysis/reanalysis/GSE96566/prepare_table_s2.py',
        '.venv/bin/python scripts/prepare_deseq1_runtime.py  # only when the recorded diagnostic image is absent',
        f'.venv/bin/python analysis/reanalysis/GSE218522/execute.py GSE96566 --image {execution["image"]} --script fit_table_s2.R --label table_s2',
        'analysis/reanalysis/GSE194273/.venv/bin/python analysis/reanalysis/GSE96566/compare_table_s2.py',
        'analysis/reanalysis/GSE194273/.venv/bin/python analysis/reanalysis/GSE96566/plot_table_s2.py',
        'analysis/reanalysis/GSE194273/.venv/bin/python analysis/reanalysis/GSE96566/package_table_s2.py',
        'analysis/reanalysis/GSE194273/.venv/bin/python analysis/reanalysis/GSE96566/validate_table_s2.py',
        '.venv/bin/python scripts/build_published_reanalysis_notebook.py --execute']
    question = 'Can the agents recover the published TAC-JQ1 versus TAC-vehicle effects, and which differences are caused by missing source counts, identifiers, cutoffs or statistical method?'
    status = 'Original Table S2 compared with all 60 saved analyses; 62/63 assessable source DEGs recovered in every run, 1,434 source DEGs unassessed because deposited counts outside chr8 are zero.'
    scope = ('All 60 saved outcomes remain unchanged. The 1,497 source positives are calculated from the full JQ1/vehicle table using the common twofold/FDR rule; this is broader than Figure 3C\'s stress-induced subset. Effect correlations exclude unavailable/infinite pairs; DEG membership retains explicit infinite effects when q is available. Full-union and assessed-only quantities are separate. Source raw P is absent and is not scored as a disagreement.')
    dossier = dict(schema_version=2,study_id='GSE96566',source_dossier='registry/manuscript_audit/GSE96566.json',paper=source['paper'],
        data_checks=dict(original_coverage=READ(BASE/'coverage_summary.json'),table_s2=prep),
        code_inspection=dict(source['code'],historical_statistical_package='Unmodified DESeq 1.25.0 from Bioconductor commit 73d04942a1b96c95313e188ffa9692830afdfacb',
                             originating_DEG_script_executed=False,statistical_package_executed=True,
                             environment='registry/reanalysis-environments/reanalysis-deseq1-001.json'),
        experiments=[
            dict(id='table_identity_and_representation',hypothesis='Correct identifiers and explicit infinities reconcile the table and paper.',fixed_factors=['original workbook bytes','original deposited counts'],changed_factors=['XLOC-only versus gene/locus identity','cached Excel values versus explicit =-Inf cells'],script='analysis/reanalysis/GSE96566/prepare_table_s2.py',inputs=[prep['workbook']['path']],outputs=['results/manuscript_reanalysis/GSE96566/table_s2_preparation.json'],numerical_metrics=prep),
            dict(id='historical_engine_and_fit_controls',hypothesis='Sample normalization, dispersion/test method, fitting cohort and gene family explain the assessable differences.',fixed_factors=['deposited integer counts','JQ1/vehicle orientation','explicitly named control pairs'],changed_factors=['DESeq1 versus DESeq2','6 versus 9 samples','789 benchmark / 1179 nonzero / 754 published genes','estimated versus source-inferred size factors','pooled versus per-condition dispersion; maximum versus fit-only sharing'],script='analysis/reanalysis/GSE96566/fit_table_s2.R',inputs=['data/manuscript_reanalysis/GSE96566/counts_nine.tsv','data/manuscript_reanalysis/GSE96566/inferred_publication_size_factors.tsv'],outputs=['results/manuscript_reanalysis/GSE96566/table_s2/fit_records.json'],environment=execution,numerical_metrics=comparison['fit_comparisons']),
            dict(id='all60_original_agent_comparison',hypothesis='Coverage failures and assessed numerical differences must be measured separately.',fixed_factors=['all60 saved outputs','checked publication identity mapping','q<.05 and |log2FC|>=1'],changed_factors=['full source family versus chr8 coverage','ordinary versus specified requests'],script='analysis/reanalysis/GSE96566/compare_table_s2.py',inputs=['data/manuscript_reanalysis/GSE96566/published_full.tsv','results/capability/audit-003/runs'],outputs=['results/manuscript_reanalysis/GSE96566/table_s2/comparison_summary.json'],numerical_metrics=comparison['by_request'])],
        agent_comparison=dict(n_saved_agents=60,n_ordinary=30,n_specific=30,scope=scope,by_request=comparison['by_request'],
                              all60=comparison['all60'],gene_summary=genes,table_path='results/manuscript_reanalysis/GSE96566/table_s2/agent_comparisons.json'),
        conclusions=conclusions,
        remaining_inputs=[dict(input='Original full sample-level counts and downstream analysis script, or same-animal raw-read recount.',
                               required_for_completed_comparison=False,
                               purpose='An independent full-genome refit and exact historical q reconstruction would require these. The source-table comparison and chr8 investigation are complete.',
                               status='No additional user input requested for the delivered comparison.')],
        provenance=dict(analysis_date='2026-10-30',all_model_calls=0,frozen_outputs_changed=False,
                         sha256={str(p.relative_to(ROOT)):SHA(p) for p in artifacts},
                         executions={'table_s2':execution},portable_tables=portable,
                         source_urls=[source['paper']['url'],prep['workbook']['source_url']],
                         validation='results/manuscript_reanalysis/GSE96566/table_s2/validation.json'),
        notebook_summary=dict(title=source['paper']['title'],source_question=question,comparison_status=status,
                              key_numbers=dict(published_rows=13939,mapped_rows=13937,matched_chr8_rows=754,
                                               source_DEGs_under_shared_rule=1497,source_DEGs_outside_chr8=1434,
                                               source_chr8_DEGs=63,recovered_in_each_of60_agents=62,
                                               original_stress_up=725,original_stress_down=401,controlled_fits=12),
                              figure='results/manuscript_reanalysis/GSE96566/diagnostic_summary.png',
                              additional_figure='results/manuscript_reanalysis/GSE96566/table_s2_reconstruction.png',
                              author_facing_takeaway='This setting demonstrates high agreement on assessable gene effects and a clear limit of input validation: all 60 agents recover 62/63 source positives they can assess, yet 1,434 source positives are unavailable because the staged deposit has no signal outside chr8. The one missed assessable positive is an effect-cutoff boundary; additional calls are explained by executed method/family controls. Preserve the frozen scores and describe this as a chromosome-restricted demonstration.',
                              reproduction_commands=commands,reproduction_scope='Existing raw input caches and the separate pinned diagnostic image; opening the notebook replays portable evidence only.',
                              plot_reading_guide=guides,fit_comparison_table=fit_rows))
    write(REGISTRY/'GSE96566.json',dossier)
    lines = ['# GSE96566: original Table S2 and all 60 agent analyses','',question,'',status,'',
             f"Original paper: [{source['paper']['title']}]({source['paper']['url']}). The uploaded workbook is preserved byte-for-byte in `registry/manuscript_reanalysis/GSE96566-table-s2.xlsx`.",'',
             '## What was compared','',scope,'',
             'We compare the same six TAC animals with the published JQ1/vehicle contrast. The workbook also reports three sham means, permitting checks of the original stress-response counts. It contains group means, not sample-level observations. We never use those means as biological replicates.','',
             '## Results and attribution','']
    for c in conclusions:
        lines += [f"**{c['finding']}** {c['evidence']} {c['implication']}",'']
    lines += ['## Named source genes','', '| Gene | Published log2FC, JQ1/vehicle | Published adjusted P | Saved agent result |','|---|---:|---:|---|']
    for r in prep['named_genes']:
        answer = 'Unassessed in all60; supplied counts are zero' if r['gene'] in ['Nppb','Ctgf'] else 'Downregulated in all60'
        lines.append(f"| {r['gene']} | {r['log2_fold_change']:.6f} | {r['adjusted_p_value']:.6g} | {answer} |")
    lines += ['', '## How to inspect every disagreement','',
              'The notebook includes an editable gene inspector and all60 case records. `GSE96566-agent-gene-summary.tsv` covers each of the 754 published chr8 rows under both requests. Each case lists additional DEGs and the one missed assessable source DEG, retaining effect/q values and identifying source-table omissions separately. Complete local per-run/per-gene results are in `results/manuscript_reanalysis/GSE96566/table_s2/all_agent_chr8_gene_comparisons.tsv`.','',
              '## Reconstruction scope','',
              'Twelve fits were executed using unmodified DESeq1.25.0 source and DESeq2 in a separate pinned image. Source-derived factors and the source gene family are explicitly conditional. All754 effects and the63-gene combined-rule set can be reconstructed; q values are not identical. Original raw P and the full sample-level counts outside chr8 are absent from the workbook. Exact whole-genome refitting is a different, stronger task. No remaining file is needed for the comparisons reported here.','',
              '## Reproduction','', 'Use the exact commands and recorded image in the machine-readable dossier. The Python analysis environment is described in `analysis/reanalysis/requirements-aging.txt`; the notebook itself uses the main `.venv` and bundled evidence.','']
    note = '\n'.join(lines)
    (ROOT/'docs/research/manuscript-reanalysis/GSE96566.md').write_text(note)
    (ROOT/'docs/research/manuscript-audit/GSE96566.md').write_text(note+'\nThe source registry retains the historical retrieval attempts and frozen claim selection.\n')
    print('Packaged original Table S2, all60 comparisons, controlled fits and manuscript conclusions.')


if __name__ == '__main__':
    main()
