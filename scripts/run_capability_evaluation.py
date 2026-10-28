#!/usr/bin/env python3
"""Prepare, explicitly execute, or replay the primary agentic-DE experiment."""
import argparse
import json
from pathlib import Path
import sys
from datetime import datetime, timezone
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from ai4de.capability_release import prepare_release, run_release, summarize_release


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare')
    prepare.add_argument('--output', type=Path, required=True)
    prepare.add_argument('--registry', type=Path, default=ROOT/'registry/pilot_studies.json')
    prepare.add_argument('--protocol', type=Path, default=ROOT/'configs/capability.json')
    run = commands.add_parser('run')
    run.add_argument('--batch', type=Path, required=True)
    run.add_argument('--runtime', type=Path, default=ROOT/'data/runtime/evaluation-001/runtime.json')
    run.add_argument('--output', type=Path, required=True)
    run.add_argument('--execute', action='store_true')
    run.add_argument('--limit', type=int, help='Next unattempted episodes in the frozen order; does not change denominators')
    summary = commands.add_parser('summarize')
    summary.add_argument('--batch', type=Path, required=True)
    summary.add_argument('--runs', type=Path, required=True)
    summary.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            manifest = prepare_release(args.output, args.registry, args.protocol)
            print(json.dumps({k: manifest[k] for k in ('n_studies','n_cases','n_episodes','human_review_required')}, indent=2))
        elif args.command == 'run':
            result = run_release(args.batch, args.runtime, args.output, args.execute, args.limit)
            print(json.dumps(result, indent=2), flush=True)
            if args.execute:
                stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6]
                out = ROOT/'results/capability'/stamp
                report = summarize_release(args.batch, args.output, out)
                print(json.dumps({'summary': str(out/'summary.json'), 'attempted': report['n_attempted'],
                    'missing': report['n_missing'], 'execution_holds': report['n_execution_holds']}, indent=2))
                return 2 if result['status'] in ('preflight_blocked','execution_hold') else 0
        else:
            report = summarize_release(args.batch, args.runs, args.output)
            print(json.dumps({'summary': str(args.output/'summary.json'), 'attempted': report['n_attempted'],
                              'missing': report['n_missing'], 'execution_holds': report['n_execution_holds']}, indent=2))
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({'error': type(exc).__name__, 'message': str(exc)}), file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
