#!/usr/bin/env python3
"""Run four isolated diagnostic fits; never changes frozen inputs, references or scores."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'src')]
from ai4de.artifacts import sha256_file
from ai4de.scenarios import read_results
from analysis.capability_audit import compare_result_tables, index_rows
from analysis.manuscript_comparison import compare_publication


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    if not args.execute:
        parser.error('Use --execute for four local R fits; no model calls are made.')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    runtime = json.loads((ROOT/'data/runtime/analysis-003/runtime.json').read_text())
    script = ROOT/'analysis/staging_sensitivity.R'
    records = []
    for study in ('GSE254695', 'GSE322686'):
        case = ROOT/'data/capability/release-001/cases'/study/'specific'
        meta = json.loads((case/'case.json').read_text())
        folder = output/study
        inp, out = folder/'input', folder/'output'
        inp.mkdir(parents=True); out.mkdir()
        for name in ('counts.tsv', 'samples.tsv'):
            shutil.copyfile(case/'input'/name, inp/name)
        (inp/'contract.json').write_text(json.dumps(meta['reference_validation']['contract'], indent=2)+'\n')
        command = ['docker', 'run', '--rm', '--network', 'none', '--read-only',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--cpus', '2', '--memory', '8g',
            '--tmpfs', '/tmp:rw,noexec,nosuid,size=1g',
            '--mount', f'type=bind,src={inp},dst=/input,readonly',
            '--mount', f'type=bind,src={out},dst=/output',
            '--mount', f'type=bind,src={script},dst=/audit.R,readonly',
            runtime['container_image'], 'Rscript', '/audit.R']
        started = datetime.now(timezone.utc).isoformat()
        result = subprocess.run(command, capture_output=True, text=True, timeout=1200)
        (folder/'stdout.txt').write_text(result.stdout)
        (folder/'stderr.txt').write_text(result.stderr)
        record = {'study_id': study, 'command': command, 'returncode': result.returncode,
            'started_at': started, 'finished_at': datetime.now(timezone.utc).isoformat(),
            'script_sha256': sha256_file(script), 'image': runtime['container_image'],
            'input_sha256': {p.name: sha256_file(p) for p in inp.iterdir()}}
        (folder/'execution.json').write_text(json.dumps(record, indent=2)+'\n')
        if result.returncode:
            raise RuntimeError(f'Fit failed; inspect {folder}/stderr.txt')
        reference = read_results(case/meta['reference_full_results'])
        staged = read_results(out/'as_staged.tsv')
        clean = read_results(out/'without_htseq_counters.tsv')
        replication = compare_result_tables(staged, reference, {'comparison_compatibility': 'matched'})
        if not replication['same_feature_universe'] or replication['n_rows_with_equal_numbers'] != len(reference):
            raise ValueError(f'{study}: as-staged diagnostic did not reproduce frozen reference')
        difference = compare_publication(clean, staged, {'compatibility': 'matched', 'coverage': 'complete_tested_table'})
        a, b = index_rows(staged), index_rows(clean)
        record.update({'replication': replication, 'counter_removal': difference,
            'removed_rows': [a[k] for k in sorted(set(a)-set(b))],
            'output_sha256': {p.name: sha256_file(p) for p in out.iterdir()}})
        records.append(record)
        print(json.dumps({'study_id': study, 'status': 'replicated_and_compared',
                          'removed': len(record['removed_rows'])}), flush=True)
    (output/'summary.json').write_text(json.dumps({'post_hoc': True, 'model_calls': 0,
        'scope': 'Counter removal only, with fixed cohort/design/settings. No original scores replaced.',
        'records': records}, indent=2)+'\n')


if __name__ == '__main__':
    main()
