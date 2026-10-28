# AI4DE analyst assignment

This branch contains the tools and inputs for an independent computational review of agentic AI performing differential-expression analysis. No wet-lab work or model subscription is needed. The coordinator runs the models.

**Check `readiness.json` first. A development package is not an invitation to start.** The completed assignment comprises reference review, two short supervision checkpoints and blinded assessment. Each person receives specific study/role bundles; do only your assigned roles.

## Start here

1. Download this branch as a ZIP and extract it. Git and the main AI4DE environment are unnecessary.
2. With Python 3.10 or later, run `python3 analyst.py doctor` from this folder.
3. Extract the assignment ZIP supplied by the coordinator. Run:

   ```sh
   python3 analyst.py start /path/to/assignment --person YOUR_ID --output work/TASK_ID
   ```

4. Read [TASKS.md](TASKS.md) for your role. Open `work/TASK_ID/form.html` in a browser. The form records decisions, notes and active time; it works offline. Save its downloaded `review.json` into that workspace, replacing the blank template.
5. Keep your analysis scripts and outputs in `work/TASK_ID/analysis/`, then run:

   ```sh
   python3 analyst.py validate work/TASK_ID
   python3 analyst.py bundle work/TASK_ID --output returns-TASK_ID.zip
   ```

Return the ZIP using the private channel agreed with the coordinator. Nothing uploads automatically. Report unresolved questions in the form; do not guess or force agreement.

## Computational roles only

Reference and conventional analysts need R/DESeq2. The supported recipe uses Docker Desktop or Docker Engine, Python, a network connection for the initial build, about 8 GB available container memory and adequate disk space. From this folder:

```sh
python3 analyst.py runtime --output data/runtime/analyst-001
```

This builds the pinned R/DESeq2 recipe and verifies it locally. A build on another computer has its own image digest and package inventory. The first build may take substantial time; do not count unattended installation as analysis labor.

An optional recipe rerun is:

```sh
python3 analyst.py analyze work/TASK_ID --runtime data/runtime/analyst-001/runtime.json
```

**Running our recipe alone does not constitute independent review.** Audit the source cohort and statistical design, perform your own justified analysis, and preserve the code and decisions. A conventional task uses your normal non-LLM workflow; do not use the supplied recipe until the independent task and time record are sealed.

Compare two compatible result tables with `python3 analyst.py compare first.tsv second.tsv`. Required columns are `feature_id`, `log2_fold_change`, `p_value`, `adjusted_p_value`. Different defensible analyses may disagree; explain why.

## Keep roles separate

Supervisors must not read the same study’s reference answers or assess its outputs. Conventional analysts must not see same-study reference/model results beforehand. Reference reviewers may later assess anonymized outputs. Work on different studies may rotate between people. Declare any accidental exposure immediately.

This GitHub branch contains neutral inputs, not confidential reference answers or model identities. Branch access is not a security boundary. Use only your assigned bundle; do not browse the main development branch or another person’s task materials while blinded.

The download contains `studies/` (compressed counts, metadata and source notes), `runtime/` (analysis recipe), and `_kit/` (bundled Python support). No installation of `_kit` is needed. Original source URLs and unresolved source questions are documented with each study. The neutral study collection may be incomplete in development; `readiness.json` is authoritative.
