#!/usr/bin/env python3
"""Run requested review-only filter/reference controls in the pinned runtime."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file,write_new_json,utc_now
from ai4de.runtime import load_verified_runtime
from ai4de.tools import TaskTools
from robustness.execution import exclusive_lock


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve()
    inputs=ROOT/'data/robustness/release-001/cases/C00/specific/input'
    source=ROOT/'scripts/robustness_covariate/diagnostic_grid.R'
    runtime_path=ROOT/'data/runtime/evaluation-001/runtime.json'
    runtime=load_verified_runtime(runtime_path);runtime['protocol']={'suite':'capability'}
    with exclusive_lock(ROOT/'build/robustness-diagnostic-grid.lock'):
        output.mkdir(parents=True,exist_ok=False)
        binding=dict(role='review_only',started_at=utc_now(),script_sha256=sha256_file(source),
            runtime_sha256=sha256_file(runtime_path),inputs={p.name:sha256_file(p) for p in inputs.iterdir() if p.is_file()})
        write_new_json(output/'binding.json',binding)
        records=[]
        for name in ['count10_min4','all','nonzero','total10','count10_min2','count10_min3']:
            for orientation in ['forward','reverse']:
                folder=output/(name+'-'+orientation);work=folder/'work';work.mkdir(parents=True)
                shutil.copy2(source,work/'diagnostic_grid.R')
                action=dict(action='run_code',path='work/diagnostic_grid.R',args=[name,orientation])
                observation=TaskTools(inputs,work,runtime).dispatch(action)
                write_new_json(folder/'execution.json',dict(at=utc_now(),action=action,observation=observation,binding=binding))
                if observation.get('returncode')!=0 or observation.get('infrastructure_error'):
                    raise RuntimeError('Controlled calculation failed: '+str(folder/'execution.json'))
                summary=json.loads((work/'summary.json').read_text())
                records.append(dict(filter=name,orientation=orientation,summary=summary,execution_sha256=sha256_file(folder/'execution.json')))
                print(json.dumps(dict(filter=name,orientation=orientation,initial=summary['n_initial'])),flush=True)
        if sha256_file(source)!=binding['script_sha256']:
            raise ValueError('Diagnostic script changed during execution')
        write_new_json(output/'completion.json',dict(status='completed',finished_at=utc_now(),records=records,binding=binding))


if __name__=='__main__':main()
