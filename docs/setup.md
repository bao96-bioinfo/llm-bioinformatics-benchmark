# Setup and execution

## Prerequisites

Install Git and Python 3.13.13. The recorded execution guard currently requires that patch version and the pinned scientific packages. The Conda recipe below provides the recorded interpreter. The reference analysis runs on a CPU with PyDESeq2, the Python implementation of the DESeq2 workflow. R and a GPU are not required.

Use a terminal for the commands below. Keep the working directory at the repository root, where the two notebooks and `requirements.txt` are located. The notebooks resolve `data/` and `outputs/` relative to that directory.

## Obtain the repository

Clone the repository and enter its directory:

```bash
git clone https://github.com/bao96-bioinfo/llm-bioinformatics-benchmark.git
cd llm-bioinformatics-benchmark
```

If you already have a checkout, open a terminal in that checkout and continue with the environment setup.

## Python environment on macOS or Linux

If `python3.13 --version` reports Python 3.13.13, create an isolated environment with that interpreter:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Check which interpreter is active:

```bash
python --version
python -c "import sys; print(sys.executable)"
```

The executable should belong to `.venv`. `requirements.txt` supplies the notebook dependencies. For the recorded package versions, install the lock file in the chosen environment:

```bash
python -m pip install -r requirements-lock.txt
```

## Conda with the recorded Python version

Conda is the recommended setup when the recorded interpreter is not already installed. Create the environment with Python 3.13.13 and install the pinned dependencies:

```bash
conda create -n llm-bioinformatics-benchmark \
  --override-channels -c conda-forge python=3.13.13 pip -y
conda activate llm-bioinformatics-benchmark
python -m pip install --upgrade pip
python -m pip install -r requirements-lock.txt
```

Select one environment for a notebook session. The recorded Python and package versions support numerical reproducibility. A fresh provider response can still differ from an archived model answer.

## Python environment on Windows

With Python 3.13.13 installed, create and activate the environment in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If activation is restricted by local PowerShell settings, use the environment's interpreter directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Use that same interpreter for the subsequent Python commands.

## Register the notebook kernel

With the environment active, register its interpreter:

```bash
python -m ipykernel install --user \
  --name breastcancer-benchmark \
  --display-name "Python (breastcancer-benchmark)"
```

The notebooks use the kernel name `breastcancer-benchmark` in JupyterLab. Registering the new environment under this name replaces any earlier local kernel entry with that name. The batch runner creates a temporary kernel from its active interpreter and does not require this registration.

The equivalent PowerShell command is:

```powershell
python -m ipykernel install --user --name breastcancer-benchmark --display-name "Python (breastcancer-benchmark)"
```

## Download and verify the public data

Run the downloader from the repository root:

```bash
python scripts/download_data.py
```

It prepares three source files under `data/wenric_2017/`, occupying about 54 MiB. The count archive and Ensembl annotation require about 47 MiB of downloads from their official sources. The original GEO sample metadata is restored from the bundled public snapshot at `artifacts/inputs/GSE103001_family.soft.txt.gz`. The current live GEO text endpoint returns a truncated record, so the snapshot preserves the exact sample information used in the reference. Every prepared file must match its recorded SHA256 hash.

For an offline machine, copy these verified files from an existing checkout into the same relative directory before execution:

| File | Contents |
|:--|:--|
| `GSE103001_RAW.tar` | Deposited per-sample integer counts. |
| `GSE103001_family.soft.txt` | GEO sample identities, patient pairing and tissue labels. |
| `Homo_sapiens.GRCh37.75.gtf.gz` | Matching Ensembl gene annotation. |

The notebooks verify the local data hashes. They restore the bundled metadata or download the other public inputs when a required file is absent. Verify existing inputs without fetching data with:

```bash
python scripts/download_data.py --verify-only
```

## Check the environment

After installation and data preparation, run:

```bash
python scripts/check_environment.py
python -m pip check
```

The environment check reports the relevant setup state. A clean dependency check prints `No broken requirements found.` Check the exact historical interpreter and scientific package versions with:

```bash
python scripts/check_environment.py --historical-exact
```

## Open JupyterLab

Start JupyterLab from the repository root:

```bash
python -m jupyterlab
```

Open `shortcut_diagnosis_summary_en.ipynb` for the exploration overview, or `3_wenric_breastcancer.ipynb` for the original benchmark. Choose `Python (breastcancer-benchmark)` in the kernel selector. Run the notebook from top to bottom.

Default execution recomputes the scientific reference and reuses recorded model results. It requires no model API key. The summary also rebuilds the tables and figures from its embedded records.

The local Jupyter URL appears in the terminal if the browser does not open automatically. Keep that terminal running while you use the notebook. Close the server with `Ctrl+C` when you finish.

## Execute the default notebooks as a batch

The repository runner executes the default notebook workflows:

```bash
python scripts/run_notebooks.py
```

The runner uses the active Python environment and creates temporary kernels. It writes executed notebook copies under `outputs/executed_notebooks/` and preserves the source notebooks. Scientific tables and figures are written to the notebooks' directories under `outputs/`.

To execute only the exploration summary:

```bash
python scripts/run_notebooks.py --notebook shortcut_diagnosis_summary_en.ipynb
```

Check notebook syntax and disabled model switches without starting execution:

```bash
python scripts/run_notebooks.py --check-only
```

See all available options with:

```bash
python scripts/run_notebooks.py --help
```

Batch execution requires all model switches to remain disabled and blocks model HTTP and CLI calls. It allows the declared public data downloads. For a later rerun, add `--overwrite` to replace existing executed copies; the source notebooks remain unchanged.

## Reopen a later session

Return to the repository directory, activate the environment and start JupyterLab:

```bash
cd llm-bioinformatics-benchmark
source .venv/bin/activate
python -m jupyterlab
```

For the Conda environment, use:

```bash
cd llm-bioinformatics-benchmark
conda activate llm-bioinformatics-benchmark
python -m jupyterlab
```

Dependencies and downloaded data persist in their respective directories.

## Optional fresh inference

Open the credential and model configuration section in `3_wenric_breastcancer.ipynb`. Create the local key file from the committed template:

```bash
test -e api_keys.env || cp api_keys.env.example api_keys.env
chmod 600 api_keys.env
```

Enter your own values in `api_keys.env` with a text editor. On PowerShell, copy the file with:

```powershell
if (-not (Test-Path "api_keys.env")) { Copy-Item api_keys.env.example api_keys.env }
```

The file is ignored by Git and remains on the local machine. The notebook reads the local credentials when needed. CLI adapters use an existing provider sign-in where supported. The recorded command and requested model setting are part of the notebook evidence.

Fresh inference is enabled separately from loading credentials. Review the chosen cases and model configuration in the notebook, then enable its live-run setting. The summary notebook only analyzes archived results. Current provider access and returned outputs can differ from the historical run.

## Common setup problems

| Symptom | What to check |
|:--|:--|
| `python3.13` is unavailable | Use the Conda recipe for Python 3.13.13 above. |
| A recorded-version assertion fails | Compare the interpreter and scientific packages with the recorded environment. Use Python 3.13.13 and the lock file. |
| `ModuleNotFoundError` | Confirm that installation and the selected notebook kernel use the same environment. |
| `No such kernel: breastcancer-benchmark` | Register the active environment with the kernel command above. |
| The notebook cannot locate `data/` | Start JupyterLab from the repository root. |
| Source checksum mismatch | Compare the file with the recorded source and hash. Preserve the mismatch for review. |
| A live provider is unavailable | Check that provider's configuration or CLI sign-in. Saved-result execution remains a separate workflow. |
