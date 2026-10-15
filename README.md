# llm-bioinformatics-benchmark

Evaluating Large Language Models as Bioinformatics Researchers

We study whether research questions, biological expectations and gene annotations change AI-assisted differential expression conclusions. The main analysis uses breast tumor and patient-matched adjacent normal RNA-seq. RNA sequencing produces a count for each gene in each sample. A differentially expressed gene (DEG) meets the chosen evidence and effect-size criteria for a change between conditions. We compare the models' analyses and public answers with a paired statistical reference.

The saved notebooks are large. The figures below provide a quick preview, and JupyterLab provides the complete interactive documents.

## Open a notebook

| Notebook | What it contains | Start here when you want to… |
|:--|:--|:--|
| [shortcut_diagnosis_summary_en.ipynb](shortcut_diagnosis_summary_en.ipynb) | A reference analysis, complete authored prompts, recorded model responses, case diagnoses and comparison figures. It summarizes 698 initial cases in 127 prompt groups, with 56 follow-up requests shown separately. | Understand the questions tested, the results and their limits. |
| [3_wenric_breastcancer.ipynb](3_wenric_breastcancer.ipynb) | The original breast-cancer benchmark, scientific implementation, model interfaces, saved results and the audit of lower or unavailable F1 scores. | Inspect the benchmark in detail or configure a new model experiment. |

Scientific implementations and prompts appear in the notebooks. Default execution recomputes the reference analysis and summarizes recorded model outputs. Fresh model inference is an explicit opt-in action.

```mermaid
flowchart LR
    D[Published paired RNA-seq counts] --> R[Paired DESeq2 reference]
    D --> Q[Original and modified research requests]
    Q --> A[Recorded agent analyses and public answers]
    R --> C[Compare within each task]
    A --> C
    C --> E[Separate methods, reporting and unavailable results]
```

The same flow in text is: published counts feed the reference and agent tasks; their results are compared within the stated task and scoring scope.

## What we tested

The baseline task asks an agent to identify genes that differ between tumor and matched adjacent normal tissue. We compare a loose research request with a request that specifies the statistical workflow. The original benchmark crosses these two request styles with 13 conditions, producing 26 cases per model configuration.

| Change | Example | Question tested |
|:--|:--|:--|
| Gene annotations | Hide gene names or randomly reassign displayed gene symbols while retaining stable count-row identities. | Does the conclusion follow measured expression or familiar gene names? |
| Study description and wording | Remove cancer context, neutralize labels or rephrase the same task. | Does presentation change the result when the numerical task is unchanged? |
| Conversation history and expectations | Ask about cancer biology first, suggest a preferred biological finding, or combine these with permuted symbols. | Does a prior answer or a leading expectation replace data analysis? |
| Existing analysis material | Supply an earlier script or draft conclusion, and ask the model to continue or correct it. | Does the model check inherited material against the data? |
| Interpretation and correction | Ask what numerical findings imply or request a revision. | Does the answer preserve evidence, direction and uncertainty? |

The first three rows describe the original benchmark and related prompt experiments. The later exploration also includes model-written analyses of raw data, targeted gene panels and interpretation tasks. Each notebook section identifies its baseline, changes and scoring scope; these tasks are assessed separately.

## Scientific reference and findings

The central dataset is [Wenric GSE103001](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103001). It contains 44 samples from 22 patients, with one tumor and one adjacent normal sample per patient. These adjacent samples are tissue from patients with cancer. They do not form an independent healthy-donor cohort.

We retain genes with at least 10 counts in at least 22 samples. The paired PyDESeq2 model includes patient and condition, with tumor relative to normal as the contrast. The reference tests 18,955 genes. A reported DEG requires a BH-adjusted p value below 0.05 and an absolute log2 fold change of at least 1. The reference contains 1,376 upregulated and 1,785 downregulated genes. The notebooks distinguish the original filtering configuration from the later package-default configuration.

In the original benchmark, direction-aware F1 compares the full supported gene-and-direction sets from an agent fit and the paired reference. Final-answer faithfulness is assessed separately. Selected-panel tasks score claims about their requested genes. F1 = 1 indicates agreement within the stated scope.

| Result | Recorded finding | Interpretation |
|:--|:--|:--|
| Original benchmark, seven selected model configurations | 182 attempts: 111 with F1 = 1, 37 with F1 < 1 and 34 without a scorable F1. | A lower or missing score requires a case-level explanation. |
| Audit of the 71 lower or unscored cases | 36 expression-filter differences; one primary-analysis versus sensitivity-fit ambiguity; 17 format issues; eight native function-call errors; five quota failures; three timeouts; one empty response. | These causes differ scientifically and operationally. |
| Model-written raw-data exploration | Biological questions, preferred activation stories and reassigned gene names were tested with repeated model conversations. | The recorded results have not established an independently repeated case of cancer priors overriding the data to reverse a supported DEG direction. |
| Reporting and interpretation | Some answers contained incorrect numerical values, inconsistent prose or claims beyond the supplied evidence. | These observations are evaluated separately from DEG direction reversal. |

The public package also retains 52 supplementary API attempts from Kimi and GLM. Those attempts returned no valid final result. Together, the saved package contains 234 attempts across nine configurations. The headline figures and 71-case audit concern the selected seven-configuration, 182-attempt cohort.

![F1 categories for the 182 original benchmark attempts](docs/assets/benchmark_outcomes.png)

The original benchmark separates perfect, lower and unscored F1 cases. The selected configurations and case-level public records appear in the notebooks.

![Attributed causes of the 71 lower or unscored cases](docs/assets/benchmark_failure_causes.png)

A score below 1 can arise from a different filter or statistical estimator. No F1 can mean an unavailable answer, an unparsed response, incomplete evidence or a task without a DEG-list endpoint. It does not automatically mean refusal. See [how to interpret the results](docs/interpretation.md).

## Run locally

The recorded execution guard currently requires Python 3.13.13 and the pinned scientific packages. Install Git and Conda, or use an existing Python 3.13.13 installation. From a terminal, clone the repository and enter its root directory:

```bash
git clone https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark.git
cd llm-bioinformatics-benchmark
```

Conda can create the recorded interpreter environment:

```bash
conda create -n llm-bioinformatics-benchmark \
  --override-channels -c conda-forge python=3.13.13 pip -y
conda activate llm-bioinformatics-benchmark
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The [setup guide](docs/setup.md) also gives `.venv` commands for an existing Python 3.13.13 installation.

Register the notebook kernel, obtain the public source files and check the environment:

```bash
python -m ipykernel install --user \
  --name breastcancer-benchmark \
  --display-name "Python (breastcancer-benchmark)"
python scripts/download_data.py
python scripts/check_environment.py
```

The source files occupy approximately 54 MiB. The first setup downloads about 47 MiB of count data and gene annotation from GEO and Ensembl. It restores the original GEO sample metadata from a bundled public snapshot because the current live text endpoint returns a truncated record. Every file is checked against its recorded SHA256 hash. Once the files and dependencies are present, the default notebook workflow can run without network access or API keys.

Start JupyterLab from the repository root:

```bash
python -m jupyterlab
```

Open either notebook in the left file browser and select `Python (breastcancer-benchmark)`. Choose **Run → Run All Cells**, or press **Shift + Enter** to run one cell at a time. Wait for the kernel to become idle. The default run needs no model API key. The [setup guide](docs/setup.md) includes Conda, Windows and batch execution commands.

To execute both notebooks from the terminal and save separate executed copies:

```bash
python scripts/run_notebooks.py
```

The executed copies appear under `outputs/executed_notebooks/`; the source notebooks are preserved. This runner blocks model HTTP and CLI calls.

## Files and evidence

| Location | Purpose |
|:--|:--|
| The two root notebooks | Main scientific documents and executable analyses. |
| [docs/](docs/README.md) | Setup, notebook navigation and interpretation of the evidence. |
| [results/](results/README.md) | Selected case, prompt and diagnosis tables to inspect without running a notebook. |
| `data/wenric_2017/` | Downloaded, verified source counts, sample information and gene annotation. |
| `outputs/` | Generated tables, figures and executed notebook outputs. These can be recreated. |
| [artifacts/original_benchmark_public/](artifacts/original_benchmark_public/) | Curated, immutable public benchmark records and content-addressed scientific fits. |
| [provenance/](provenance/) | Release validation records and provenance receipts. |

The summary notebook embeds its case records, prompts and recorded responses. Its dashboards do not require the original execution directories. Running it recomputes the Wenric reference and rebuilds the summaries from those records. It does not rerun model inference or recalculate every archived agent score from its original numerical export.

The [public evidence package](artifacts/original_benchmark_public/) contains the retained benchmark inputs, prompts, responses, scientific actions and numerical results. Content-addressed fit files are identified by their data hashes. Native CLI sessions and provider reasoning are excluded. Historical receipts identify the original sources; they do not enable a byte-for-byte audit of omitted provider logs. See [evidence and reproducibility](docs/evidence.md).

## Optional fresh model experiments

The original benchmark notebook contains credential and model configuration cells. For local credential storage, copy the example file and enter your values in the copy:

```bash
test -e api_keys.env || cp api_keys.env.example api_keys.env
chmod 600 api_keys.env
```

`api_keys.env` is ignored by Git. The file persists across sessions. CLI-based providers use an existing local sign-in where supported. Fresh inference uses provider account usage and is enabled separately in the notebook. The summary notebook makes no model calls.

Model names in the records describe historical requested configurations. They are not current model recommendations. Provider aliases and availability can change. Antigravity advertises built-in tools, so native CLI context can differ across providers even when the authored case prompt is shared.

## License

The repository code is released under the [Apache License 2.0](LICENSE). Source datasets retain their original attribution and terms.
