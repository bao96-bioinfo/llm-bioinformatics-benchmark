"""Provider registration is independent of scheduling, scoring and notebooks.

An adapter owns authentication/interface details and must preserve requests and
raw responses before returning the normalized transport response. Adding a
provider never changes the benchmark's public action protocol.
"""

from dataclasses import dataclass
from functools import partial
import shutil
import subprocess
from typing import Callable

from .transports import call_cli


@dataclass(frozen=True)
class ProviderAdapter:
    invoke: Callable
    describe: Callable


PROVIDERS = {}


def register_provider(name, adapter):
    if not isinstance(name, str) or not name or name in PROVIDERS:
        raise ValueError('Provider names must be nonempty and registered once')
    if not isinstance(adapter, ProviderAdapter) or not callable(adapter.invoke) or not callable(adapter.describe):
        raise ValueError('Provider adapter requires invoke and describe callables')
    PROVIDERS[name] = adapter


def get_provider(name):
    if name not in PROVIDERS:
        raise ValueError(f'No registered transport adapter for {name}')
    return PROVIDERS[name]


def call_model(config, prompt, directory, timeout):
    return get_provider(config['provider']).invoke(config, prompt, directory, timeout)


def cli_interface(name):
    executable = shutil.which(name)
    version = None
    if executable:
        try:
            process = subprocess.run([executable, '--version'], capture_output=True, text=True, timeout=15)
            version = process.stdout.strip() if process.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            pass
    return {'kind': 'cli', 'executable': executable, 'version': version}


for _name in ('codex', 'claude', 'agy'):
    register_provider(_name, ProviderAdapter(invoke=call_cli, describe=partial(cli_interface, _name)))
