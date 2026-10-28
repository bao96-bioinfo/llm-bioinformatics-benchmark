# Running the clean rerun

Run commands from the `ai4de` repository. The current development protocol is not yet a frozen scientific batch. No old model outputs are runtime dependencies.

This page uses Wenric for concrete command examples. The [coordinator workflow](coordinator-workflow.md) governs the complete 13-study pilot, two-reviewer approvals, supplementary self-review execution and human-supervision assignment.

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

The first command records the active interfaces without inference. The second makes six tiny `READY` requests: GPT-6.1 Sol and Claude Opus 5.5, each at low/medium/xhigh. Gemini is deferred and is never called by these commands. `--provider codex` or `--provider claude` narrows a check to one active provider. Outputs, settings, exit codes and errors are retained, and an unavailable configuration returns a nonzero status. Preflight results are infrastructure records, excluded from scientific scores. Use a new output directory for each check. Requested and returned settings are recorded separately; absent provider metadata is not invented.

The earlier `terminal-check-001` successful GPT/Claude checks used the previous protocol hash. They establish historical access, but must not be edited or presented as a preflight for the revised protocol. Refresh the six checks immediately before the first scientific batch, once its references and runtime are ready.

Review CLI controls before the experiment. Claude must advertise an empty native-tool catalog and expose no native tool calls. Codex does not currently expose a complete tool catalog in the JSON events used here; its CLI controls and observed actions need an explicit interface review. The public conversation is replayed in a fresh invocation at every turn, identically across providers. This preserves public task state and does not assume provider-specific persistence of hidden reasoning. Unavoidable CLI context differences limit model-only causal claims. The retained agy adapter still rejects its observed extra native-tool catalog; deferral does not remove that check.

See [adding models and providers](adding-models.md) for the configuration and adapter contract. New models do not require rewriting the notebook, scheduler or figure panels.

## References and case construction

Follow the [independent analyst handoff](independent-analyst-handoff.md). Wenric's fresh candidate is fitted and computationally checked in `data/references/GSE103001-candidate-001/`; independent approval is pending. Do not approve a packet merely to bypass the readiness check. The [runtime/reference preparation guide](preparing-the-reference.md) records the executed workflow. A new fit always uses a new output directory.

```sh
# Dry-run inspection only; the existing candidate is preserved:
.venv/bin/python scripts/prepare_wenric_reference.py --runtime data/runtime/analysis-002/runtime.json --output data/references/GSE103001-candidate-002
# After independent review creates and approves a new packet version:
.venv/bin/python scripts/ai4de.py prepare --packet data/references/GSE103001-reviewed-v1/packet/packet.json --output cases/GSE103001-v1
.venv/bin/python scripts/ai4de.py schedule --eligibility cases/GSE103001-v1/eligibility.json --output registry/wenric-schedule-v1.json
```

The reviewed path above is a future artifact, not an existing approval. Analyst previews under the candidate's `review-cases/` directory cannot enter scientific execution. Rebuild cases from the approved version. Sixteen Wenric conditions currently qualify; the incomplete-testing-family pair is excluded by the declared mathematical eligibility rule, giving 480 prospective episodes rather than 540.

The same case preparation/scheduling functions accept the new independent studies; the Wenric fitting wrapper itself is study-specific. Eligibility exclusions are recorded before model calls. No study is admitted just to fill the proposed 12-study pilot. All scenario files and authored prompts are hashed; changing them after scheduling invalidates the run. Module A's full reference is copied into each case's hidden `_reference/` directory and included in its hash; it is never mounted as a model input. A changed reference invalidates an episode instead of becoming a model failure.

## Scientific execution

Create `configs/runtime.local.json` from the verified `data/runtime/analysis-002/runtime.json`, preserving the immutable image identity and hashed probe record, and separately record the interface-isolation review. Full local image IDs (`sha256:` plus 64 hexadecimal characters) and repository digests are accepted; mutable tags are rejected. Model-written R/Python runs only in that container: no network, no hidden reference mount, read-only inputs/root filesystem, non-root user and bounded memory/CPU/processes/time. There is no host-execution fallback. Reference fitting and agent execution are separate activities. The container probe does not certify the GPT/Claude CLI context.

```sh
.venv/bin/python scripts/ai4de.py run --schedule registry/wenric-schedule-v1.json
.venv/bin/python scripts/ai4de.py run --schedule registry/wenric-schedule-v1.json --preflight runs/preflight/live-001/preflight.json --runtime configs/runtime.local.json --execute
```

Without `--execute`, this only reports the number of selected episodes. Existing episode directories are preserved; interrupted attempts require an explicitly identified new attempt/protocol decision, never overwriting an initial result. Keep infrastructure failures separate from scheduled scientific failures. Do not claim a model succeeded because a later manual retry succeeded.

The launcher verifies the runtime probe hash, package evidence and image binding before creating an episode or calling a provider. A container launch or cleanup infrastructure error preserves the primary stdout/stderr and separate cleanup diagnostics, stops further model calls in that episode, and leaves its objective/task scores unresolved. Summary records retain the scheduled denominator and infrastructure count while suppressing the final estimate; an operational repair must not silently convert the original attempt into a model failure or success.

## Replay, review and plotting

```sh
.venv/bin/python scripts/ai4de.py score --schedule registry/wenric-schedule-v1.json --output results/wenric-v1
.venv/bin/python scripts/ai4de.py plot --summary results/wenric-v1/summary.json --output figures/wenric-v1
```

Objective checks are shown separately from human-adjudicated reliability. Missing runs and pending reviews are visible; no empirical chart is generated from empty results or software fixtures. Final six-panel claims require newly captured outputs, independent review and the cross-study evaluation. The notebook shows exact prompts, each public trace, scoring and per-panel plotting.
