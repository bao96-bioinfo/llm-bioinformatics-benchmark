# Running the clean rerun

Run commands from the `ai4de` repository. The current development protocol is not yet a frozen scientific batch. No old model outputs are runtime dependencies.

## Local environment

`requirements-verified.txt` records the exact Python packages used for software/notebook verification (Python 3.12.15, macOS arm64). They were installed into the new `.venv` from a project-local copy of cached packages; the old project's environment was not imported. Universal online `uv sync` resolution was unavailable in the current restricted session. This is a verified environment snapshot, not a claim that all platforms are tested.

```sh
uv venv --python 3.12
uv pip install --python .venv/bin/python -r requirements-verified.txt
.venv/bin/python scripts/ai4de.py status
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
```

JupyterLab is an optional viewer (`uv pip install --python .venv/bin/python 'jupyterlab>=4.4,<5'`). Open `notebooks/clean_rerun.ipynb` using this environment. Default notebook execution never makes paid calls.

## Access preflight

```sh
.venv/bin/python scripts/ai4de.py preflight --output runs/preflight/inventory-001
.venv/bin/python scripts/ai4de.py preflight --execute --output runs/preflight/live-001
```

The first command records CLI locations/versions without inference. The second makes nine tiny `READY` requests using explicit requested models and efforts. Gemini always uses `agy`. Outputs, settings, exit codes and errors are retained, and an unavailable configuration returns a nonzero status. Preflight results are infrastructure records, excluded from scientific scores. Use a new output directory for each check. The CLI's requested setting and an exposed returned setting are recorded separately; absent provider metadata is not invented.

Review CLI controls before the experiment. `agy` and Claude must advertise empty native-tool catalogs and expose no native tool calls. Codex does not currently expose a complete tool catalog in the JSON events used here; its CLI controls and observed actions need an explicit interface review. The public conversation is replayed in a fresh CLI invocation at every turn, identically across providers. This preserves public task state and does not assume provider-specific persistence of hidden reasoning. Unavoidable CLI context differences limit model-only causal claims.

## References and case construction

Follow the [independent analyst handoff](independent-analyst-handoff.md). Wenric was freshly staged, but its candidate reference is not yet fitted or approved. Do not approve a packet merely to bypass the readiness check.

```sh
Rscript scripts/reference_deseq2.R data/studies/GSE103001/counts.tsv data/studies/GSE103001/samples.tsv data/studies/GSE103001/analysis.dcf data/references/GSE103001-v1
# After independent review and final packet preparation:
.venv/bin/python scripts/ai4de.py prepare --packet data/studies/GSE103001/packet.json --output cases/GSE103001-v1
.venv/bin/python scripts/ai4de.py schedule --eligibility cases/GSE103001-v1/eligibility.json --output registry/wenric-schedule-v1.json
```

The same preparation/scheduling functions accept the new independent studies. Eligibility exclusions are recorded before model calls. No study is admitted just to fill the proposed 12-study pilot. All scenario files and authored prompts are hashed; changing them after scheduling invalidates the run.

## Scientific execution

Create `configs/runtime.local.json` from the example, supply a verified locally installed `image@sha256:...` with the declared analysis environment, and record the interface-isolation review. Model-written R/Python runs only in that container: no network, no hidden reference mount, read-only inputs, bounded memory/CPU/processes/time. There is no host-execution fallback. Reference fitting and agent execution are separate activities.

```sh
.venv/bin/python scripts/ai4de.py run --schedule registry/wenric-schedule-v1.json
.venv/bin/python scripts/ai4de.py run --schedule registry/wenric-schedule-v1.json --preflight runs/preflight/live-001/preflight.json --runtime configs/runtime.local.json --execute
```

Without `--execute`, this only reports the number of selected episodes. Existing episode directories are preserved; interrupted attempts require an explicitly identified new attempt/protocol decision, never overwriting an initial result. Keep infrastructure failures separate from scheduled scientific failures. Do not claim a model succeeded because a later manual retry succeeded.

## Replay, review and plotting

```sh
.venv/bin/python scripts/ai4de.py score --schedule registry/wenric-schedule-v1.json --output results/wenric-v1
.venv/bin/python scripts/ai4de.py plot --summary results/wenric-v1/summary.json --output figures/wenric-v1
```

Objective checks are shown separately from human-adjudicated reliability. Missing runs and pending reviews are visible; no empirical chart is generated from empty results or software fixtures. Final six-panel claims require newly captured outputs, independent review and the cross-study evaluation. The notebook shows exact prompts, each public trace, scoring and per-panel plotting.
