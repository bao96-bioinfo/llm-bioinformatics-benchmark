# Running the GSE194273 prompt experiment

The approved first pass contains 264 independent analyses: 22 conditions, two request styles, six model/settings combinations and one repeat. Twelve short opening conversations are generated separately and then reused as specified. The original 780 analyses stay unchanged.

The approved design is in [the specification](../superpowers/specs/2026-11-04-gse194273-prompt-robustness-design.md). Exact wording is in `prompts/robustness/templates.json`; the prepared prompts are also available in Notebook 01. Normal conditions retain original Ensembl IDs. Hidden conditions remove both identifiers and names. Shuffled conditions move complete ID/name pairs while retaining each measurement row privately for evaluation.

Run commands from the `ai4de` directory. The prepared release is immutable. Its repeat schedule is separate, so later repeats can be appended without modifying it.

```sh
.venv/bin/python scripts/run_robustness_evaluation.py inspect \
  --release data/robustness/release-001 \
  --schedule data/robustness/schedules/repeat-01.json

.venv/bin/python scripts/run_robustness_evaluation.py status \
  --release data/robustness/release-001 \
  --schedule data/robustness/schedules/repeat-01.json \
  --output runs/robustness/primary-001
```

Reference qualification executes every distinct transformed numerical input under the specified DESeq2 workflow, including a separately fitted reverse comparison. Engineering qualification tests access to all six settings and genuine opening-history continuation plus arithmetic code execution at each provider's low setting. These are engineering checks, not biological model outcomes.

```sh
.venv/bin/python scripts/run_robustness_evaluation.py qualify \
  --release data/robustness/release-001 --output data/robustness/qualification-002 \
  --stage references --execute
.venv/bin/python scripts/run_robustness_evaluation.py qualify \
  --release data/robustness/release-001 --output data/robustness/qualification-002 \
  --stage engineering --execute
# Seal only after checks and software review have passed.
.venv/bin/python scripts/run_robustness_evaluation.py qualify \
  --release data/robustness/release-001 --output data/robustness/qualification-002 \
  --stage seal --execute
```

The runner claims each immutable schedule for one output directory, acquires a project-wide supervisor lock, checks for surviving workers, validates saved software/runtime hashes and generates all twelve histories before beginning analyses. The twenty-consecutive-failed-readiness ceiling persists across process restarts. Qualification records also bind the exact release, runtime, software and all supporting file hashes. One coordinator can run three independent analyses concurrently. Do not start another launcher while one is active.

```sh
.venv/bin/python scripts/run_robustness_evaluation.py run \
  --release data/robustness/release-001 \
  --schedule data/robustness/schedules/repeat-01.json \
  --seal data/robustness/qualification-002/seal.json \
  --output runs/robustness/primary-001 --workers 3 --execute
```

Each episode keeps the initial messages, immutable numbered model calls, tool receipts, event states, final answer and strict-interface outcome. Format assistance adds only the fixed syntax reminder. It does not reset the 32 accepted-action limit. Up to five format rounds are available; a transport interruption in a reserved round consumes that round. Transport failures have a separate ten-attempt ceiling. An action whose execution cannot be established after a process interruption is held for investigation rather than silently replayed.

To summarize saved outcomes without making model calls:

```sh
.venv/bin/python scripts/run_robustness_evaluation.py summarize \
  --release data/robustness/release-001 \
  --schedule data/robustness/schedules/repeat-01.json \
  --runs runs/robustness/primary-001 \
  --output results/robustness/complete-001
```

Use a new output directory for each assessment snapshot. After evidence review, copy its `assessment.json.gz` to `registry/robustness-assessment-001.json.gz` and rebuild only Notebook 01 with `scripts/build_readable_notebooks.py --only agents`. Full decoded tables are saved in six compressed files beside the assessment. The notebook contains all scheduled cases and explicitly labels missing comparisons; a completed final answer is not automatically a correct analysis.

Future repeats require a separate user decision. To prepare a later block after that decision, use the `schedule` command with the desired repeat index and a new path, such as `repeat-02.json`, then a new run directory. Do not rebuild or overwrite repeat 1. The scientific protocol, mappings and templates stay fixed. The initial notebook does not estimate repeatability from one observation per condition.
