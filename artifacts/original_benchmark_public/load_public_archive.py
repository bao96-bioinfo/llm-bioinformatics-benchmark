"""Read the transparent public scientific archive; no model calls."""
from pathlib import Path
import copy
import hashlib
import json

def _public_sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def load_public_archive(package_root, verify=True):
    """Return (batches, cache, native_summaries, public_integrity_audit).

    cache[(model_id, case_id)] has directory, episode, calls, analysis_path and
    native_episode_summary. Fits are content-addressed; readers must use
    cached['analysis_path'], not directory / 'analysis.tsv.gz'.

    Integrity checks cover exported files. Source byte hashes identify excluded
    originals; they are not independently verified in a portable public rerun.
    """
    root = Path(package_root).resolve()
    manifest = json.loads((root / 'PUBLIC_ARCHIVE_MANIFEST.json').read_text())
    if manifest['format'] != 'public-scientific-archive-v1':
        raise ValueError('Unsupported public archive format')
    if verify:
        for relative, expected in manifest['public_files_sha256'].items():
            path = (root / relative).resolve()
            if not path.is_relative_to(root):
                raise ValueError('Public path escapes archive')
            if _public_sha256(path) != expected:
                raise ValueError('Public export changed: ' + relative)
    batches = json.loads((root / 'public_registry.json').read_text())
    for batch in batches.values():
        batch['directory'] = str(root / batch['directory'])
        for run in batch.get('runs', []):
            if run.get('public_episode_file'):
                run['episode_directory'] = str(root / run['public_episode_file'].rsplit('/', 1)[0])
            if run.get('analysis_file'):
                run['analysis_path'] = str(root / run['analysis_file'])
            run['archive_origin'] = str(root)
            run['archive_protocol_id'] = 'breast-paired-rnaseq-20260930-v10-minimal-system'
            run['public_export_integrity_verified'] = bool(verify)
    cache = {}
    native = {}
    for item in manifest['episodes']:
        record = json.loads((root / item['public_episode_file']).read_text())
        directory = str(root / item['public_episode_file'].rsplit('/', 1)[0])
        calls = copy.deepcopy(record['calls'])
        for call in calls:
            call['directory'] = str(Path(directory) / call['name'])
            call['public_record_path'] = str(root / item['public_episode_file'])
            call['integrity_scope'] = 'Public export verified; original transport records excluded'
        episode = copy.deepcopy(record['episode'])
        fit = str(root / record['analysis_file']) if record.get('analysis_file') else None
        if fit:
            episode['analysis_path'] = fit
        key = (record['model_id'], record['case_id'])
        cache[key] = {'directory': directory, 'episode': episode, 'calls': calls,
                      'analysis_path': fit, 'native_episode_summary': record['native_episode_summary'],
                      'public_record_path': str(root / item['public_episode_file'])}
        native[key] = record['native_episode_summary']
    if len(cache) != manifest['total_exported_cases']:
        raise ValueError('Expected all exported initial attempts')
    selected_count = sum(key[0] in manifest['selected_profiles'] for key in cache)
    if selected_count != 182:
        raise ValueError('Expected all 182 selected scientific-audit attempts')
    audit = {'public_files_verified': len(manifest['public_files_sha256']) if verify else 0,
             'selected_cases': selected_count, 'total_exported_cases': len(cache),
             'auxiliary_availability_cases': len(cache) - selected_count,
             'selected_profiles': manifest['selected_profiles'],
             'planned_registry_slots': manifest['planned_registry_slots'],
             'source_raw_transports_verified_this_run': False,
             'raw_source_hashes_are_receipts_only': True, 'model_calls': 0}
    return batches, cache, native, audit
