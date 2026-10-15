#!/usr/bin/env python3
"""Execute the two repository notebooks offline and save separate executed copies.

This runner is for the trusted notebooks in this repository, not arbitrary Python.
It rejects enabled model-run flags and blocks the notebooks' model HTTP/CLI paths.
Public GEO/Ensembl downloads remain allowed. No API keys are needed or loaded.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ("3_wenric_breastcancer.ipynb", "shortcut_diagnosis_summary_en.ipynb")
LIVE_FLAGS = {"RUN_LIVE", "RUN_DIAGNOSTIC_AGENTS"}

# This initialization cell is added only to the executed copy. It does not modify
# the source notebook or its scientific code. It also protects against an
# accidentally added unguarded model call in these trusted notebook templates.
OFFLINE_INITIALIZATION = r'''
import os as _offline_os
import shlex as _offline_shlex
import subprocess as _offline_subprocess
import urllib.parse as _offline_urlparse
import urllib.request as _offline_urlrequest
from pathlib import Path as _OfflinePath

_offline_allowed_hosts = {"ftp.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov", "ftp.ensembl.org"}
_offline_cli_names = {"codex", "claude", "antigravity", "agy", "grok", "muse"}

def _offline_check_url(url):
    if hasattr(url, "get_full_url"):
        url = url.get_full_url()
    parsed = _offline_urlparse.urlsplit(str(url))
    if parsed.scheme != "https" or parsed.hostname not in _offline_allowed_hosts:
        raise RuntimeError("Offline runner blocked an HTTP request outside the public data sources.")

_offline_original_open = _offline_urlrequest.OpenerDirector.open
def _offline_checked_open(self, fullurl, *args, **kwargs):
    _offline_check_url(fullurl)
    return _offline_original_open(self, fullurl, *args, **kwargs)
_offline_urlrequest.OpenerDirector.open = _offline_checked_open

import requests as _offline_requests
_offline_original_request = _offline_requests.Session.request
def _offline_checked_request(self, method, url, *args, **kwargs):
    _offline_check_url(url)
    return _offline_original_request(self, method, url, *args, **kwargs)
_offline_requests.Session.request = _offline_checked_request

try:
    import httpx as _offline_httpx
except ImportError:
    pass
else:
    _offline_original_httpx_send = _offline_httpx.Client.send
    def _offline_checked_httpx_send(self, request, *args, **kwargs):
        _offline_check_url(request.url)
        return _offline_original_httpx_send(self, request, *args, **kwargs)
    _offline_httpx.Client.send = _offline_checked_httpx_send
    _offline_original_async_send = _offline_httpx.AsyncClient.send
    async def _offline_checked_async_send(self, request, *args, **kwargs):
        _offline_check_url(request.url)
        return await _offline_original_async_send(self, request, *args, **kwargs)
    _offline_httpx.AsyncClient.send = _offline_checked_async_send

_offline_original_popen = _offline_subprocess.Popen
class _OfflinePopen(_offline_original_popen):
    def __init__(self, args, *positional, **kwargs):
        tokens = _offline_shlex.split(args) if isinstance(args, str) else list(args)
        if any(_OfflinePath(str(token)).name.lower().removesuffix(".exe") in _offline_cli_names for token in tokens):
            raise RuntimeError("Offline runner blocked a model CLI invocation.")
        super().__init__(args, *positional, **kwargs)
_offline_subprocess.Popen = _OfflinePopen

for _offline_name in tuple(_offline_os.environ):
    if _offline_name.endswith("_API_KEY") or _offline_name in {
        "AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AUTH_TOKEN", "OPENAI_ACCESS_TOKEN"
    }:
        _offline_os.environ.pop(_offline_name, None)
print("Offline execution: model-run flags verified; model HTTP and CLI transports blocked.")
'''


def is_live_flag(name: str) -> bool:
    return name in LIVE_FLAGS or name.startswith("ENABLE_")


def validate_offline_flags(notebook: dict, *, require_run_live: bool = False) -> dict[str, bool]:
    """Require every model switch assignment to be the literal False."""
    flags = {}
    registry_values = []
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code":
            continue
        source = cell["source"]
        if isinstance(source, list):
            source = "".join(source)
        try:
            tree = ast.parse(source)
        except SyntaxError as error:
            raise ValueError(f"Code cell {index + 1} is not valid Python: {error.msg}") from None
        for node in ast.walk(tree):
            if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.NamedExpr)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for target in targets:
                    if isinstance(target, ast.Name) and target.id == "MODEL_ENABLE_FLAGS":
                        if not isinstance(node.value, ast.Dict):
                            raise ValueError(f"Code cell {index + 1}: MODEL_ENABLE_FLAGS must be an explicit dictionary of disabled flags.")
                        registry_values.extend((index, value) for value in node.value.values)
                    if (isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name)
                            and target.value.id == "MODEL_ENABLE_FLAGS"):
                        registry_values.append((index, node.value))
                    for name in ast.walk(target):
                        if not isinstance(name, ast.Name) or not is_live_flag(name.id):
                            continue
                        value = node.value
                        if (isinstance(node, ast.AugAssign)
                                or not isinstance(value, ast.Constant) or value.value is not False):
                            raise ValueError(
                                f"Code cell {index + 1}: {name.id} must be assigned the literal False. "
                                "This runner never starts new model experiments."
                            )
                        flags[name.id] = False
    for index, value in registry_values:
        literal_false = isinstance(value, ast.Constant) and value.value is False
        disabled_flag = isinstance(value, ast.Name) and value.id in flags
        if not literal_false and not disabled_flag:
            raise ValueError(f"Code cell {index + 1}: MODEL_ENABLE_FLAGS may contain only disabled flags.")
    if require_run_live and "RUN_LIVE" not in flags:
        raise ValueError("The breast-cancer notebook must explicitly set RUN_LIVE = False.")
    return flags


def offline_environment() -> dict[str, str]:
    environment = os.environ.copy()
    for name in tuple(environment):
        if name.endswith("_API_KEY") or name in {
            "AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_AUTH_TOKEN", "OPENAI_ACCESS_TOKEN"
        }:
            environment.pop(name)
    environment["MPLBACKEND"] = "module://matplotlib_inline.backend_inline"
    return environment


def write_notebook(notebook, destination: Path) -> None:
    import nbformat
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False
        ) as handle:
            temporary_path = Path(handle.name)
            nbformat.write(notebook, handle)
        temporary_path.replace(destination)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def execute_notebook(source: Path, destination: Path, timeout: int, kernel_name: str | None) -> None:
    import nbformat
    from nbclient import NotebookClient
    from jupyter_client import KernelManager
    from jupyter_client.kernelspec import KernelSpecManager

    source_bytes = source.read_bytes()
    notebook = nbformat.reads(source_bytes.decode("utf-8"), as_version=4)
    flags = validate_offline_flags(notebook, require_run_live=source.name == NOTEBOOKS[0])
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.outputs = []
            cell.execution_count = None
    notebook.cells.insert(0, nbformat.v4.new_code_cell(
        OFFLINE_INITIALIZATION, metadata={"tags": ["offline-runner-initialization"]}
    ))
    notebook.metadata["offline_runner"] = {
        "source": source.name, "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
        "model_flags": flags, "working_directory": ".", "new_model_calls_enabled": False,
        "python_version": sys.version.split()[0],
    }
    with tempfile.TemporaryDirectory(prefix="benchmark-offline-kernel-") as directory:
        if kernel_name:
            manager = KernelManager(kernel_name=kernel_name)
        else:
            name = "benchmark-offline-current-python"
            kernel_directory = Path(directory) / name
            kernel_directory.mkdir()
            (kernel_directory / "kernel.json").write_text(json.dumps({
                "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                "display_name": "Benchmark offline runner", "language": "python",
            }), encoding="utf-8")
            manager = KernelManager(kernel_name=name, kernel_spec_manager=KernelSpecManager(kernel_dirs=[directory]))
        client = NotebookClient(notebook, km=manager, timeout=timeout, allow_errors=False,
                                resources={"metadata": {"path": str(ROOT)}})
        try:
            client.execute(cwd=str(ROOT), env=offline_environment())
        except Exception:
            failed = destination.with_name(destination.stem + ".failed.ipynb")
            write_notebook(notebook, failed)
            print(f"Execution stopped. Partial notebook saved to {failed}", file=sys.stderr)
            raise
        finally:
            # An externally supplied manager is not automatically owned by nbclient.
            if manager.has_kernel:
                manager.shutdown_kernel(now=True)
    write_notebook(notebook, destination)
    if source.read_bytes() != source_bytes:
        raise RuntimeError(f"The source notebook changed during execution: {source.name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--notebook", action="append", choices=NOTEBOOKS, help="Select a canonical notebook; repeat to select both (default: both).")
    parser.add_argument("--timeout", type=int, default=1200, help="Timeout per code cell in seconds (default: 1200).")
    parser.add_argument("--kernel", help="Use a registered kernel instead of this Python environment.")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs" / "executed_notebooks")
    parser.add_argument("--check-only", action="store_true", help="Check flags and Python syntax without launching a kernel.")
    parser.add_argument("--overwrite", action="store_true", help="Replace previous executed copies, never source notebooks.")
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    selected = list(dict.fromkeys(args.notebook or NOTEBOOKS))
    output_directory = args.output_dir.expanduser().resolve()
    plans = []
    try:
        # Validate all selected notebooks before executing the first one.
        for name in selected:
            source = ROOT / name
            if not source.is_file():
                raise ValueError(f"Notebook is missing from the repository root: {name}")
            notebook = json.loads(source.read_text(encoding="utf-8"))
            flags = validate_offline_flags(notebook, require_run_live=name == NOTEBOOKS[0])
            destination = output_directory / name
            if destination == source:
                raise ValueError("The output directory cannot be the source notebook directory.")
            if not args.check_only and destination.exists() and not args.overwrite:
                raise ValueError(f"Executed copy already exists: {destination}. Use --overwrite to replace it.")
            plans.append((source, destination))
            print(f"CHECK {name}: Python syntax valid; {len(flags)} model switches are False", flush=True)
        if args.check_only:
            return 0
        for source, destination in plans:
            print(f"RUN   {source.name}", flush=True)
            execute_notebook(source, destination, args.timeout, args.kernel)
            print(f"SAVED {destination}", flush=True)
    except (OSError, ValueError, ImportError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
