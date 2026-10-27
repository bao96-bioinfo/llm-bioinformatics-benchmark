#!/usr/bin/env python3
"""Fetch and stage original GEO counts; this does not compute a reference fit."""

import argparse
import csv
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ai4de.artifacts import sha256_file, utc_now, write_new_json

URLS = {
    'GSE103001_RAW.tar': 'https://ftp.ncbi.nlm.nih.gov/geo/series/GSE103nnn/GSE103001/suppl/GSE103001_RAW.tar',
    'GSE103001_family.soft.gz': 'https://ftp.ncbi.nlm.nih.gov/geo/series/GSE103nnn/GSE103001/soft/GSE103001_family.soft.gz',
}


def parse_metadata(path):
    records, current = {}, None
    with gzip.open(path, 'rt') as stream:
        for line in stream:
            line = line.rstrip('\n')
            if line.startswith('^SAMPLE = '):
                current = line.split(' = ', 1)[1]
                records[current] = {'sample_id': current, 'characteristics': []}
            elif current and line.startswith('!Sample_title = '):
                records[current]['original_title'] = line.split(' = ', 1)[1]
            elif current and line.startswith('!Sample_characteristics_ch1 = '):
                records[current]['characteristics'].append(line.split(' = ', 1)[1])
    for record in records.values():
        match = re.fullmatch(r'Pat_(\d{2}-\d{2})_(normal|tumor)', record.get('original_title', ''))
        if not match:
            raise ValueError('Unrecognized original sample title; manual curation required')
        record['patient'], record['condition'] = match.groups()
        expected = 'tissue nature: normal' if record['condition'] == 'normal' else 'tissue nature: primary invasive breast carcinoma'
        if expected not in record['characteristics']:
            raise ValueError('Title and source tissue metadata disagree')
    return records


def stage(raw, output):
    raw, output = Path(raw), Path(output)
    metadata = parse_metadata(raw / 'GSE103001_family.soft.gz')
    counts, summary = {}, []
    with tarfile.open(raw / 'GSE103001_RAW.tar') as archive:
        for member in sorted(archive.getmembers(), key=lambda m: m.name):
            if not member.isfile() or not member.name.endswith('.txt.gz'):
                raise ValueError('Unexpected archive member')
            sid = member.name.split('_', 1)[0]
            if sid not in metadata or sid in counts:
                raise ValueError('Unmatched or repeated count sample')
            values = {}
            with gzip.open(archive.extractfile(member), 'rt') as stream:
                for line in stream:
                    fid, count = line.strip().split('\t')
                    if not count.isdigit() or fid in values:
                        raise ValueError('Invalid count value or duplicate feature')
                    if fid.startswith('__'):
                        summary.append({'sample_id': sid, 'category': fid, 'count': int(count)})
                    else:
                        values[fid] = int(count)
            counts[sid] = values
    samples = sorted(counts)
    if set(samples) != set(metadata):
        raise ValueError('Count and metadata sample sets differ')
    genes = sorted(counts[samples[0]])
    if any(set(v) != set(genes) for v in counts.values()):
        raise ValueError('Feature sets differ between samples; manual decision required')
    pairs = {}
    for sample in samples:
        r = metadata[sample]
        pairs.setdefault(r['patient'], []).append(r['condition'])
    if any(sorted(v) != ['normal', 'tumor'] for v in pairs.values()):
        raise ValueError('Not exactly one normal/tumor sample per patient')
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'counts.tsv').open('x', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['feature_id', *samples])
        for gene in genes:
            writer.writerow([gene, *(counts[s][gene] for s in samples)])
    with (output / 'samples.tsv').open('x', newline='') as stream:
        writer = csv.DictWriter(stream, ['sample_id', 'patient', 'condition', 'original_title'], delimiter='\t', lineterminator='\n', extrasaction='ignore')
        writer.writeheader()
        writer.writerows(metadata[s] for s in samples)
    write_new_json(output / 'original_sample_metadata.json', metadata)
    write_new_json(output / 'excluded_htseq_summary_rows.json', summary)
    contract = {'engine': 'DESeq2', 'version': '1.50.2', 'bioconductor': '3.22', 'R_series': '4.5',
                'condition_a': 'normal', 'condition_b': 'tumor', 'positive_effect_means': 'tumor',
                'filter': 'count >= 10 in at least the smaller comparison group sample count',
                'test': 'two-sided Wald', 'alpha': 0.05, 'min_abs_log2_fold_change': 1.0,
                'fit_type': 'parametric', 'size_factor_type': 'ratio', 'beta_prior': False,
                'min_replicates_for_replace': 7, 'independent_filtering': True, 'cooks_cutoff': True,
                'p_adjust_method': 'BH', 'lfc_shrinkage': False,
                'status': 'candidate_contract_pending_independent_review'}
    write_new_json(output / 'analysis_contract.json', contract)
    (output / 'analysis.dcf').write_text('Design: ~ patient + condition\nConditionA: normal\nConditionB: tumor\n')
    roles = [('counts.tsv', 'counts'), ('samples.tsv', 'samples'),
             ('original_sample_metadata.json', 'original_metadata'),
             ('analysis_contract.json', 'analysis_contract'), ('analysis.dcf', 'reference_spec')]
    packet = {'schema_version': 1, 'study_id': 'GSE103001', 'domain': 'oncology',
              'role': 'worked_example_development', 'organism': 'Homo sapiens',
              'data_kind': 'observed_study', 'condition_a': 'normal', 'condition_b': 'tumor',
              'source_urls': list(URLS.values()), 'n_samples': len(samples), 'n_pairs': len(pairs),
              'n_raw_features': len(genes), 'review': {'status': 'pending'},
              'files': [{'path': name, 'role': role, 'sha256': sha256_file(output / name)} for name, role in roles]}
    write_new_json(output / 'packet.json', packet)
    acquisition = {'study_id': 'GSE103001', 'recorded_at': utc_now(), 'raw_files': [
        {'filename': name, 'source_url': url, 'sha256': sha256_file(raw / name),
         'bytes': (raw / name).stat().st_size,
         'local_download_file_mtime_utc': datetime.fromtimestamp((raw / name).stat().st_mtime, timezone.utc).isoformat()}
        for name, url in URLS.items()], 'staging': {'n_samples': len(samples), 'n_pairs': len(pairs), 'n_raw_features': len(genes)},
        'transformations': ['Join original count columns by stable feature ID; refuse inconsistent feature sets.',
                            'Separate HTSeq summary counters from gene counts.',
                            'Derive patient and condition from original sample titles and cross-check tissue characteristics.',
                            'No filtering, normalization, differential-expression fit or model output reuse.'],
        'reference_status': 'not_fitted; independent review pending'}
    write_new_json(output / 'acquisition.json', acquisition)
    return acquisition


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, default=ROOT / 'data/raw/GSE103001')
    parser.add_argument('--output', type=Path, default=ROOT / 'data/studies/GSE103001')
    parser.add_argument('--stage-only', action='store_true', help='Use already downloaded original GEO files')
    args = parser.parse_args()
    args.raw.mkdir(parents=True, exist_ok=True)
    if not args.stage_only:
        for name, url in URLS.items():
            target = args.raw / name
            if target.exists():
                raise FileExistsError(f'{target} exists; inspect its provenance and use --stage-only')
            subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location', '--max-time', '300', url, '-o', str(target)], check=True)
    print(json.dumps(stage(args.raw, args.output), indent=2))


if __name__ == '__main__':
    main()
