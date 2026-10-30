#!/usr/bin/env bash
# Requires cached primary/frozen inputs, all60 saved agents and the pinned runtime image.
# Fresh output folders execute all fits; completed fit folders are explicitly reused.
set -euo pipefail
TASK_ROOT=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)
cd "$TASK_ROOT"
PY=analysis/reanalysis/GSE194273/.venv/bin/python
"$PY" analysis/reanalysis/GSE240483/prepare.py
mkdir -p results/manuscript_reanalysis/GSE240483
docker run --rm --network none --read-only --tmpfs /tmp:rw,size=512m -v "$TASK_ROOT:/work:ro" -v "$TASK_ROOT/results/manuscript_reanalysis/GSE240483:/work/results/manuscript_reanalysis/GSE240483:rw" sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc Rscript /work/analysis/reanalysis/GSE240483/fit.R > results/manuscript_reanalysis/GSE240483/run_deseq2.log 2>&1
"$PY" analysis/reanalysis/GSE240483/source_checks.py > results/manuscript_reanalysis/GSE240483/run_source_checks.log 2>&1
"$PY" analysis/reanalysis/GSE240483/compare_agents.py > results/manuscript_reanalysis/GSE240483/run_agent_comparison.log 2>&1
"$PY" analysis/reanalysis/GSE240483/summarize.py > results/manuscript_reanalysis/GSE240483/run_summary.log 2>&1

"$PY" analysis/reanalysis/GSE194273/validate.py --study GSE240483 > results/manuscript_reanalysis/GSE240483/run_validation.log 2>&1
