#!/usr/bin/env bash
# Requires the source/frozen-input caches and runtime images recorded in the dossier.
# In a clean checkout, creates all fits. Existing completed DESeq2 folders are reused.
set -euo pipefail
TASK_ROOT=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)
cd "$TASK_ROOT"
PY=analysis/reanalysis/GSE194273/.venv/bin/python
"$PY" analysis/reanalysis/GSE194273/prepare.py
mkdir -p results/manuscript_reanalysis/GSE194273
mounts=(--rm --network none --read-only --tmpfs /tmp:rw,size=512m -v "$TASK_ROOT:/work:ro" -v "$TASK_ROOT/results/manuscript_reanalysis/GSE194273:/work/results/manuscript_reanalysis/GSE194273:rw")
base=sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc
current=sha256:f70202dc51fa515ef0576e0e5fb3bc073c3ac663cb57f4f78ccd73e5f52b5806
legacy=sha256:a63672cf848e3c42432790d36fe6c29acfb4c0d291eafccc859b31b7390a897d
docker run "${mounts[@]}" "$base" Rscript /work/analysis/reanalysis/GSE194273/fit_deseq2.R > results/manuscript_reanalysis/GSE194273/run_deseq2.log 2>&1
docker run "${mounts[@]}" "$current" Rscript /work/analysis/reanalysis/GSE194273/fit_edger.R current > results/manuscript_reanalysis/GSE194273/run_edger_current.log 2>&1
docker run "${mounts[@]}" "$legacy" Rscript -e '.libPaths(c("/opt/historical/edgeR-3.34.0","/opt/historical/limma-3.50.3",.libPaths()));source("/work/analysis/reanalysis/GSE194273/fit_edger.R")' edgeR334 > results/manuscript_reanalysis/GSE194273/run_edger334.log 2>&1
for target in author_analytical_current author_analytical_edgeR334; do
 mkdir -p "results/manuscript_reanalysis/GSE194273/$target"
 cp data/manuscript_reanalysis/GSE194273/EW210520_annt_donor.tsv "results/manuscript_reanalysis/GSE194273/$target/EW210520_annt_donor.tsv"
done
docker run "${mounts[@]}" -w /work/results/manuscript_reanalysis/GSE194273/author_analytical_current "$current" Rscript /work/analysis/reanalysis/GSE194273/author_current_compatibility.R > results/manuscript_reanalysis/GSE194273/run_author_current_compatibility.log 2>&1
docker run "${mounts[@]}" -w /work/results/manuscript_reanalysis/GSE194273/author_analytical_edgeR334 "$legacy" Rscript -e '.libPaths(c("/opt/historical/edgeR-3.34.0","/opt/historical/limma-3.50.3",.libPaths()));source("/work/analysis/reanalysis/GSE194273/author_analytical_block.R")' > results/manuscript_reanalysis/GSE194273/run_author_edgeR334.log 2>&1
"$PY" analysis/reanalysis/GSE194273/summarize.py > results/manuscript_reanalysis/GSE194273/run_summary.log 2>&1

"$PY" analysis/reanalysis/GSE194273/validate.py --study GSE194273 > results/manuscript_reanalysis/GSE194273/run_validation.log 2>&1
