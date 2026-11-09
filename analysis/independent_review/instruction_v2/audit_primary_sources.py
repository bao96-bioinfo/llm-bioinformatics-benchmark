"""Source-only audit. Does not import reference fits or investigator conclusions."""

import csv
import gzip
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path

from read_primary_workbooks import read_workbook

OUT = Path("results/instruction-study/independent-review-001")


def finite(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def number(x):
    try:
        return float(x)
    except (ValueError, TypeError):
        return None


def bh(p):
    order = sorted(range(len(p)), key=p.__getitem__)
    out = [None] * len(p)
    last = 1.0
    for rank in range(len(p), 0, -1):
        i = order[rank - 1]
        last = min(last, p[i] * len(p) / rank)
        out[i] = last
    return out


def summarize(rows, id_col, lfc_col, p_col, q_col):
    selected = [[r[i] if i < len(r) else None for i in [id_col, lfc_col, p_col, q_col]] for r in rows]
    res = {"rows": len(selected), "unique_ids": len({r[0] for r in selected})}
    for j, key in enumerate(["lfc", "p", "q"], 1):
        vals = [r[j] for r in selected]
        num = [v for v in vals if finite(v)]
        res[key] = {"finite": len(num), "missing": len(vals) - len(num), "zero": sum(v == 0 for v in num), "minimum_positive": min((v for v in num if v > 0), default=None)}
    res["standard_rule"] = sum(finite(r[3]) and r[3] < 0.05 and finite(r[1]) and abs(r[1]) >= 1 for r in selected)
    res["q_lt_0_05"] = sum(finite(r[3]) and r[3] < 0.05 for r in selected)
    res["q_lt_0_01"] = sum(finite(r[3]) and r[3] < 0.01 for r in selected)
    res["raw_p_lt_0_05_abs_lfc_gt_0_6"] = sum(finite(r[2]) and r[2] < 0.05 and finite(r[1]) and abs(r[1]) > 0.6 for r in selected)
    both = [r for r in selected if finite(r[2]) and finite(r[3])]
    qs = bh([r[2] for r in both])
    res["bh_over_finite_q_family"] = {"n": len(both), "max_absolute_error": max((abs(q-r[3]) for q,r in zip(qs,both)), default=None), "within_1e_minus_12": sum(abs(q-r[3]) <= 1e-12 for q,r in zip(qs,both))}
    return res, selected


def count_summary(rows, required, pub_ids):
    genes = {r[0]: [int(v) for v in r[1:]] for r in rows}
    qualifying = {g for g, v in genes.items() if sum(n >= 10 for n in v) >= required}
    return {"rows": len(rows), "unique_ids": len(genes), "all_zero": sum(not any(v) for v in genes.values()), "nonzero": sum(any(v) for v in genes.values()), "specific_filter_count_ge_10_in_required_libraries": len(qualifying), "required_libraries": required, "publication_ids_absent": len(set(pub_ids)-set(genes)), "publication_ids_below_specific_filter": len(set(pub_ids)-qualifying), "sample_columns": len(rows[0])-1}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    all_results = {}
    workbooks = {
        "GSE194273": ("data/manuscript_audit/GSE194273/43587_2025_880_MOESM3_ESM.xlsx", "DEGs Selp_hi vs Selp_lo", 1, 0, 2, 5, 6),
        "GSE322686": ("data/raw/GSE322686/GSE322686_DeSeq2_metadata.xlsx", "Sheet1", 2, 0, 11, 14, 15),
        "GSE218522": ("data/publication_results/GSE218522/incoming/JAH3-13-e033553-s002.xlsx", "All transcripts", 2, 0, 23, 27, 28),
    }
    for st, (path, sheet, skip, idcol, lfc, p, q) in workbooks.items():
        rows = dict(read_workbook(path))[sheet][skip:]
        result, selected = summarize(rows, idcol, lfc, p, q)
        result["primary_workbook"] = path
        result["sheet"] = sheet
        result["source_sha256"] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        extracted = Path("data/manuscript_audit")/st/("published_selp_high_vs_low.tsv" if st == "GSE194273" else "published_comparison.tsv")
        with extracted.open() as handle:
            tsv = list(csv.DictReader(handle, delimiter="\t"))
        table = {r.get("source_feature_id", r["feature_id"]):r for r in tsv}
        mismatches = []
        max_errors = [0.0]*3
        for gene, *values in selected:
            row = table.get(gene)
            if row is None:
                mismatches.append([gene, "absent"])
                continue
            for j, field in enumerate(["log2_fold_change", "p_value", "adjusted_p_value"]):
                val = number(row[field])
                source = values[j]
                if finite(val) and finite(source):
                    max_errors[j] = max(max_errors[j], abs(val-source))
                    if not math.isclose(val, source, rel_tol=1e-13, abs_tol=0):
                        mismatches.append([gene, field, source, val])
                elif finite(val) != finite(source):
                    mismatches.append([gene, field, source, val])
        result["canonical_tsv_check"] = {"path":str(extracted), "rows":len(tsv), "mismatches_beyond_1e_minus_13_relative":len(mismatches), "max_absolute_errors_lfc_p_q":max_errors}
        result["missing_statistics_examples"] = [r for r in selected if not all(finite(v) for v in r[1:])][:8]
        if st == "GSE194273":
            duplicate = dict(read_workbook("data/manuscript_audit/GSE194273/43587_2025_880_MOESM9_ESM.xlsx"))["Fig. 3b"][1:]
            result["supplement_and_source_data_identical"] = duplicate == rows
            matrix = {}
            paths = sorted(Path("data/raw/GSE194273").glob("GSM*_ReadsPerGene.out.tab.gz"))[:8]
            for i, pth in enumerate(paths):
                with gzip.open(pth,"rt") as handle:
                    for line in handle:
                        gene, unstranded, *_ = line.strip().split("\t")
                        if gene.startswith("N_"):
                            continue
                        matrix.setdefault(gene.split(".")[0], [0]*8)[i] = int(unstranded)
            result["raw_counts"] = count_summary([[g]+v for g,v in matrix.items()], 4, [r[0] for r in selected])
            result["raw_counts"]["filenames"] = [str(pth) for pth in paths]
            result["likelihood_ratio_negative_values"] = {"count": sum(r[4] < 0 for r in rows), "minimum": min(r[4] for r in rows)}
            result["chi_square_one_df_pvalue_max_absolute_error"] = max(abs(math.erfc(math.sqrt(max(0,r[4])/2))-r[5]) for r in rows)
        elif st == "GSE322686":
            with gzip.open("data/raw/GSE322686/GSE322686_BulkRNA_rawcounts.txt.gz", "rt") as handle:
                raw = list(csv.reader(handle, delimiter="\t"))[1:]
            result["raw_counts"] = count_summary([r for r in raw if not r[0].startswith("__")], 3, [r[0] for r in selected])
            result["raw_counts"]["assignment_counters"] = [r[0] for r in raw if r[0].startswith("__")]
            result["wald_lfc_divided_by_se_max_absolute_error"] = max(abs(r[11]/r[12]-r[13]) for r in rows if len(r)>13 and finite(r[13]))
        else:
            raw = dict(read_workbook("data/raw/GSE218522/GSE218522_RawCountsAnnotated.xlsx"))["RawCounts"][2:]
            result["raw_counts"] = count_summary(raw, 6, [r[0] for r in selected])
            result["all_four_contrast_baseMean_values_identical"] = all(r[1]==r[8]==r[15]==r[22] for r in rows)
            result["wald_lfc_divided_by_se_max_absolute_error"] = max(abs(r[23]/r[25]-r[26]) for r in rows if len(r)>26 and finite(r[26]))
            result["contrast_identity_lfc_IV_minus_II_minus_III_plus_I_max_absolute_error"] = max(abs(r[23]-r[9]-r[16]+r[2]) for r in rows if all(finite(r[j]) for j in [23,9,16,2]))
        all_results[st] = result
    (OUT/"source-data-audit.json").write_text(json.dumps(all_results, indent=2, ensure_ascii=False)+"\n")
    print(json.dumps(all_results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
