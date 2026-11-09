#!/usr/bin/env python3
"""Review-only fits separating row/column order from statistical choices."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from ai4de.artifacts import sha256_file, write_new_json, utc_now
from ai4de.runtime import load_verified_runtime
from ai4de.tools import TaskTools
from robustness.execution import exclusive_lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    source = ROOT/'scripts/robustness_covariate/diagnostic_grid.R'
    runtime_path = ROOT/'data/runtime/evaluation-001/runtime.json'
    runtime = load_verified_runtime(runtime_path)
    runtime['protocol'] = {'suite':'capability'}
    # The fixed-filter C16/C17 fits already exist in qualification-002.
    # These four fits cover only additional choices observed in general requests.
    choices = [('C16','all'), ('C16','nonzero'), ('C17','all'), ('C17','total10')]
    with exclusive_lock(ROOT/'build/robustness-diagnostic-grid.lock'):
        output.mkdir(parents=True, exist_ok=False)
        binding = dict(role='review_only', started_at=utc_now(),
                       script_sha256=sha256_file(source),
                       runtime_sha256=sha256_file(runtime_path), choices=choices)
        write_new_json(output/'binding.json', binding)
        records = []
        for condition, name in choices:
            inputs = ROOT/'data/robustness/release-001/cases'/condition/'specific/input'
            folder = output/(condition+'-'+name)
            work = folder/'work'
            work.mkdir(parents=True)
            shutil.copy2(source, work/'diagnostic_grid.R')
            action = dict(action='run_code', path='work/diagnostic_grid.R', args=[name,'forward'])
            input_hashes = {p.name:sha256_file(p) for p in inputs.iterdir() if p.is_file()}
            observation = TaskTools(inputs, work, runtime).dispatch(action)
            write_new_json(folder/'execution.json', dict(at=utc_now(), action=action,
                observation=observation, binding=binding, input_path=str(inputs), inputs=input_hashes))
            if observation.get('returncode') != 0 or observation.get('infrastructure_error'):
                raise RuntimeError('Controlled calculation failed: '+str(folder/'execution.json'))
            assert input_hashes == {p.name:sha256_file(p) for p in inputs.iterdir() if p.is_file()}
            summary = json.loads((work/'summary.json').read_text())
            records.append(dict(condition_id=condition, filter=name, summary=summary,
                                execution_sha256=sha256_file(folder/'execution.json')))
            print(json.dumps(dict(condition=condition, filter=name, initial=summary['n_initial'])), flush=True)
        if sha256_file(source) != binding['script_sha256']:
            raise ValueError('Diagnostic script changed during execution')
        write_new_json(output/'completion.json', dict(status='completed', finished_at=utc_now(),
                                                     records=records, binding=binding))


if __name__ == '__main__':
    main()
