# Clean Rerun Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Build an auditable, executable route from newly prepared study packets through six active GPT/Claude configurations to scored episodes and six individually plotted panels, with a readable Jupyter notebook. The user's latest amendment defers Gemini and requires model/provider extensibility.

**Architecture:** A Python package owns protocol validation, scenario construction, the common public-message agent loop, immutable run records, scoring and plotting. R supplies a separately executable DESeq2 reference candidate; an independent analyst must validate it before it becomes a scientific reference. CLI transports run from neutral directories; model-written analysis code runs only inside a restricted, digest-pinned container.

**Tech Stack:** Python 3.12+, standard-library core and `unittest`; NumPy, Matplotlib, Jupyter/nbformat for analysis and presentation; R/Bioconductor DESeq2 for count analysis. Use `uv` to install locally and record exact verified Python dependencies. Use a dedicated branch in the user's explicitly requested `ai4de` directory.

**Spec:** [Clean-rerun design](../specs/2026-10-27-clean-rerun-design.md) and [prompt blueprint](../../research/clean-rerun-prompt-blueprint.md). The user's instruction to proceed authorizes implementation; implement inline without another choice-of-executor round.

**Implementation checkpoint:** all five software tasks below are implemented. The latest suite passes 33 tests, the 540-episode fixture schedule/dry run works, and all 32 notebook code cells execute in a fresh interpreter. The whole-branch review's five important findings were reproduced and fixed in one pass. Scientific execution, independent references, runtime verification and prospective enrollment remain outstanding; see [current readiness](../../research/implementation-status.md). Keep the local `feat/clean-rerun` branch in the requested repository; no merge or publication is part of this checkpoint.

## Global Constraints

- All new work belongs in `ai4de`; the original repository remains read-only.
- Six active configurations: GPT-6.1 Sol and Claude Opus 5.5 at low/medium/xhigh. Gemini through `agy` is deferred. Catalog metadata and registered adapters permit future model additions without rewriting analysis or notebook panels.
- Six modules and 18 core conditions; five initial repetitions; 540 episodes per fully eligible dataset. Applicability is determined before model outputs.
- Historical situations inform design only. No historical model output, score or fitted reference is imported into new scientific results.
- A is count-to-report execution; B–F are evidence audits. They have different scoring contracts.
- Preserve original prompts, raw public outputs, errors, action traces and artifact hashes. No hidden-score retry selection, automatic model substitution or implicit paid calls from the notebook.
- Synthetic fixtures are software tests only. No fixture-derived accuracy chart is exported as a research result.
- Missing model access, isolated execution, references or human adjudication remains explicitly pending. Do not manufacture signoffs or call software verification independent scientific validation.

## Review Focus

- A provider can return exit zero with an error, another model, or native tool use: reject the turn and preserve its original response (Task 3).
- A task path can escape through `..` or a symlink: deny access before reading/writing/executing (Task 3).
- Missing evidence does not always imply an undetermined decision; raw-p bounds and a failing q threshold can decide a claim (Task 2).
- Repetitions and genes are not independent studies; missing scheduled runs must not silently disappear from denominators (Task 4).
- A reference or input can change after scheduling, or an episode can be accidentally rerun: detect tampering and refuse overwrite (Tasks 1 and 3).

## Files and responsibilities

`configs/clean_rerun.json` is the versioned protocol; `prompts/` holds authored instructions; `src/ai4de/protocol.py` validates configurations and schedules; `artifacts.py` handles hashes and exclusive writes; `studies.py` validates packet provenance and reference readiness; `scenarios.py` creates matched task files and hidden expected claims; `statistics.py` handles BH and evidence bounds; `transports.py` handles CLI commands and response decoding; `tools.py` exposes bounded file access and isolated code execution; `runner.py` records the public-message loop; `scoring.py` separates objective checks from pending human review; `analysis.py` aggregates study-level results; `plotting.py` exports the six panels; `cli.py` exposes explicit preparation/preflight/run/score/plot commands. `scripts/` supplies short entry points and an R reference candidate. `notebooks/clean_rerun.ipynb` walks through these functions and their artifacts. `registry/` records studies and plans; `docs/research/` records the analyst handoff and current readiness.

### Task 1: Protocol, provenance and scheduling

**Files:** `pyproject.toml`, `.gitignore`, `configs/clean_rerun.json`, `src/ai4de/{__init__,protocol,artifacts,studies}.py`, `tests/test_protocol.py`.

**Interfaces:** `load_protocol(path) -> dict`; `build_schedule(protocol, studies, seed) -> list[dict]`; `sha256_file(path) -> str`; `write_new_json(path, value) -> None`; `validate_packet(path, require_review=True) -> dict`.

- [x] Write tests that catch duplicate configuration IDs, undeclared efforts, changed input hashes, overwriting run artifacts, and inapplicable conditions entering a schedule. A single fully eligible study must yield 540 unique episodes and stable matched repetition blocks. Verify an added declared model reaches scheduling, summaries and plots without rewriting them.
- [x] Run `PYTHONPATH=src python3 -m unittest discover -s tests -v`; confirm failures identify missing behavior.
- [x] Implement the protocol, content-addressed identities and exclusive artifact writes. Keep reference approval explicit, with named reviewer, date and reviewed hash; reject self-declared empty approval.
- [x] Install notebook dependencies in `.venv` without modifying global Python and record their exact versions. Verify the complete test suite and commit. Execution amendment: universal offline lock resolution was unavailable; `requirements-verified.txt` records the tested macOS/Python 3.12 environment, not a universal lock.

### Task 2: Fresh reference preparation, scenarios and statistical answers

**Files:** `scripts/reference_deseq2.R`, `scripts/fetch_wenric.py`, `prompts/{common,modules,output_contract}.json`, `src/ai4de/{statistics,scenarios}.py`, `tests/test_scenarios.py`, `registry/studies.json`, `docs/research/independent-analyst-handoff.md`.

**Interfaces:** `bh_adjust(pvalues) -> list[float]`; `bh_bounds(observed_pvalues, total_count) -> list[tuple[float,float]]`; `evidence_decision(effect, q) -> str`; `build_cases(packet, destination, protocol) -> list[dict]`. Each case exposes `input/`, an authored prompt and a hidden reference outside permitted files. Study packet fields and hash validation are supplied by Task 1.

- [x] Write hand-calculated BH/bounds tests, including ties, missing effects with q=0.2, q=0.05, and zero p values. Test matched conditions preserve unaffected bytes, C changes only display labels, F irrecoverable files contain no effects, and E names a hypothetical family and an exercise-specific q column.
- [x] Run the scenario tests and inspect their expected failures.
- [x] Implement all 18 conditions from the prompt blueprint. Use a deterministic selection rule before model outputs; record inapplicability when the necessary gene categories are absent. Keep codebook identities sourced and the E panel premise explicitly hypothetical.
- [x] Author a fresh R candidate workflow with strict integer-count checks, exact sample alignment, explicit contrast, estimability check, the agreed filter, DESeq2 settings and session/package recording. Pin DESeq2 1.50.2 with Bioconductor 3.22 as a proposed reproducible reference environment; require verification before fitting. Do not call its output independently validated until reviewed.
- [x] Acquire Wenric raw public counts and sample metadata with URL/time/hash provenance if accessible. Prepare an analyst handoff documenting unresolved design/annotation choices and required signoff; leave unreviewed packets ineligible for scientific evaluation.
- [x] Run the complete tests and commit.

### Task 3: CLI access, shared agent loop and isolated tools

**Files:** `src/ai4de/{providers,transports,tools,runner,cli}.py`, `scripts/ai4de.py`, `tests/test_execution.py`, `tests/test_review_regressions.py`, `configs/runtime.example.json`, `docs/research/running-the-rerun.md`, `docs/research/adding-models.md`.

**Interfaces:** `build_command(config, cwd, timeout) -> list[str]`; `parse_response(provider, stdout, stderr, returncode, requested) -> dict`; `preflight(protocol, destination, execute=False) -> dict`; `run_episode(episode, case_path, output_root, runtime) -> dict`; `TaskTools(input_dir, work_dir, runtime).dispatch(action) -> dict`.

- [x] Write tests for provider error envelopes, nonmatching returned models, agy native-tool events, unknown response shapes, invalid JSON actions, timeouts, traversal/symlinks, duplicate run IDs and post-schedule hash changes. Use subprocess fixtures only at the external CLI boundary; never treat their outputs as scientific model results.
- [x] Run the tests and inspect failures.
- [x] Implement neutral CLI working directories, explicit model/effort flags, local parsing without hidden provider repair, a bounded public-message transcript and raw per-turn archives. `agy` uses a response-only agent with empty native tool declarations, verified from returned telemetry; unavailable telemetry fails the controlled-interface preflight.
- [x] Implement identical list/read/write/run/finish contracts. Only digest-pinned, network-disabled containers may execute model-written code; no host-shell fallback. Capture timeout/return-code/output artifacts and preserve failed initial attempts.
- [x] Provide `preflight` as a read-only default and `--execute` for tiny live transport checks. Fresh scientific runs require both reviewed packets and successful matching preflight records. Record infrastructure problems separately from scheduled scientific attempts.
- [x] Run access checks here; document actual failures. Provide the same commands for the user's authenticated terminal without requesting credentials. Run complete tests and commit.

### Task 4: Scoring, study-level summaries and figures

**Files:** `src/ai4de/{scoring,analysis,plotting}.py`, `tests/test_analysis.py`, `docs/research/scoring-rubric.md`.

**Interfaces:** `score_episode(run_path, case_path) -> dict`; `summarize(schedule, scores) -> dict`; `plot_panel(module, summary, output_dir) -> list[Path]`; `plot_overview(summary, output_dir) -> list[Path]`.

- [x] Write tests showing operational failures stay in denominators, unscheduled/mismatched runs are rejected, repeats aggregate within study first, challenge effects pair by study/config/repetition, and insufficient study counts never produce a population confidence interval. Test fabricated values and unsupported source paths fail objective scoring, while absent human review remains pending.
- [x] Run these tests and inspect failures.
- [x] Implement deterministic claim checks and conservative statuses: objective component scores, pending qualitative/code review, and fully adjudicated reliability are distinct. A checks executed artifacts and report fidelity, not only a self-reported design. Define the external human rubric and review file format.
- [x] Implement equal-study/domain summaries, paired effects and study-level bootstrap intervals where sufficient independent studies exist. Derive model colors and effort labels from frozen schedule metadata (currently two model colors and six rows), with study dots and clear denominators. Six panels each show one module; export individual PDF/SVG/PNG plus a composed figure. With no empirical scores, report “not run” and export no empirical performance figure.
- [x] Run the complete tests and commit.

### Task 5: Notebook, integration verification and handoff

**Files:** `notebooks/clean_rerun.ipynb`, `scripts/build_notebook.py`, `scripts/check_notebook.py`, `README.md`, `docs/research/implementation-status.md`.

**Interfaces:** Notebook imports the preceding public functions. Each module has a prompt view, raw-output selector, scoring view and its own plotting cell. Default execution performs no paid calls.

- [x] Build the notebook with explicit pending-state displays for missing studies/references/runs. Show exact authored prompts, CLI command construction, provenance, public traces, scorer source, aggregation and six dedicated plotting cells.
- [x] Execute all notebook code cells in a clean process. Use a Jupyter kernel when this host permits it; if listener restrictions prevent that, execute the same cells sequentially in a fresh interpreter and report that narrower validation honestly.
- [x] Run the full suite, CLI help and schedule dry run. Inspect generated non-empirical workflow/status visuals and the notebook structure. Record access/analyst/container blockers, with exact next commands and no invented outputs.
- [x] Obtain a fresh whole-branch code review, fix important findings with regression tests, and commit verified changes. Update the plan checkboxes and implementation status; leave scientific execution explicitly outstanding until prerequisites are met.

## Execution boundary

Completing this implementation is not completing the experiment. Scientific execution requires working authenticated CLIs, verified tool isolation, the pinned analysis runtime, qualified reference approval and newly enrolled studies. The implementation must allow those steps to resume without rebuilding the repository or importing old exploratory outputs. The later expert-supervision experiment and confirmatory study-size calibration remain subsequent research phases.
