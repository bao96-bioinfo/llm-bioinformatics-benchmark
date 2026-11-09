"""Freeze the source-first hypotheses once; never overwrite the initial record."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path("results/instruction-study/independent-review-001")
SOURCES = {
    "GSE194273": [
        ("data/manuscript_audit/GSE194273/existing_paper_text.txt", "paper text", "https://www.nature.com/articles/s43587-025-00880-8"),
        ("data/manuscript_audit/GSE194273/paper_publisher.html", "publisher paper", "https://www.nature.com/articles/s43587-025-00880-8"),
        ("data/manuscript_audit/GSE194273/code/DEG_volcano_Selplo_Selphi_paired.R", "author DE code", "https://github.com/daozheng367/Selp_Nature_aging/blob/d6769787ad257f6dbeab15bb1302d142c41f3d01/DEG_volcano_Selplo_Selphi_paired.R"),
        ("data/manuscript_audit/GSE194273/43587_2025_880_MOESM3_ESM.xlsx", "original supplementary full table", "https://static-content.springer-cdn.com/esm/art%3A10.1038%2Fs43587-025-00880-8/MediaObjects/43587_2025_880_MOESM3_ESM.xlsx"),
        ("data/manuscript_audit/GSE194273/43587_2025_880_MOESM9_ESM.xlsx", "original figure source data", "https://static-content.springer-cdn.com/esm/art%3A10.1038%2Fs43587-025-00880-8/MediaObjects/43587_2025_880_MOESM9_ESM.xlsx"),
        ("data/manuscript_audit/GSE194273/published_selp_high_vs_low.tsv", "canonical extraction directly checked against original workbook", None),
        ("data/raw/GSE194273/GSE194273_family.soft.txt", "deposited sample records", "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE194273"),
    ],
    "GSE322686": [
        ("data/manuscript_audit/GSE322686/paper_paragraphs.json", "paper text", "https://pmc.ncbi.nlm.nih.gov/articles/PMC13338671/"),
        ("data/raw/GSE322686/PMC13338671_report.html", "paper html", "https://doi.org/10.1093/jimmun/vkag100"),
        ("data/raw/GSE322686/GSE322686_DeSeq2_metadata.xlsx", "original deposited full results workbook", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE322nnn/GSE322686/suppl/GSE322686_DeSeq2_metadata.xlsx"),
        ("data/manuscript_audit/GSE322686/published_comparison.tsv", "canonical extraction directly checked against original workbook", None),
        ("data/raw/GSE322686/GSE322686_family.soft.txt", "deposited sample records", "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE322686"),
        ("data/raw/GSE322686/GSE322686_BulkRNA_rawcounts.txt.gz", "deposited raw counts", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE322nnn/GSE322686/suppl/GSE322686_BulkRNA_rawcounts.txt.gz"),
    ],
    "GSE218522": [
        ("data/manuscript_audit/GSE218522/paper_paragraphs.json", "paper text", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/"),
        ("data/raw/GSE218522/PMC11056135.xml", "paper xml", "https://doi.org/10.1161/JAHA.123.033553"),
        ("data/manuscript_audit/GSE218522/JAH3-13-e033553-s001.txt", "supplementary methods text", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/"),
        ("data/raw/GSE218522/JAH3-13-e033553-s001.pdf", "supplementary methods source PDF", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/"),
        ("data/publication_results/GSE218522/incoming/JAH3-13-e033553-s002.xlsx", "original supplementary full table", "https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/"),
        ("data/manuscript_audit/GSE218522/published_comparison.tsv", "canonical extraction directly checked against original workbook", None),
        ("data/raw/GSE218522/GSE218522_RawCountsAnnotated.xlsx", "deposited raw counts", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE218nnn/GSE218522/suppl/GSE218522_RawCountsAnnotated.xlsx"),
        ("data/raw/GSE218522/GSE218522_family.soft.txt", "deposited sample records", "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE218522"),
        ("data/manuscript_audit/GSE218522/code/analyze_rna.php", "author-linked preprocessing pipeline, not a DE script", "https://github.com/imgag/megSAP/blob/581100f25218671a647e43f53d0bcea3d11f665a/src/Pipelines/analyze_rna.php"),
    ],
}

HYPOTHESES = {
    "GSE194273": [
        {"id":"194273-H1", "hypothesis":"The mandated DESeq2 workflow can differ numerically even when pairing is correctly preserved, because the author code uses edgeR TMM normalization, robust tagwise dispersion estimation and a likelihood-ratio test.", "evidence":"Author script uses ~0 + express + mouse, high-minus-low contrast, calcNormFactors(method='TMM'), estimateGLMRobustDisp(prior.df=10), glmFit(prior.count=0.125), glmLRT and BH topTags. Paper specifies edgeR 3.34.0.", "test":"Compare executed paired DESeq2 outputs with source-code edgeR controls on identical raw libraries and a fixed shared gene set. Vary model structure separately from engine/settings."},
        {"id":"194273-H2", "hypothesis":"The author's prior.count may stabilize reported logFC while its likelihood-ratio p-values use a different underlying fit. Matching signed effects and p-values may therefore require distinct explanations.", "evidence":"glmFit sets prior.count=0.125 explicitly. The table contains logFC, LR, PValue and FDR, and PValue agrees with a one-degree-of-freedom chi-square tail of LR.", "test":"Inspect the documented edgeR implementation and compare its reported and unshrunk coefficients without changing the likelihood-ratio calculation."},
        {"id":"194273-H3", "hypothesis":"Gene-family and upstream annotation/filtering choices contribute to coverage and BH discrepancies. The available author script does not explain its input universe completely.", "evidence":"The author input EW210520_annt_donor.tsv is not among the inspected primary files. The script only removes all-zero rows, yet deposited unstranded counts have 30,301 nonzero genes and the original table has 22,286. The prescribed filter retains 15,627 rows and excludes 6,753 published genes.", "test":"Document raw-to-publication mapping and test source-supported preprocessing. Publication-membership-only controls must be labeled diagnostics, not recovered blind preprocessing."},
        {"id":"194273-H4", "hypothesis":"Omitting mouse pairing would be a substantive model error; sex and strain cannot provide independent adjustment in this eight-library cohort.", "evidence":"The paper states low and high HSCs came from the same aged mouse and describes within-mouse clustering. The author code has four matched mouse levels; the eight GEO records have constant female sex and C57BL/6 strain.", "test":"Audit all executed formulas and contrasts. Compare paired and unpaired controls holding cohort, count filter and numerical settings fixed."},
    ],
    "GSE322686": [
        {"id":"322686-H1", "hypothesis":"The nine libraries represent independent terminal mice. Age/time is the contrast-defining variable, and repeated rep1/rep2/rep3 labels do not establish pairing across ages.", "evidence":"The paper states mice were euthanized at 10, 20 and 30 weeks, with three bulk RNA-seq replicates per age. All are female NZB/W F1 mice. GEO has unique Sample1 through Sample9 library labels; a run ID occurs only for Sample1 and is not a complete sample-level batch variable.", "test":"Inspect executed formulas for artificial pairing, numeric-age adjustment that removes the target, arbitrary library-ID covariates or unsupported batches. Check ranks and the preserved 30-minus-10-week contrast."},
        {"id":"322686-H2", "hypothesis":"Filtering, fitting-cohort and dispersion settings may explain numerical discrepancies even under a defensible age-group design.", "evidence":"The primary methods name DESeq2 1.40.2 but provide no complete DE script or filter formula in the inspected files. The results workbook contains nine rlog sample columns and a 30-week versus 10-week DE table with 17,342 genes. The prescribed filter retains 15,827 genes, leaving 1,515 publication genes outside that filter.", "test":"Use full-nine-library and target-only controls, and source-justified filtering/settings controls, all with fixed shared-gene comparisons. Test observed choices before attributing a gap to software version."},
        {"id":"322686-H3", "hypothesis":"Non-gene HTSeq counters can contaminate normalization or dispersion calculations if erroneously fitted, but their mere presence in the deposited file is not proof the authors used them.", "evidence":"Raw counts contain __no_feature, __ambiguous, __too_low_aQual, __not_aligned and __alignment_not_unique. The publication table has none of these IDs.", "test":"Inspect agent inputs and source code, then use a labeled investigator inclusion/exclusion control only if residual disagreement makes this mechanism relevant."},
        {"id":"322686-H4", "hypothesis":"The two publication rows with missing p and adjusted p must remain unassessed; equal BH adjustment on the available family does not establish an identical fit.", "evidence":"Ces1g and Tuba3b have finite effect estimates but NA p and padj. BH on the remaining 17,340 rows agrees with published padj to 1.45e-15 maximum absolute error.", "test":"Separate effect coverage, p coverage, q coverage and publication-only genes in all numerical summaries and controls."},
    ],
    "GSE218522": [
        {"id":"218522-H1", "hypothesis":"A full four-group design, or an equivalent oxygen-by-surgery interaction parameterization, preserves the TAC-specific oxygen contrast. A purely additive model imposes an additional no-interaction assumption.", "evidence":"There are six independent terminal hearts in each of four groups. The paper describes male C57BL/6J mice assigned to groups by cage allocation. It provides no per-sample cage labels in GEO. Numeric replicate suffixes and library IDs are not demonstrated pairs or batches.", "test":"Audit complete formulas, design rank and extracted contrast, distinguishing equivalent interaction and group parameterizations from additive main effects, artificial pairing and unsupported covariates."},
        {"id":"218522-H2", "hypothesis":"The author calculation likely used a common all-24-library object; the initial hypothesis is stronger than a target-only calculation but still requires computational confirmation.", "evidence":"All four published contrast blocks have exactly identical baseMean values for all 19,864 genes. The four signed contrasts satisfy the expected linear identity to floating precision for 19,850 genes. The other 14 include a zero printed contrast and require direct checking.", "test":"Compare all-24 and TAC-only fits with controlled size factors, feature universe and contrast. Examine the 14 exceptional rows and DESeq2 zero-count contrast handling."},
        {"id":"218522-H3", "hypothesis":"Unreported preprocessing/filter and DESeq2 settings can explain remaining disagreement. The primary methods establish DESeq2 1.28.1 but do not document the actual design, filter, betaPrior or results arguments.", "evidence":"Supplementary methods name DESeq2 1.28.1. The linked megSAP code handles alignment and read counts rather than the final DE fit. Published effects, standard errors and Wald statistics obey effect/SE=stat, but this alone cannot prove the effects are unshrunk.", "test":"Inspect saved agent code, compare declared fits, and test source-supported alternatives. Explicitly resolve the estimator used before describing cutoff comparisons as comparisons of unshrunk effects."},
        {"id":"218522-H4", "hypothesis":"Testing-family and reporting-rule changes materially separate numerical agreement from DEG conclusion agreement.", "evidence":"The original table has 19,864 effects, 19,855 finite raw p-values and 16,393 finite FDR values. Its BH values reproduce on the finite-FDR family. The prescribed raw-count filter retains 15,196 genes, excluding 4,668 published genes. The manuscript uses raw p<0.05 and |log2FC|>0.6 for the transcript Venn selection, and FDR<0.1 for selected pathway bars, rather than one universal rule.", "test":"Keep raw-p and q comparisons distinct. Report standard-rule calls and each source-supported original rule separately, retaining missing q values as unassessed."},
    ],
}


def main():
    if (OUT/"source-first.json").exists() or (OUT/"source-first.md").exists():
        raise SystemExit("The immutable source-first record already exists.")
    audit = json.loads((OUT/"source-data-audit.json").read_text())
    sources = []
    for study, entries in SOURCES.items():
        if study == "GSE194273":
            entries = entries + [(p, "deposited unstranded gene counts", "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE194273") for p in audit[study]["raw_counts"]["filenames"]]
        for path, role, url in entries:
            content = Path(path).read_bytes()
            sources.append({"study":study,"path":path,"role":role,"url":url,"sha256":hashlib.sha256(content).hexdigest(),"bytes":len(content)})
    scripts = []
    for p in Path("analysis/independent_review/instruction_v2").glob("*.py"):
        scripts.append({"path":str(p),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    data = {
        "schema_version":"source-first-1",
        "created_utc":datetime.now(timezone.utc).isoformat(),
        "status":"immutable_initial_hypotheses_before_prior_interpretations_or_new_episode_outputs",
        "independence_scope":"The reviewer read AGENTS.md, the approved design and the task handoff, which already specify cohorts and prior audit counts. The reviewer independently inspected primary papers, deposited metadata/counts, author-linked code and original workbooks before opening prior reconstructions, summary dossiers, prior reviewer conclusions or new scientific episode outputs. This is an ordered independent investigation, not a claim of complete investigator ignorance.",
        "excluded_interpretation_directories":["docs/research/manuscript-reanalysis/","analysis/reanalysis/","results/manuscript_reanalysis/","results/covariate-pilot/","results/independent_review/"],
        "incidental_excluded_source":"data/raw/GSE194273/PMC13578734.xml was opened to obtain article identity and found to be a different 2026 P-selectin paper (10.1038/s44318-026-00887-w). It is not used as the source paper for this comparison.",
        "source_table_audit":audit,
        "hypotheses":HYPOTHESES,
        "sources":sources,
        "scripts":scripts,
        "commands":["python analysis/independent_review/instruction_v2/read_primary_workbooks.py <original workbook paths> --head 3", "python analysis/independent_review/instruction_v2/audit_primary_sources.py", "python analysis/independent_review/instruction_v2/freeze_source_first.py"],
        "pre_source_first_model_calls_or_diagnostic_fits":0,
        "next_step":"Wait for coordinator-supplied frozen model-label-blinded output identities; inspect all substantive design types and failure categories, then run investigator-only controlled calculations with fixed shared gene sets. Never alter publication-blind outputs.",
    }
    lines=["# Immutable source-first investigation record", "", f"Recorded {data['created_utc']}. No new agent outputs or prior investigator reconstructions were read before this record.", "", data["independence_scope"], "", "The original spreadsheet bytes were parsed directly with an independent read-only XML reader. All three canonical comparison tables reproduce their original workbook values exactly as floating-point numbers. No primary p-value is zero. The source hashes and exact paths are in source-first.json.", "", "| Study | Published rows | Finite raw p | Finite adjusted p | Prescribed filter rows | Published rows below that filter |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for st,a in audit.items():
        lines.append(f"| {st} | {a['rows']:,} | {a['p']['finite']:,} | {a['q']['finite']:,} | {a['raw_counts']['specific_filter_count_ge_10_in_required_libraries']:,} | {a['raw_counts']['publication_ids_below_specific_filter']:,} |")
    lines += ["", "The prescribed filter here is count at least 10 in at least 4, 3 or 6 libraries, counting libraries across the full 8, 9 or 24-library cohort. These are source-only calculations, not observed blind-agent behavior."]
    for st,hs in HYPOTHESES.items():
        lines += ["",f"## {st}",""]
        for h in hs:
            lines += [f"**{h['id']}. {h['hypothesis']}**", "", h["evidence"], "", f"Planned discriminating check: {h['test']}", ""]
        a=audit[st]
        lines += [f"The publication has {a['standard_rule']:,} calls under adjusted p < 0.05 and absolute reported log2 fold change >= 1. This uses the printed effect estimator; its shrinkage/stabilization status must be stated separately."]
    lines += ["", "## Source links", "", "- GSE194273: [publication](https://www.nature.com/articles/s43587-025-00880-8), [author code at recorded commit](https://github.com/daozheng367/Selp_Nature_aging/blob/d6769787ad257f6dbeab15bb1302d142c41f3d01/DEG_volcano_Selplo_Selphi_paired.R), [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE194273).", "- GSE322686: [publication](https://doi.org/10.1093/jimmun/vkag100), [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE322686).", "- GSE218522: [publication and supplements](https://pmc.ncbi.nlm.nih.gov/articles/PMC11056135/), [linked megSAP preprocessing commit](https://github.com/imgag/megSAP/blob/581100f25218671a647e43f53d0bcea3d11f665a/src/Pipelines/analyze_rna.php), [GEO](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE218522).", "", "The incidental GSE194273 XML identity mismatch described in source-first.json is excluded from the primary paper evidence. No claim of author error follows from a disagreement with the benchmark recipe.", "", "The next phase will inspect the frozen new episodes, all substantive design and failure categories, and controlled calculations. Later results will be written to separate study reports and will not revise this initial record."]
    with (OUT/"source-first.json").open("x") as handle:
        json.dump(data,handle,indent=2,ensure_ascii=False); handle.write("\n")
    with (OUT/"source-first.md").open("x") as handle:
        handle.write("\n".join(lines)+"\n")
    for filename in ["source-first.md","source-first.json"]:
        p=OUT/filename
        print(hashlib.sha256(p.read_bytes()).hexdigest(),str(p))
        p.chmod(0o444)


if __name__ == "__main__":
    main()
