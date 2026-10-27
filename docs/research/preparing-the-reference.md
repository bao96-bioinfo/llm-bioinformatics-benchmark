# Preparing the analysis runtime and candidate reference

Run from the ai4de directory in the normal terminal. The agent session cannot access Docker's socket; starting Docker Desktop does not remove that session restriction. No login change is needed.

## Runtime

The following build and combined recheck commands have already run. Their output directories are immutable records; select new names for another attempt.

```sh
.venv/bin/python scripts/prepare_runtime.py --execute --output data/runtime/analysis-001
```

Without `--execute`, the command shows the intended platform and base image without building. Execution requires the running Docker engine. It downloads the native architecture's pinned public Bioconductor image, installs the checksum-verified DESeq2 1.50.2 source and its dependencies, and records the final immutable image ID and complete R package inventory. The base image is roughly 1.5 GB compressed; build time depends on download and package compilation. Build logs are under the selected output directory's `logs/`.

The functional probe runs a small, explicitly synthetic DESeq2 test inside the same boundary used by agent code: non-root user, no external network interface, read-only root and inputs, writable work directory and bounded memory/CPU/process count. It checks R/DESeq2/Bioconductor versions and input/root/work access. Synthetic probe output never enters scientific results.

The initial `analysis-001` build succeeded with R 4.5.2 and DESeq2 1.50.2, including its test fit. Its first probe was conservatively rejected because the original check counted every sysfs network entry. Docker exposed additional tunnel entries; the corrected check records flags and routes and requires only loopback to be active, with no active non-loopback routes. The original failed record remains preserved.

To verify that existing image and prepare the candidate in one command:

```sh
.venv/bin/python scripts/prepare_wenric_reference.py --runtime data/runtime/analysis-002/runtime.json --verify-runtime-from data/runtime/analysis-001 --output data/references/GSE103001-candidate-001 --execute
```

This reused the image without reinstalling packages. The corrected probe passed, and the candidate's reference/starter fits and consistency checks passed. `--reuse-build` is also available on `prepare_runtime.py` for a separate verification-only run.

Only a successful build and probe create `runtime.json`. Failed stages retain logs and `status.json`, and a later attempt must use a new output directory. The final image ID pins the installed environment; a later rebuild may resolve different dependency versions and must be treated as a new environment. GPT/Claude interface review is a separate requirement, preserved as pending.

Source versions and architecture-specific image digests are in `runtime/versions.json`. The upstream [Bioconductor container documentation](https://bioconductor.org/help/docker/) describes the base image, and the [archived DESeq2 package page](https://bioconductor.org/packages/3.22/bioc/html/DESeq2.html) identifies the requested R/package release. The Docker build context contains only runtime scripts and the package source, never benchmark inputs or hidden references.

## Reference review boundary

The fresh GEO counts remain unchanged in `data/studies/GSE103001/`. The candidate cohort contains the deposited 22 paired patients; the paper reports 23 enrolled and one excluded. The analyst must still verify sample identities and design decisions. An exact-ID Ensembl release-75 codebook is prepared separately, with unmatched IDs and missing names reported explicitly.

Fresh reference and standalone starter outputs must agree computationally, and additional checks must pass before packaging. Even then, `review.status` remains `pending`. A qualified independent analyst reviews the source/data/design and final packet hashes before any scientific model evaluation.

To produce an additional candidate from the verified runtime, use a new output directory:

```sh
.venv/bin/python scripts/prepare_wenric_reference.py --runtime data/runtime/analysis-002/runtime.json --output data/references/GSE103001-candidate-002 --execute
```

This makes two fresh fits from the same copied counts (reference and standalone starter), compares their full result tables, checks BH adjustment within the retained testing family and verifies sign reversal with invariant p values. It also checks sample order, pairs and filtering. Every container action and its stdout/stderr are retained. Trusted candidate fitting permits up to one hour per action; scored agent actions retain their separate 600-second limit.

Success produces `packet/packet.json` with `review.status: pending` and `review-cases/` for analyst inspection. Preview cases cannot be executed or included in scientific summaries. The [source reconciliation note](wenric-reference-review.md) identifies what has been established and what remains for independent judgment. A failed fit or comparison leaves a failed status and preserved logs, never an approved packet.
