#!/usr/bin/env bash
# Requires cached primary/frozen inputs, all60 saved agents and recorded runtime images.
# Fresh output folders execute all fits; completed fit folders are explicitly reused.
set -euo pipefail
TASK_ROOT=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)
cd "$TASK_ROOT"
PY=analysis/reanalysis/GSE194273/.venv/bin/python
"$PY" analysis/reanalysis/GSE305898/prepare.py
mkdir -p results/manuscript_reanalysis/GSE305898
mounts=(--rm --network none --read-only --tmpfs /tmp:rw,size=512m -v "$TASK_ROOT:/work:ro" -v "$TASK_ROOT/results/manuscript_reanalysis/GSE305898:/work/results/manuscript_reanalysis/GSE305898:rw")
base=sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc
shrinkage=sha256:e9a3b32c1934250e863ce2f38f3dd1abe9dd59387361022ff17d88413879504c
docker run "${mounts[@]}" "$base" Rscript /work/analysis/reanalysis/GSE305898/fit.R > results/manuscript_reanalysis/GSE305898/run_deseq2.log 2>&1
docker run "${mounts[@]}" "$base" Rscript /work/analysis/reanalysis/GSE305898/test_LRT_shrinkage.R > results/manuscript_reanalysis/GSE305898/run_LRT_shrinkage.log 2>&1
docker run "${mounts[@]}" "$shrinkage" Rscript /work/analysis/reanalysis/GSE305898/test_ashr.R > results/manuscript_reanalysis/GSE305898/run_ashr.log 2>&1
docker run "${mounts[@]}" "$base" Rscript /work/analysis/reanalysis/GSE305898/reconstruct_figures.R > results/manuscript_reanalysis/GSE305898/run_figure_reconstruction.log 2>&1
"$PY" analysis/reanalysis/GSE305898/reconstruct_source_basemean.py > results/manuscript_reanalysis/GSE305898/run_baseMean_reconstruction.log 2>&1
"$PY" analysis/reanalysis/GSE305898/compare_agents.py > results/manuscript_reanalysis/GSE305898/run_agent_comparison.log 2>&1
"$PY" analysis/reanalysis/GSE305898/compare_source.py > results/manuscript_reanalysis/GSE305898/run_compare_source.log 2>&1
"$PY" analysis/reanalysis/GSE305898/summarize.py > results/manuscript_reanalysis/GSE305898/run_summary.log 2>&1

"$PY" analysis/reanalysis/GSE194273/validate.py --study GSE305898 > results/manuscript_reanalysis/GSE305898/run_validation.log 2>&1
