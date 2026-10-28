"""Explicit command entry points. No implicit model calls."""

import argparse
import json
from pathlib import Path

from .artifacts import write_new_json
from .protocol import build_schedule, load_protocol
from .providers import PROVIDERS
from .scenarios import build_cases
from .transports import preflight

ROOT = Path(__file__).resolve().parents[2]


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--protocol', type=Path, default=ROOT / 'configs/clean_rerun.json')
    commands = p.add_subparsers(dest='command', required=True)
    commands.add_parser('status', help='Show registered studies and the requested configuration matrix')
    pre = commands.add_parser('preflight', help='Inspect interfaces; --execute makes tiny live access calls')
    pre.add_argument('--execute', action='store_true')
    pre.add_argument('--provider', choices=sorted(PROVIDERS), help='Check only active configurations of one registered provider')
    pre.add_argument('--output', type=Path, required=True)
    prepare = commands.add_parser('prepare', help='Build matched cases from an independently reviewed packet')
    prepare.add_argument('--packet', type=Path, required=True)
    prepare.add_argument('--output', type=Path, required=True)
    schedule = commands.add_parser('schedule', help='Freeze a crossed episode schedule from eligibility manifests')
    schedule.add_argument('--eligibility', type=Path, nargs='+', required=True)
    schedule.add_argument('--output', type=Path, required=True)
    run = commands.add_parser('run', help='Inspect scheduled episodes; --execute launches fresh model calls')
    run.add_argument('--schedule', type=Path, required=True)
    run.add_argument('--preflight', type=Path)
    run.add_argument('--runtime', type=Path, default=ROOT / 'configs/runtime.local.json')
    run.add_argument('--output', type=Path, default=ROOT / 'runs/scientific')
    run.add_argument('--limit', type=int)
    run.add_argument('--config')
    run.add_argument('--execute', action='store_true')
    score = commands.add_parser('score', help='Recompute scores and study-level summaries from immutable runs')
    score.add_argument('--schedule', type=Path, required=True)
    score.add_argument('--runs', type=Path, default=ROOT / 'runs/scientific')
    score.add_argument('--output', type=Path, required=True)
    plot = commands.add_parser('plot', help='Plot empirical summaries only when data are available')
    plot.add_argument('--summary', type=Path, required=True)
    plot.add_argument('--output', type=Path, default=ROOT / 'figures')
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    protocol = load_protocol(args.protocol)
    try:
        if args.command == 'status':
            print(json.dumps({'protocol': protocol['protocol_id'], 'status': protocol['status'],
                              'configurations': protocol['configurations'],
                              'deferred_configurations': protocol.get('deferred_configurations', []),
                              'episodes_per_fully_eligible_study': len(protocol['conditions']) * len(protocol['configurations']) * protocol['repetitions'],
                              'registry': json.loads((ROOT/'registry/pilot_studies.json').read_text())}, indent=2))
        elif args.command == 'preflight':
            report = preflight(protocol, args.output, execute=args.execute, provider=args.provider)
            print(json.dumps({'report': str(args.output/'preflight.json'), 'records': [
                {'configuration': r['configuration']['id'], 'status': r['status'], 'access_status': r.get('access_status'),
                 'error': r.get('response', {}).get('error_kind')} for r in report['records']]}, indent=2))
            return 0 if not args.execute or all(r['status'] == 'ready' for r in report['records']) else 2
        elif args.command == 'prepare':
            if protocol.get('suite')=='capability':
                from .capability_cases import build_capability_cases
                builder=build_capability_cases
            else:builder=build_cases
            cases = builder(args.packet, args.output, protocol)
            print(json.dumps({'cases_prepared': len(cases), 'eligibility': str(args.output/'eligibility.json')}, indent=2))
        elif args.command == 'schedule':
            studies = [json.loads(path.read_text()) for path in args.eligibility]
            rows = build_schedule(protocol, studies, protocol['seed'])
            write_new_json(args.output, rows)
            print(json.dumps({'scheduled_episodes': len(rows), 'path': str(args.output)}))
        elif args.command == 'run':
            from .runner import run_episode
            if protocol.get('suite')=='supplementary':
                from .supervision import run_self_review_episode as run_episode
            rows = json.loads(args.schedule.read_text())
            if args.config:
                if args.config not in {c['id'] for c in protocol['configurations']}:
                    raise ValueError('Unknown configuration ID')
                rows = [r for r in rows if r['config_id'] == args.config]
            if args.limit is not None:
                if args.limit < 1:
                    raise ValueError('limit must be positive')
                rows = rows[:args.limit]
            if not args.execute:
                print(json.dumps({'mode': 'dry_run_no_model_calls', 'selected_episodes': len(rows)}, indent=2))
                return 0
            if not args.preflight:
                raise ValueError('--execute requires --preflight')
            from .runtime import load_verified_runtime
            runtime = load_verified_runtime(args.runtime)
            runtime.update({'protocol': protocol, 'preflight': json.loads(args.preflight.read_text())})
            for episode in rows:
                if (args.output / episode['episode_id']).exists():
                    print(json.dumps({'episode_id': episode['episode_id'], 'status': 'existing_preserved'}))
                    continue
                result = run_episode(episode, episode['case_path'], args.output, runtime)
                print(json.dumps({'episode_id': result['episode_id'], 'status': result['status']}), flush=True)
        elif args.command == 'score':
            from .scoring import score_episode
            from .analysis import summarize
            if protocol.get('suite')=='capability':
                from .capability_scoring import score_capability_episode as score_episode
                from .capability_analysis import summarize_capability as summarize
            schedule = json.loads(args.schedule.read_text())
            scores = []
            for row in schedule:
                run = args.runs / row['episode_id']
                if run.exists():
                    scores.append(score_episode(run, row['case_path'], **({'scheduled_episode':row}
                        if protocol.get('suite')=='capability' else {})))
            args.output.mkdir(parents=True, exist_ok=False)
            write_new_json(args.output/'scores.json', scores)
            if protocol.get('suite') in ('supplementary','omitted_pairing'):
                from .challenges import summarize_challenges
                summary=summarize_challenges(protocol,schedule,scores)
            else:summary=summarize(schedule,scores)
            write_new_json(args.output/'summary.json', summary)
            print(json.dumps({'scored_records': len(scores), 'summary': str(args.output/'summary.json')}))
        elif args.command == 'plot':
            from .plotting import plot_overview
            if protocol.get('suite')=='capability':
                from .capability_plotting import plot_capability_overview as plot_overview
            summary=json.loads(args.summary.read_text())
            if protocol.get('suite') in ('supplementary','omitted_pairing'):
                from .plotting import plot_challenge_panel
                files=[p for c in protocol['conditions'] if c['id']!=c['control_id'] for p in plot_challenge_panel(c['id'],summary,args.output)]
            else:files = plot_overview(summary, args.output)
            print(json.dumps({'files': [str(f) for f in files], 'status': 'exported' if files else 'no_empirical_results'}))
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({'error': type(exc).__name__, 'message': str(exc)}))
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
