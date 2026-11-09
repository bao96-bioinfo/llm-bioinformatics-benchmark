#!/usr/bin/env python3
"""Extend the original robustness experiment with the covariate instruction."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('prepare')
    p.add_argument('--base-release', type=Path, required=True)
    p.add_argument('--base-schedule', type=Path, required=True)
    p.add_argument('--base-runs', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('schedule')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--repeat', type=int, required=True)
    p.add_argument('--output', type=Path, required=True)
    p = commands.add_parser('qualify')
    p.add_argument('--release', type=Path, required=True)
    p.add_argument('--base-seal', type=Path, required=True)
    p.add_argument('--runtime', type=Path, default=ROOT/'data/runtime/evaluation-001/runtime.json')
    p.add_argument('--output', type=Path, required=True)
    for name in ('status', 'run'):
        p = commands.add_parser(name)
        p.add_argument('--release', type=Path, required=True)
        p.add_argument('--schedule', type=Path, required=True)
        p.add_argument('--extension-runs', type=Path, required=True)
        if name == 'run':
            p.add_argument('--runtime', type=Path, default=ROOT/'data/runtime/evaluation-001/runtime.json')
            p.add_argument('--seal', type=Path, required=True)
            p.add_argument('--output', type=Path, required=True)
            p.add_argument('--workers', type=int, default=3)
            p.add_argument('--execute', action='store_true')
    args = parser.parse_args(argv)
    from robustness_covariate import release, supervisor
    if args.command == 'prepare':
        value = release.prepare_release(args.base_release, args.base_schedule, args.base_runs, args.output)
        result = dict(cases=len(value['cases']), data_kind=value['data_kind'])
    elif args.command == 'schedule':
        value = release.append_schedule(args.release, args.repeat, args.output)
        result = dict(repeat=value['repeat'], episodes=len(value['episodes']))
    elif args.command == 'qualify':
        value = supervisor.qualify(args.release, args.base_seal, args.runtime, args.output)
        result = dict(status=value['status'], model_calls=False, inherited_execution_qualification=True)
    else:
        loaded, block = release.load_schedule(args.release, args.schedule)
        if args.command == 'status' or not args.execute:
            result = supervisor.combined_snapshot(loaded, block, args.extension_runs)
        else:
            result = supervisor.complete(args.release, args.schedule, args.runtime, args.seal,
                                         args.extension_runs, args.output, args.workers)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
