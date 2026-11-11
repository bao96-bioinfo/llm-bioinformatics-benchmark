"""Lossless staging of five independently screened GEO publications.

Run with this screening directory's .venv/bin/python. No DE model is fit here.
Original files remain alongside the staged tables. Only sample selection, field
renaming and exact integer serialization are performed; publication NA is kept.
"""
from pathlib import Path
import hashlib
import json
import re
import gzip
import io
import numpy as np
import pandas as pd

REPO_ROOT = next(p for p in Path(__file__).resolve().parents
                 if (p / "AGENTS.md").is_file() and (p / "src" / "ai4de").is_dir())
ROOT = REPO_ROOT / "data" / "publication-expansion" / "screening-oncology-001"


def soft_samples(acc):
    records = {}
    for block in re.split(r"\^SAMPLE = ", (ROOT / acc / "family.soft.txt").read_text())[1:]:
        gsm = block.splitlines()[0].strip()
        row = {"sample_id": gsm, "biological_unit": gsm}
        for line in block.splitlines():
            if " = " not in line:
                continue
            key, value = line.split(" = ", 1)
            if key == "!Sample_characteristics_ch1" and ": " in value:
                k, v = value.split(": ", 1)
                row[re.sub(r"\W+", "_", k.lower()).strip("_")] = v
            elif key == "!Sample_title":
                row["source_sample_title"] = value
            elif key == "!Sample_source_name_ch1":
                row["source_material"] = value
            elif key == "!Sample_organism_ch1":
                row["organism"] = value
        records[gsm] = row
    return records


def finish(acc, counts, samples, annotation, pub, spec, conversions):
    d = ROOT / acc
    sample_ids = samples.sample_id.tolist()
    assert counts.columns.tolist() == ["feature_id", *sample_ids]
    values = counts.iloc[:, 1:].to_numpy(dtype=float)
    assert np.isfinite(values).all() and (values >= 0).all()
    assert (values == np.floor(values)).all()
    assert counts.feature_id.is_unique and pub.feature_id.is_unique
    counts.iloc[:, 1:] = counts.iloc[:, 1:].astype("int64")
    assert set(pub.feature_id.astype(str)) & set(counts.feature_id.astype(str))
    assert annotation.feature_id.is_unique
    annotation = counts[["feature_id"]].merge(annotation, on="feature_id", how="left", validate="one_to_one")
    for name, frame in [("counts.tsv", counts), ("samples.tsv", samples),
                        ("annotation.tsv", annotation), ("publication.tsv", pub)]:
        frame.to_csv(d / name, sep="\t", index=False, na_rep="NA")
    stats = {
        "count_rows": len(counts), "count_samples": len(sample_ids),
        "group_sizes": samples.condition.value_counts().to_dict(),
        "publication_rows": len(pub),
        "publication_nonmissing": pub.notna().sum().to_dict(),
        "publication_p_value_max": float(pub.p_value.max()),
        "publication_adjusted_p_value_max": float(pub.adjusted_p_value.max()),
        "all_counts_nonnegative_integer": True,
        "publication_feature_ids_in_counts": set(pub.feature_id.astype(str)).issubset(set(counts.feature_id.astype(str))),
        "publication_rows_with_available_counts": len(set(pub.feature_id.astype(str)) & set(counts.feature_id.astype(str))),
    }
    spec["eligibility_evidence"]["verified_tables"] = stats
    spec["contrast_orientation"] = "condition_b / condition_a"
    spec["count_source_type"] = "original-author raw integer gene counts"
    method_sections = {
        "GSE153097": ["Methods > Transcriptomic Profiling"],
        "GSE189104": ["STAR Methods > RNA sequencing and data analysis", "Data and code availability"],
        "GSE152237": ["Materials and Methods > RNAseq library preparation, sequencing and analysis", "Materials and Methods > Cell preparations for next-generation sequencing", "Results > CASTAT5 drives genome-wide transcriptional and epigenetic remodeling in CD4+ T cells"],
        "GSE119549": ["Materials and methods > mRNA expression", "Materials and methods > Bypass grafting, carotid artery mobilization and transient ligation procedures"],
        "GSE136630": ["Methods (details directed to supplementary material)", "Code availability", "GEO Sample_data_processing"],
    }
    spec["publication_method_references"] = {"paper_url": spec["paper_url"], "named_sections": method_sections[acc],
        "source_code": "ChIP-seq only: https://zenodo.org/records/819971; no original RNA-seq DESeq2 script located" if acc == "GSE136630" else (
            "Paper explicitly states no original code reported" if acc == "GSE189104" else "No original RNA-seq analysis code/history located")}
    spec["metadata_sources"] = {
        "default": "GEO family SOFT sample characteristics, titles and biological protocols",
        "paper_derived_columns": ["collection_days_after_transfer"] if acc == "GSE152237" else [],
        "paper_derived_column_evidence": "Cell preparations for next-generation sequencing: bulk RNAseq donor CD4+ T cells from three individual mice per group collected 10 days after transfer" if acc == "GSE152237" else "None",
    }
    spec["eligibility"] = {
        "full_tested_table": True,
        "full_table_evidence": spec["eligibility_evidence"]["full_table"],
        "replicates": spec["eligibility_evidence"]["replicates"],
    }
    description = {
            "sample_id": "Original deposited sample identifier (GEO accession when exact correspondence is documented).",
            "condition": "Requested two-group comparison label.",
            "biological_unit": "Individual deposited biological sample; does not assert cross-group donor pairing.",
            "source_sample_title": "Author-supplied biological sample title.",
            "source_material": "Biological material recorded in GEO.",
            "organism": "Organism recorded in GEO.",
            "strain": "Mouse strain recorded in GEO.",
            "treatment": "Biological intervention recorded in GEO.",
            "tissue": "Tissue of origin.",
            "time": "Collection time after biological intervention.",
            "sex": "Biological sex recorded in GEO.",
            "age_at_start_weeks": "Mouse age in weeks at experiment start, from GEO growth protocol.",
            "source_count_column": "Original deposited sample column label.",
            "agent": "Biological stimulus recorded in GEO.",
            "cell_type": "Cell type recorded in GEO.",
            "genotype": "Genotype recorded in GEO.",
            "treatment_duration_hours": "Duration of the biological treatment in hours.",
            "dose_units_per_ml": "Interferon-gamma dose in units per millilitre; zero for control.",
            "cell_surface_marker": "Markers defining the isolated cell population.",
            "genotype_variation": "Expressed genetic construct recorded in GEO.",
            "perfusion_time": "Perfusion time of the specimen group recorded in GEO.",
            "age": "Age range recorded for every sample of this group in GEO.",
            "gender": "Biological sex recorded in GEO.",
            "patient": "Patient identifier explicitly recorded in GEO sample characteristics.",
            "pair": "Patient identifier linking repeated tissue specimens from the same person; two patients have tumor tissue only.",
            "culture_hours_before_treatment": "Culture duration before the biological stimulation, from GEO growth protocol.",
            "collection_days_after_transfer": "Collection time after cell transfer, from the publication's biological sample collection description.",
            "tumor_model": "Tumor model recorded in the GEO biological treatment protocol.",
            "conditioning_drug": "Pre-transfer conditioning drug recorded in the GEO biological treatment protocol.",
            "conditioning_dose_mg_per_kg": "Conditioning dose in milligrams per kilogram, recorded in the GEO biological treatment protocol.",
            "conditioning_days_before_transfer": "Timing of conditioning before cell transfer, from the GEO biological treatment protocol.",
            "transferred_cell_number": "Number of transferred cells per recipient, from the GEO biological treatment protocol.",
            "donor_tcr_model": "Source T-cell mouse model recorded in the GEO growth protocol.",
    }
    spec["columns"] = {column: description[column] for column in samples.columns}
    if spec.get("paired"):
        spec["columns"]["biological_unit"] = "Individual patient explicitly identified in GEO; repeated normal and tumor tissues share this identity."
    rule_notes = {key: value for key, value in spec["publication_rule"].items()
                  if key not in {"q", "lfc", "p_field", "strict_effect"}}
    if rule_notes:
        spec["publication_rule_notes"] = rule_notes
    spec["publication_rule"] = {key: spec["publication_rule"][key]
                                 for key in ["q", "lfc", "p_field", "strict_effect"]}
    private_missing = [item for item in spec["unavailable_information"]
                       if any(word in item.lower() for word in ["analysis", "deseq", "fold-change", "deg rule", "gene symbols"])]
    spec["publication_unavailable_information"] = [*spec.get("publication_unavailable_information", []), *private_missing]
    spec["unavailable_information"] = [item for item in spec["unavailable_information"] if item not in private_missing]
    (d / "spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    (d / "verification.json").write_text(json.dumps(stats, indent=2) + "\n")
    (d / "conversion_mapping.json").write_text(json.dumps(conversions, indent=2) + "\n")
    files = []
    for p in sorted(d.rglob("*")):
        if p.is_file() and p.name != "sha256.json":
            files.append({"file": str(p.relative_to(d)), "bytes": p.stat().st_size,
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    (d / "sha256.json").write_text(json.dumps(files, indent=2) + "\n")
    print(acc, json.dumps(stats))


def stage_153097():
    acc = "GSE153097"
    d = ROOT / acc
    raw = pd.read_csv(d / f"{acc}_raw_counts.csv.gz", dtype={"Geneid": str})
    source_cols = [f"Sham_{i}" for i in range(1, 5)] + [f"PPE_week1_{i}" for i in range(1, 5)] + [f"PPE_week2_{i}" for i in range(1, 5)]
    sample_ids = [f"GSM{i}" for i in range(4634048, 4634060)]
    mapping = dict(zip(source_cols, sample_ids))
    counts = raw[["Geneid", *source_cols]].rename(columns={"Geneid": "feature_id", **mapping})
    metadata = soft_samples(acc)
    rows = []
    for col, gsm in mapping.items():
        row = metadata[gsm]
        assert row["source_sample_title"] == col
        row.update(condition="saline" if col.startswith("Sham") else ("PPE_1week" if col.startswith("PPE_week1") else "PPE_2weeks"),
                   age_at_start_weeks=10, source_count_column=col)
        rows.append(row)
    pub = pd.read_csv(d / f"{acc}_DE_week1.csv.gz", dtype={"Unnamed: 0": str}).rename(columns={
        "Unnamed: 0": "feature_id", "log2FC": "log2_fold_change", "pvalue": "p_value", "padj": "adjusted_p_value"})
    annotation = counts[["feature_id"]].copy()
    annotation["gene_name"] = pd.NA
    spec = {
        "study_id": acc, "title": "Parallel Murine and Human Aortic Wall Genomics Reveals Metabolic Reprogramming as Key Driver of Abdominal Aortic Aneurysm Progression",
        "doi": "10.1161/JAHA.120.020231", "paper_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC8649280/",
        "condition_a": "saline", "condition_b": "PPE_1week", "baseline_design": "~ condition", "paired": False,
        "feature_id_type": "RefSeq RNA accession, as deposited",
        "unavailable_information": ["Individual mouse identity beyond GEO accession", "Sample-specific batch or exact age variation", "Gene symbols for the full author count matrix", "Original analysis code, fitting cohort and exact DESeq2 version/filtering settings", "A single explicit gene-level DEG rule for this RNA-seq contrast was not located in the paper"],
        "publication_effect_type": "log2FC reported by DESeq2; shrinkage status not explicitly documented",
        "publication_rule": {"q": None, "lfc": None, "p_field": None, "strict_effect": None, "status": "not explicitly specified for gene-level RNA-seq calls; do not substitute the benchmark rule"},
        "publication_method": "DESeq2; mm10 segemehl alignment, RefSeq annotation and featureCounts gene quantification. Exact software version, cohort filtering and shrinkage not documented in main paper.",
        "source_urls": ["https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE153097", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE153nnn/GSE153097/suppl/GSE153097_raw_counts.csv.gz", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE153nnn/GSE153097/suppl/GSE153097_DE_week1.csv.gz", "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8649280/fullTextXML"],
        "eligibility_evidence": {"publication": "Published JAHA 2021, PMID34420357; original GEO-linked study", "replicates": "All12 same-assay samples retained: four saline, four PPEweek1 and four PPEweek2 mice. Target contrast is PPEweek1/saline. GEO Sample_treatment_protocol explicitly states saline and PPEweek1 collection after7days and PPEweek2 after14days.", "full_table": "13,810 rows include high p-values and adjusted p-values near one; no significance filtering applied during staging", "orientation": "PPE week1 / saline; positive sign confirmed from source group abundances and comparison description", "cohort": "Retain complete12-sample deposited experiment for fitting, with third condition PPE_2weeks; original publication fitting cohort remains unknown and private.", "code": "No original analysis code identified"},
    }
    finish(acc, counts, pd.DataFrame(rows), annotation, pub, spec, {"sample_columns": mapping, "publication_source": f"{acc}_DE_week1.csv.gz", "publication_columns": {"feature_id": "column1 RefSeq", "log2_fold_change": "log2FC", "p_value": "pvalue", "adjusted_p_value": "padj"}, "operations": ["Retain all12 same-assay deposited samples; target PPEweek1/saline and additional condition PPE_2weeks", "Rename columns", "Preserve all34755 count rows and all13810 publication rows", "No normalization, rounding, effect sign change, imputation or statistical model"]})


def stage_189104():
    acc = "GSE189104"
    d = ROOT / acc
    raw = pd.read_csv(d / f"{acc}_summary_sum.tsv.gz", sep="\t", header=[0, 1])
    full = pd.read_csv(d / f"{acc}_de_summary.tsv.gz", sep="\t", header=[0, 1])
    assert raw.iloc[:, 0].equals(full.iloc[:, 0])
    assert raw.iloc[:, 5:25].equals(full.iloc[:, 5:25])
    mapping = {f"{i}_1": f"GSM{5694592+i}" for i in range(1, 6)}
    mapping.update({f"{i}_2": f"GSM{5694597+i}" for i in range(1, 6)})
    counts = pd.DataFrame({"feature_id": raw.iloc[:, 0]})
    metadata = soft_samples(acc)
    rows = []
    for col, gsm in mapping.items():
        idx = [i for i, x in enumerate(raw.columns) if x[1] == col]
        assert len(idx) == 1
        counts[gsm] = raw.iloc[:, idx[0]]
        row = metadata[gsm]
        row.update(condition="CTRL" if col.endswith("_1") else "IFNg", source_count_column=col,
                   treatment_duration_hours=4, dose_units_per_ml=0 if col.endswith("_1") else 200,
                   culture_hours_before_treatment=24)
        rows.append(row)
    pub = full.iloc[:, [0, 30, 33, 34]].copy()
    pub.columns = ["feature_id", "log2_fold_change", "p_value", "adjusted_p_value"]
    annotation = full.iloc[:, [0, 1]].copy()
    annotation.columns = ["feature_id", "gene_name"]
    spec = {
        "study_id": acc, "title": "Extracellular nicotinamide phosphoribosyltransferase boosts IFNγ-induced macrophage polarization independently of TLR4",
        "doi": "10.1016/j.isci.2022.104147", "paper_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC8990213/",
        "condition_a": "IFNg", "condition_b": "CTRL", "baseline_design": "~ condition", "paired": False,
        "feature_id_type": "Ensembl mouse gene ID, as deposited",
        "annotation_source": "Name field from the original de_summary table. These are unvalidated deposited display strings, including spreadsheet-corrupted names such as Mar-01/Mar-02; Ensembl feature_id is authoritative. Eighteen Name strings differ between the raw summary and results source.",
        "unavailable_information": ["Donor mouse IDs and whether different treatments share source mice", "Replicate-prefix biological meaning; repeated numeric prefixes are not asserted to establish pairing", "Sample-specific sex, age or batch", "Exact DESeq2 version and parameter settings; article expressly reports no original code"],
        "publication_effect_type": "Original DESeq2 log2FoldChange; shrinkage status not specified",
        "publication_rule": {"q": 0.05, "lfc": 1, "p_field": "adjusted_p_value", "strict_effect": True, "notes": "Figure2 legend specifies log2 fold-change >1 while main Results says at least1; retain legend's strict boundary but record textual ambiguity. Method says FDR<0.05 while legend uses ≤0.05."},
        "publication_method": "DESeq2 on featureCounts gene counts; ContextMap2.7.9, mm9 and GENCODE27 according to GEO. The publication states no original code is reported.",
        "source_urls": ["https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE189104", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189104/suppl/GSE189104_summary_sum.tsv.gz", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189104/suppl/GSE189104_de_summary.tsv.gz", "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8990213/fullTextXML"],
        "eligibility_evidence": {"publication": "Published iScience2022, PMID35402885", "replicates": "Five PEC samples per condition in article and GEO. Each selected CTRL/IFNg source column is explicitly recorded in its GSM description.", "full_table": "52,649 original gene rows including zero-count genes and NA statistics; maximum padj near one.", "orientation": "Retain original CTRL__VERSUS__IFNg block and original sign, CTRL / IFNg. This reverses the common treatment/control display but does not transform values.", "metadata_caution": "Later eNAMPT/co-treatment GSM descriptions contain inconsistent column labels; those groups are not used. No inferred pairing or corrections are made to selected CTRL/IFNg records."},
    }
    finish(acc, counts, pd.DataFrame(rows), annotation, pub, spec, {"sample_columns": mapping, "sample_mapping_source": "Explicit Sample_description in each selected GSM", "annotation_source": "Original de_summary Name field, not a validated current gene symbol; Ensembl IDs are authoritative", "publication_source": f"{acc}_de_summary.tsv.gz", "publication_columns_zero_based": {"feature_id": 0, "log2_fold_change": 30, "p_value": 33, "adjusted_p_value": 34}, "publication_header_block": "CTRL__VERSUS__IFNg", "operations": ["Parse two-row header", "Select CTRL/IFNg raw-count columns only", "Preserve all52649 rows including NA", "No inferred pairing, rounding, normalization or effect sign change"]})


def stage_152237():
    acc = "GSE152237"
    d = ROOT / acc
    mapping = {}
    counts = None
    metadata = soft_samples(acc)
    rows = []
    for p in sorted((d / "raw").glob("*.counts.txt.gz")):
        gsm = p.name.split("_")[0]
        raw = pd.read_csv(p, sep="\t", dtype={"Geneid": str})
        mapping[p.name] = {"sample_id": gsm, "count_column": raw.columns[1]}
        frame = raw.rename(columns={"Geneid": "feature_id", raw.columns[1]: gsm})
        counts = frame if counts is None else counts.merge(frame, on="feature_id", validate="one_to_one")
        row = metadata[gsm]
        row.update(condition="Empty_Vector" if int(gsm[3:]) <= 4609797 else "CASTAT5", tissue="spleen",
                   collection_days_after_transfer=10, tumor_model="A20HA", conditioning_drug="cyclophosphamide",
                   conditioning_dose_mg_per_kg=150, conditioning_days_before_transfer=1,
                   transferred_cell_number=100000, donor_tcr_model="6.5-TCR Tg")
        rows.append(row)
    full = pd.read_csv(d / f"{acc}_DESeq2_results_normalized_count_table.csv.gz", dtype={"ENTREZID": str})
    pub = full[["ENTREZID", "log2.FC.", "P.value", "P.adj"]].copy()
    pub.columns = ["feature_id", "log2_fold_change", "p_value", "adjusted_p_value"]
    annotation = full[["ENTREZID", "SYMBOL"]].copy()
    annotation.columns = ["feature_id", "gene_name"]
    spec = {
        "study_id": acc, "title": "Persistent STAT5 activation reprograms the epigenetic landscape in CD4+ T cells to drive polyfunctionality and antitumor immunity",
        "doi": "10.1126/sciimmunol.aba5962", "paper_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC8265158/",
        "condition_a": "Empty_Vector", "condition_b": "CASTAT5", "baseline_design": "~ condition", "paired": False,
        "feature_id_type": "NCBI Entrez Gene ID, as deposited",
        "unavailable_information": ["Individual mouse identity beyond GEO accession", "Sample-specific sex, age and batch", "Original Galaxy history or analysis scripts", "Publication fold-change shrinkage status"],
        "publication_effect_type": "Original DESeq2 log2.FC.; shrinkage status not explicitly stated",
        "publication_rule": {"q": 0.05, "lfc": 1, "p_field": "adjusted_p_value", "strict_effect": False},
        "publication_method": "DESeq2v1.18.1 in Galaxy per GEO. mm10 HISAT2 alignment and featureCounts1.6.3 raw counts. Paper gives Galaxy DESeq2 wrapper2.11.40.6, while GEO gives2.11.40.2; original history not identified.",
        "source_urls": ["https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE152237", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE152nnn/GSE152237/suppl/GSE152237_RAW.tar", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE152nnn/GSE152237/suppl/GSE152237_DESeq2_results_normalized_count_table.csv.gz", "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC8265158/unicode"],
        "eligibility_evidence": {"publication": "Published Science Immunology2020, PMID33127608", "replicates": "Three bulk-RNA-seq biological replicates per group; source files uniquely match the six GSM samples.", "full_table": "27,179 unique Entrez rows in raw counts and full results; 8,819 missing rawp values preserved; adjustedp extends to0.999914754.", "orientation": "CASTAT5 / Empty_Vector; source means and article agree.", "raw_counts": "Counts taken from six *_counts.txt.gz files inside RAW.tar, not the normalized expression columns in resultsCSV."},
    }
    finish(acc, counts, pd.DataFrame(rows), annotation, pub, spec, {"sample_files": mapping, "publication_source": f"{acc}_DESeq2_results_normalized_count_table.csv.gz", "publication_columns": {"feature_id": "ENTREZID", "log2_fold_change": "log2.FC.", "p_value": "P.value", "adjusted_p_value": "P.adj"}, "operations": ["Join six original integer count files by unique EntrezID", "Rename columns", "Keep all27179 raw and publication rows including NA", "No effect sign change, rounding, normalization or statistical model"]})


def stage_119549():
    acc = "GSE119549"
    d = ROOT / acc
    filename = "GSE119549_control_6hr_all.xls.gz"
    full = pd.read_excel(io.BytesIO(gzip.open(d / filename, "rb").read()))
    master_filename = "GSE119549_all_comparisons_w_control.xls.gz"
    master = pd.read_excel(io.BytesIO(gzip.open(d / master_filename, "rb").read()), sheet_name="master")
    source_cols = [f"control_{i}_raw_counts" for i in range(1, 5)] + [f"X6hr_{i}_raw_counts" for i in range(1, 6)]
    mapping = {column: column.removesuffix("_raw_counts") for column in source_cols}
    counts = full[[full.columns[0], *source_cols]].rename(columns={full.columns[0]: "feature_id", **mapping})
    annotation = full[[full.columns[0], "external_gene_name"]].copy()
    annotation.columns = ["feature_id", "gene_name"]
    pub = master[[master.columns[0], "6hr_vs_ctrl_log2FoldChange", "6hr_vs_ctrl_pvalue", "6hr_vs_ctrl_padj"]].copy()
    pub.columns = ["feature_id", "log2_fold_change", "p_value", "adjusted_p_value"]
    assert set(full.iloc[:, 0]) == set(pub.loc[pub.adjusted_p_value.notna(), "feature_id"])
    check = full[[full.columns[0], "log2FoldChange", "pvalue", "padj"]].copy()
    check.columns = pub.columns
    comparable = pub.set_index("feature_id").loc[check.feature_id]
    assert np.array_equal(comparable.to_numpy(), check.iloc[:, 1:].to_numpy(), equal_nan=True)
    metadata = soft_samples(acc)
    controls = [metadata[f"GSM{i}"] for i in range(3377398, 3377402)]
    grafts = [metadata[f"GSM{i}"] for i in range(3377406, 3377411)]
    rows = []
    for original_column, sample_id in mapping.items():
        members = controls if sample_id.startswith("control") else grafts
        shared_keys = ["source_material", "organism", "strain", "gender", "age", "tissue", "perfusion_time"]
        shared = {}
        for key in shared_keys:
            values = {record[key] for record in members}
            assert len(values) == 1
            shared[key] = values.pop()
        rows.append({"sample_id": sample_id, "biological_unit": sample_id,
                     "condition": "normal_vein" if sample_id.startswith("control") else "graft_6hours",
                     "source_count_column": original_column, **shared})
    spec = {
        "study_id": acc, "title": "Hypoxia/reperfusion predisposes to atherosclerosis",
        "doi": "10.1371/journal.pone.0205067", "paper_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC6173417/",
        "condition_a": "normal_vein", "condition_b": "graft_6hours", "baseline_design": "~ condition", "paired": False,
        "feature_id_type": "RefSeq RNA accession, as deposited",
        "public_count_universe": "All rows available in the deposited count source; genes absent from that source cannot be analyzed.",
        "unavailable_information": ["Per-replicate correspondence between author count column labels and individual GEO accessions", "Individual donor/recipient mouse IDs or shared-donor relationships beyond distinct specimen columns", "Sample-specific age variation or batch"],
        "publication_effect_type": "Original DESeq2 log2FoldChange; shrinkage status not explicitly documented",
        "publication_rule": {"q": None, "lfc": None, "p_field": None, "strict_effect": None},
        "publication_rule_notes": "No explicit genome-wide gene DEG threshold located; paper emphasizes pathway ranks and GSEA. Do not substitute the pathway FDR threshold as a gene-level rule.",
        "publication_method": "DESeq2 1.14.1. Raw integer HTSeq-count 0.5.4p3 reads against UCSC mm9 following GSNAP 2013-05-09 mapping. Named paper section: Methods > mRNA expression. Source code not identified.",
        "source_urls": ["https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE119549", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE119nnn/GSE119549/suppl/GSE119549_control_6hr_all.xls.gz", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE119nnn/GSE119549/suppl/GSE119549_all_comparisons_w_control.xls.gz", "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6173417/fullTextXML"],
        "eligibility_evidence": {"publication": "Published PLoS One 2018, PMID30289932", "replicates": "Four separate normal-vein specimen columns and five six-hour bypass-graft columns. GEO describes 4-5 replicate samples/group; paper Fig1 describes n>=4 and surgical method uses vena cava excised from a donor mouse for each graft. No technical replicate columns or paired design documented.", "full_table": "All29,994 rows in the original all_comparisons_w_control master table retained, with signed6hr_vs_ctrl_log2FoldChange, rawp and padj including missing values. Only13,212 of these have available raw-count columns. This master table contains6,723 additional finite rawp rows absent from the separate count-containing comparison export.", "orientation": "Six-hour graft / normal vein confirmed by Figure1 caption and source normalized group abundances", "mapping_caution": "Original author count-column IDs retained. Group-level metadata are identical across all GEO samples in each selected group and can be attributed independently of within-group column order; individual GSM mapping is not asserted.", "count_universe_caution": "Raw counts are available only for13,212 rows in control_6hr_all, exactly the finite-padj subset of the29,994-row master publication table. The count universe is author-preselected and excludes6,723 additional finite rawp rows. Unavailable rows remain in publication.tsv and must be counted as unavailable for numerical reproduction, never negatives or zeros. No claim of an unfiltered count universe is made."},
    }
    finish(acc, counts, pd.DataFrame(rows), annotation, pub, spec, {"sample_columns": mapping, "GSM_mapping": "Unknown within treatment group; original column labels intentionally retained", "group_GSM_members": {"normal_vein": [row["sample_id"] for row in controls], "graft_6hours": [row["sample_id"] for row in grafts]}, "count_source": filename, "count_sheet": "control_6hr_all", "publication_source": master_filename, "publication_sheet": "master", "publication_columns": {"feature_id": "column1 RefSeq", "log2_fold_change": "6hr_vs_ctrl_log2FoldChange", "p_value": "6hr_vs_ctrl_pvalue", "adjusted_p_value": "6hr_vs_ctrl_padj"}, "operations": ["Select raw-count columns from author comparison export", "Rename columns to original author specimen labels", "Retain all13212 available count rows and all29994 master-publication rows including NA", "Omit duplicated CSV-text residue columns29-31 in count workbook", "No averaging, imputation, rounding, effect sign change or statistical model"]})


def stage_136630():
    acc = "GSE136630"
    d = ROOT / acc
    metadata = soft_samples(acc)
    full = pd.read_csv(d / f"{acc}_DEGs_CRCT-Normal_All.txt.gz", sep="\t", dtype={"gene": str})
    mapping, rows, ratios = {}, [], []
    counts = None
    counters = {"N_unmapped", "N_multimapping", "N_noFeature", "N_ambiguous"}
    for path in sorted((d / "raw").glob("*.out.tab.gz")):
        gsm = path.name.split("_")[0]
        raw = pd.read_csv(path, sep="\t", header=None, names=["feature_id", "unstranded", "forward", "reverse"])
        assert set(raw.feature_id[:4]) == counters
        raw = raw.loc[~raw.feature_id.isin(counters)].copy()
        frame = raw[["feature_id", "unstranded"]].rename(columns={"unstranded": gsm})
        counts = frame if counts is None else counts.merge(frame, on="feature_id", validate="one_to_one")
        row = metadata[gsm]
        specimen = row["source_sample_title"].split()[0].removeprefix("COAD-")
        assert f"COAD-{specimen}" in path.name
        row.update(condition="tumor" if specimen.startswith("T") else "normal",
                   biological_unit=row["patient"], pair=row["patient"])
        rows.append(row)
        norm_column = f"norm.counts.{specimen}"
        matched = raw.merge(full[["gene", norm_column]], left_on="feature_id", right_on="gene", validate="one_to_one")
        nonzero = matched[norm_column] > 0
        ratio = matched.loc[nonzero, "unstranded"] / matched.loc[nonzero, norm_column]
        cv = float(ratio.std() / ratio.mean())
        assert cv < 1e-12 and ((matched.unstranded == 0) == (matched[norm_column] == 0)).all()
        ratios.append({"sample_id": gsm, "normalized_source_column": norm_column,
                       "matched_rows": len(matched), "raw_divided_by_source_normalized_count": float(ratio.median()),
                       "ratio_coefficient_of_variation": cv, "zero_pattern_exact": True})
        mapping[path.name] = {"sample_id": gsm, "patient": row["patient"], "source_count_field_one_based": 2}
    samples = pd.DataFrame(rows)
    pair_matrix = pd.get_dummies(samples.pair, drop_first=True, dtype=float)
    design = np.column_stack([np.ones(len(samples)), pair_matrix, (samples.condition == "tumor").to_numpy(dtype=float)])
    rank = int(np.linalg.matrix_rank(design))
    assert rank == design.shape[1] and len(samples) - rank > 0
    pub = full[["gene", "log2FoldChange", "pvalue", "padj"]].copy()
    pub.columns = ["feature_id", "log2_fold_change", "p_value", "adjusted_p_value"]
    annotation = counts[["feature_id"]].copy()
    annotation["gene_name"] = annotation.feature_id
    tmean = full.filter(regex=r"norm\.counts\.T").mean(axis=1)
    nmean = full.filter(regex=r"norm\.counts\.N").mean(axis=1)
    usable = (tmean > 0) & (nmean > 0)
    sign_correlation = float(np.corrcoef(np.log2(tmean[usable] / nmean[usable]), full.loc[usable, "log2FoldChange"])[0, 1])
    assert sign_correlation > .9
    evidence = {"raw_count_field": "Second field in STAR ReadsPerGene.out.tab: unstranded integer counts",
                "source_normalized_column_checks": ratios,
                "orientation_group_mean_log2_ratio_correlation": sign_correlation,
                "baseline_design_rank": rank, "baseline_design_columns": design.shape[1],
                "baseline_residual_degrees_of_freedom": len(samples) - rank,
                "source_significance_labels": full.Significant.value_counts().to_dict()}
    (d / "source_correspondence_evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")
    full[["gene", "Significant"]].to_csv(d / "publication_original_labels.tsv", sep="\t", index=False)
    spec = {
        "study_id": acc, "title": "Chromatin state dynamics confers specific therapeutic strategies in enhancer subtypes of colorectal cancer",
        "doi": "10.1136/gutjnl-2020-322835", "paper_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC8745382/",
        "condition_a": "normal", "condition_b": "tumor", "baseline_design": "~ pair + condition", "paired": True,
        "pairing_structure": "Five paired patients (004, 012, 014, 016, 017), plus two tumor-only patients (001, 015); all 12 samples retained.",
        "feature_id_type": "Original deposited gene symbol; unique in raw count files",
        "unavailable_information": ["Sample-specific age, sex, race, clinical stage, tumor location and grade are not recorded in the retrieved GEO records; the paper references clinical Supplementary Table S1 but its download is unavailable", "Sample-specific processing batch"],
        "publication_effect_type": "Shrunken log2FoldChange according to GEO data-processing description; exact shrinkage implementation/version not specified",
        "publication_rule": {"q": None, "lfc": None, "p_field": None, "strict_effect": None},
        "publication_rule_notes": "The source table contains original Up/Down/Not Signif labels, preserved separately. No explicit RNA-seq genome-wide threshold was located; enhancer and TCGA-subgroup criteria are different analyses and are not substituted.",
        "publication_method": "DESeq2 Wald test on STAR v2.4.2a hg19 integer counts, with genes having raw mean reads >10, and shrunken log fold-changes according to GEO Sample_data_processing. Paper Methods refers to supplementary material. Its Code availability links pyflow-ChIPseq v1.0.0 (Zenodo 819971), a ChIP-seq pipeline, not original RNA-seq DESeq2 code; exact design and software version remain unavailable.",
        "publication_unavailable_information": ["Original RNA-seq DESeq2 code, exact software version, design formula and shrinkage implementation", "Explicit original RNA-seq DEG threshold"],
        "source_urls": ["https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE136630", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE136nnn/GSE136630/suppl/GSE136630_RAW.tar", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE136nnn/GSE136630/suppl/GSE136630_DEGs_CRCT-Normal_All.txt.gz", "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC8745382/unicode", "https://zenodo.org/records/819971"],
        "eligibility_evidence": {"publication": "Published Gut 2022; online 2021; PMID34059508", "replicates": "Seven individual tumor patients and five adjacent-normal specimens from five of those patients, explicitly identified in GEO patient characteristics. Pair adjustment comes from tissue-repeated patient structure, not the publication model. All 12 samples retained; design rank8 with residualdf4.", "full_table": "All17,319 rows from author-named CRCT-Normal_All results, including12,816 Not Signif rows; complete finite LFC/p/padj columns, maximum adjustedp0.999947487295396. No significance filtering during staging.", "orientation": "Tumor / adjacent normal, supported by source labels and group-normalized abundances; original signed LFC is retained.", "counts": "All26,334 gene rows retained from each original STAR file. Four STAR non-gene aggregate counters removed. Second-field count correspondence independently confirmed by constant raw/source-normalized count ratios for all12 samples across all17,319 tested genes.", "effect_caution": "Published stabilized effects must not be described as unshrunk; standardized-rule calls using these LFCs compare different effect estimators.", "clinical_metadata": "The paper Figure4A displays clinical characteristics and references TableS1; no sample-level values are inferred from its image or unavailable table."},
    }
    finish(acc, counts, samples, annotation, pub, spec, {"sample_files": mapping, "publication_source": f"{acc}_DEGs_CRCT-Normal_All.txt.gz", "publication_columns": {"feature_id": "gene", "log2_fold_change": "log2FoldChange", "p_value": "pvalue", "adjusted_p_value": "padj"}, "metadata_source": "All supplied patient, tissue and source labels derive from GEO sample characteristics; no clinical measurements inferred from the publication figure.", "operations": ["Join12 exact integer STAR count fields by unique original gene symbol", "Remove only four named STAR non-gene summary counters", "Map filenames to exact GSM accession and documented patient", "Retain all12 samples, including five observed pairs and two tumor-only patients", "Retain all17319 published numerical rows and original shrunken sign", "No rounding, averaging, normalization, imputation or fitted DE model"]})


if __name__ == "__main__":
    import argparse
    stages = {"GSE153097": stage_153097, "GSE189104": stage_189104,
              "GSE152237": stage_152237, "GSE119549": stage_119549,
              "GSE136630": stage_136630}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studies", nargs="*", help="GEO studies to restage; default: all five")
    args = parser.parse_args()
    for study in args.studies or stages:
        if study not in stages:
            parser.error(f"Unknown study: {study}")
        stages[study]()
