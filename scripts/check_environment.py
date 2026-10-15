#!/usr/bin/env python3
"""Check notebook dependencies and distinguish execution from historical parity."""

from __future__ import annotations

import argparse
import importlib
from importlib import metadata
import inspect
import json
from pathlib import Path
import platform
import sys


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ("3_wenric_breastcancer.ipynb", "shortcut_diagnosis_summary_en.ipynb")
HISTORICAL_PYTHON = "3.13.13"
HISTORICAL_SCIENTIFIC_VERSIONS = {
    "numpy": "2.5.3",
    "pandas": "2.3.3",
    "scipy": "1.18.1",
    "pydeseq2": "0.5.4",
    "jsonschema": "4.26.0",
    "requests": "2.34.2",
}
PACKAGES = {
    "numpy": "numpy", "pandas": "pandas", "scipy": "scipy",
    "matplotlib": "matplotlib", "pydeseq2": "pydeseq2",
    "scikit-learn": "sklearn", "jsonschema": "jsonschema", "requests": "requests",
    "ipython": "IPython", "nbclient": "nbclient", "nbformat": "nbformat",
    "ipykernel": "ipykernel", "jupyterlab": "jupyterlab",
}


def collect_report(kernel_name: str) -> dict:
    versions = {}
    errors = []
    for distribution, module in PACKAGES.items():
        try:
            importlib.import_module(module)
            versions[distribution] = metadata.version(distribution)
        except (ImportError, OSError, metadata.PackageNotFoundError) as error:
            versions[distribution] = None
            errors.append(f"{distribution}: {type(error).__name__}: {error}")

    api_checks = {}
    if versions["pydeseq2"] is not None:
        try:
            from pydeseq2.dds import DeseqDataSet
            from pydeseq2.ds import DeseqStats
            api_checks["DeseqDataSet accepts design"] = "design" in inspect.signature(DeseqDataSet).parameters
            api_checks["DeseqStats accepts contrast"] = "contrast" in inspect.signature(DeseqStats).parameters
        except (ImportError, OSError) as error:
            errors.append(f"PyDESeq2 API: {type(error).__name__}: {error}")
    mismatches = {
        name: {"expected": expected, "installed": versions.get(name)}
        for name, expected in HISTORICAL_SCIENTIFIC_VERSIONS.items()
        if versions.get(name) != expected
    }
    python_exact = platform.python_version() == HISTORICAL_PYTHON
    files = {name: (ROOT / name).is_file() for name in NOTEBOOKS}
    kernel = {"name": kernel_name, "registered": False, "matches_current_environment": None}
    try:
        from jupyter_client.kernelspec import KernelSpecManager, NoSuchKernel
        try:
            spec = KernelSpecManager().get_kernel_spec(kernel_name)
            executable = spec.argv[0]
            kernel.update({"registered": True, "executable": executable})
            # Compare environment directories, not resolved Python symlinks, which may
            # point to the same base interpreter for two different virtual environments.
            kernel["matches_current_environment"] = (
                Path(executable).is_absolute()
                and Path(executable).parent.resolve() == Path(sys.executable).parent.resolve()
            )
        except NoSuchKernel:
            pass
    except (ImportError, OSError) as error:
        kernel["error"] = f"{type(error).__name__}: {error}"

    execution_ready = (
        sys.version_info >= (3, 11)
        and not errors and all(api_checks.values()) and len(api_checks) == 2
        and all(files.values())
    )
    return {
        "repository_root": str(ROOT),
        "current_directory_is_repository_root": Path.cwd().resolve() == ROOT,
        "python": {"executable": sys.executable, "prefix": sys.prefix,
                   "version": platform.python_version(), "system": platform.system(),
                   "architecture": platform.machine(), "minimum_3_11": sys.version_info >= (3, 11)},
        "notebooks": files, "installed_versions": versions, "api_checks": api_checks,
        "import_errors": errors, "execution_prerequisites_ready": execution_ready,
        "historical_exact_environment": {
            "matches": python_exact and not mismatches,
            "expected_python": HISTORICAL_PYTHON, "python_matches": python_exact,
            "scientific_version_mismatches": mismatches,
            "scope": "Python and six recorded scientific dependency versions; platform and numerical results are not validated by this check.",
        },
        "jupyterlab_kernel": kernel,
        "runner_kernel": "The default runner starts a temporary kernel with this Python executable; no kernel registration is required.",
        "interpretation": "Imports and API checks assess execution prerequisites. They do not establish identical DEG estimates or agreement with archived results.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-exact", action="store_true", help="Also require Python 3.13.13 and all six recorded scientific dependency versions.")
    parser.add_argument("--kernel", default="breastcancer-benchmark", help="Registered JupyterLab kernel to inspect (not required by the offline runner).")
    parser.add_argument("--json", action="store_true", help="Write the report as JSON.")
    args = parser.parse_args(argv)
    report = collect_report(args.kernel)
    ready = report["execution_prerequisites_ready"]
    exact = report["historical_exact_environment"]["matches"]
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Repository: {ROOT}")
        print(f"Python: {report['python']['version']} ({report['python']['architecture']})")
        print(f"Interpreter: {sys.executable}")
        print(f"Execution prerequisites: {'PASS' if ready else 'FAIL'}")
        print(f"Historical version parity: {'PASS' if exact else 'DIFFERENT'}")
        for name, version in report["installed_versions"].items():
            print(f"  {name}: {version or 'MISSING'}")
        for name, present in report["notebooks"].items():
            if not present:
                print(f"MISSING notebook: {name}")
        for error in report["import_errors"]:
            print(f"IMPORT ERROR: {error}")
        if not exact:
            print("The archived version guard may require historical parity. A compatible environment must still be checked against the reference results.")
        kernel = report["jupyterlab_kernel"]
        if kernel["registered"] and kernel["matches_current_environment"]:
            print(f"JupyterLab kernel {args.kernel}: matches this environment")
        else:
            print(f"JupyterLab kernel {args.kernel}: {'different environment' if kernel['registered'] else 'not registered'}")
            print(f'  python -m ipykernel install --user --name {args.kernel} --display-name "Python ({args.kernel})"')
        if not report["current_directory_is_repository_root"]:
            print("Start JupyterLab in the repository root. The runner sets its working directory automatically.")
        print(report["runner_kernel"])
        print(report["interpretation"])
    return 0 if ready and (exact or not args.historical_exact) else 1


if __name__ == "__main__":
    raise SystemExit(main())
