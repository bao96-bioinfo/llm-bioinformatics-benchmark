#!/bin/sh
# Run only the verbatim numerical author block; dependency installs and final volcano excluded.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/../../.." && pwd)
IMAGE=${1:-sha256:f70202dc51fa515ef0576e0e5fb3bc073c3ac663cb57f4f78ccd73e5f52b5806}
docker run --rm --network none --read-only --tmpfs /tmp:rw,size=512m \
 -v "$ROOT:/work:ro" \
 -v "$ROOT/results/manuscript_reanalysis/GSE194273:/work/results/manuscript_reanalysis/GSE194273:rw" \
 -w /work/results/manuscript_reanalysis/GSE194273/author_analytical_current \
 "$IMAGE" Rscript /work/analysis/reanalysis/GSE194273/author_current_compatibility.R
