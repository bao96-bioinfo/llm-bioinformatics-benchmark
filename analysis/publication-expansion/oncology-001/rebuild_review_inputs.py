"""Rebuild and verify source-derived inputs for the independent oncology controls.

Default mode reads sources and compares derived values with the preserved review
inputs. It never changes the evaluated inputs or review artifacts. --output writes
the rebuilt inputs to a new directory under this review's analysis directory.
Requires pandas, numpy and xlrd (the oncology source-download venv provides them).
"""
import argparse
import gzip
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd

from reviewlib import ANALYSIS, ROOT, now, rel, sha

SOURCE = ROOT / "data/publication-expansion/screening-oncology-001"
derived = {}
source_hashes = {}
checks = {}
allow_missing_reference = False


def remember(path):
    source_hashes[rel(path)] = sha(path)
    return path


def store(study, name, frame):
    target = ANALYSIS / study / name
    if target.exists():
        saved = pd.read_csv(target, sep="\t")
        pd.testing.assert_frame_equal(
            frame.reset_index(drop=True), saved, check_dtype=False,
            check_exact=False, rtol=1e-12, atol=1e-12,
        )
        checks[rel(target)] = {"sha256": sha(target), "rows": len(frame), "values_match": True}
    elif allow_missing_reference:
        checks[rel(target)] = {"rows": len(frame), "reference_available": False}
    else:
        raise FileNotFoundError(target)
    derived[f"{study}/{name}"] = frame.reset_index(drop=True)


def workbook119(label):
    path = remember(SOURCE / "GSE119549" / f"GSE119549_{label}_all.xls.gz")
    frame = pd.read_excel(io.BytesIO(gzip.decompress(path.read_bytes())), engine="xlrd")
    frame = frame.rename(columns={frame.columns[0]: "feature_id"}).set_index("feature_id")
    assert frame.index.is_unique
    return frame


def raw_columns(frame):
    return [c for c in frame if c.endswith("_raw_counts")]


def rebuild119():
    books = {label: workbook119(label) for label in ["control_1hr", "control_6hr", "control_24hr"]}
    factors = []
    columns = {}
    sample_sources = {}
    for frame in books.values():
        for column in raw_columns(frame):
            sample = column.removesuffix("_raw_counts")
            raw = frame[column]
            if sample in columns:
                shared = raw.index.intersection(columns[sample].index)
                assert np.array_equal(raw.loc[shared], columns[sample].loc[shared])
                columns[sample] = columns[sample].combine_first(raw)
                continue
            assert np.isfinite(raw).all() and (raw >= 0).all() and (raw == raw.astype(int)).all()
            columns[sample] = raw
            sample_sources[sample] = frame
    six = books["control_6hr"]
    common_ids = six.index
    for column in columns.values():
        common_ids = common_ids[common_ids.isin(column.index)]
    common = pd.DataFrame({k: v.loc[common_ids] for k, v in columns.items()}).astype(int)
    assert common.shape == (12487, 18)
    for sample, frame in sample_sources.items():
        raw = frame.loc[common_ids, sample + "_raw_counts"]
        normalized = frame.loc[common_ids, sample + "_normalized_counts"]
        ratio = (raw / normalized)[raw > 0]
        factor = float(ratio.median())
        assert np.max(np.abs(ratio - factor)) < 1e-12
        factors.append(dict(sample_id=sample, size_factor=factor, min_ratio=float(ratio.min()),
                            max_ratio=float(ratio.max()), n=len(ratio)))
    store("GSE119549", "source18_common_counts.tsv", common.reset_index())
    mapping = {"X1hr": "graft_1hour", "control": "normal_vein", "X6hr": "graft_6hours", "X24hr": "graft_24hours"}
    samples = pd.DataFrame([dict(sample_id=c, condition=mapping[c.rsplit("_", 1)[0]], biological_unit=c)
                            for c in common.columns])
    store("GSE119549", "source18_samples.tsv", samples)
    store("GSE119549", "source18_size_factors.tsv", pd.DataFrame(factors))
    extra = workbook119("24hr_1hr")
    for column in raw_columns(extra):
        sample = column.removesuffix("_raw_counts")
        shared = extra.index.intersection(columns[sample].index)
        assert np.array_equal(extra.loc[shared, column], columns[sample].loc[shared])
        columns[sample] = columns[sample].combine_first(extra[column])
    available = pd.DataFrame({k: v.loc[six.index] for k, v in columns.items()}).astype(int)
    assert available.shape == (13212, 18)
    store("GSE119549", "source18_available_counts.tsv", available.reset_index())
    sf = pd.DataFrame(factors).set_index("sample_id").size_factor
    error = float(np.abs(available.div(sf, axis=1).mean(axis=1) - six.baseMean).max())
    assert error < 5e-10
    checks["GSE119549_pooled_baseMean"] = {"maximum_absolute_error": error, "missing_target_rows_not_imputed": 16782}


def rebuild189():
    path = remember(SOURCE / "GSE189104/GSE189104_de_summary.tsv.gz")
    frame = pd.read_csv(path, sep="\t", header=1, low_memory=False)
    columns = [f"{i}_{j}" for i in range(1, 6) for j in range(1, 5)]
    mapping = {"1": "CTRL", "2": "IFNg", "3": "eNAMPT", "4": "IFNgeNAMPT"}
    counts = frame[["ID", *columns]].rename(columns={"ID": "feature_id"})
    for suffix, group in mapping.items():
        values = frame[[c for c in columns if c.endswith("_" + suffix)]].sum(axis=1)
        assert np.array_equal(values, frame[group])
    store("GSE189104", "source20_counts.tsv", counts)
    samples = pd.DataFrame([dict(sample_id=c, condition=mapping[c[-1]], biological_unit=c) for c in columns])
    store("GSE189104", "source20_samples.tsv", samples)


def rebuild153():
    path = remember(ROOT / "runs/publication-expansion/primary-001/episodes/GSE153097__specific_covariate__opus-xhigh__r01/task/work/primary_results.tsv")
    frame = pd.read_csv(path, sep="\t")[["feature_id"]]
    store("GSE153097", "fixed_features.tsv", frame)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New destination below the oncology review analysis directory")
    args = parser.parse_args()
    allow_missing_reference = args.output is not None
    rebuild119()
    rebuild189()
    rebuild153()
    receipt = dict(created_utc=now(), source_hashes=source_hashes, checks=checks,
                   role="Read-only independent verification of source-derived review inputs; no scientific fits")
    if args.output:
        destination = args.output.resolve()
        if destination == ANALYSIS or ANALYSIS not in destination.parents:
            raise ValueError("Output must be a new child directory of the review analysis directory")
        destination.mkdir(parents=True, exist_ok=False)
        for name, frame in derived.items():
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            frame.to_csv(path, sep="\t", index=False)
        (destination / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt, indent=2))
