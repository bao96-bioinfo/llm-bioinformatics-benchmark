#!/usr/bin/env python3
"""Check current notebooks, unchanged scientific evidence, and optional portable replay."""
import argparse
from collections import Counter
import hashlib
import gzip
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.parse import unquote

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ai4de.capability_release import load_release

NAMES = {'01_agent_analysis.ipynb': 8, '02_published_studies.ipynb': 28}
_robustness_bundle = ROOT/'registry/robustness-assessment-001.json.gz'
if _robustness_bundle.exists():
    with gzip.open(_robustness_bundle,'rt') as stream:
        if json.load(stream)['counts']['completed']:NAMES['01_agent_analysis.ipynb'] += 5


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_notebook(path, expected_images):
    notebook = nbformat.read(path, as_version=4)
    nbformat.validate(notebook)
    codes = [c for c in notebook.cells if c.cell_type == 'code']
    assert all(c.execution_count is not None for c in codes), path
    outputs = [o for c in codes for o in c.outputs]
    assert not [o for o in outputs if o.output_type == 'error'], path
    images = [o for o in outputs if 'image/png' in o.get('data', {})]
    assert len(images) == expected_images, (path, len(images))
    figure_cells = [(i,c) for i,c in enumerate(notebook.cells)
                    if c.metadata.get('ai4de_figure',{}).get('role')=='figure']
    assert len(figure_cells)==expected_images, (path,'Missing figure blocks')
    for index,cell in figure_cells:
        key=cell.metadata['ai4de_figure']['key']
        assert notebook.cells[index-1].metadata.get('ai4de_figure')=={'key':key,'role':'design'}
        assert notebook.cells[index+1].metadata.get('ai4de_figure')=={'key':key,'role':'explanation'}
        assert notebook.cells[index-1].cell_type==notebook.cells[index+1].cell_type=='markdown'
        assert '**x-axis:**' in notebook.cells[index+1].source
        assert '**y-axis:**' in notebook.cells[index+1].source
        assert sum('image/png' in o.get('data',{}) for o in cell.outputs)==1
        assert all('text/html' not in o.get('data',{}) for o in cell.outputs), (key,'Evidence interrupts the figure explanation')
    text = '\n'.join(c.source for c in notebook.cells if c.cell_type == 'markdown')
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if target.startswith(('http:', 'https:')):
            continue
        if target.startswith('#'):
            assert f'id="{target[1:]}"' in text, target
        else:
            assert (path.parent / unquote(target.split('#')[0])).exists(), target
    return notebook, dict(cells=len(notebook.cells), executed_code_cells=len(codes),
                          embedded_figures=len(images), ordered_design_figure_explanation_blocks=len(figure_cells),
                          errors=0, sha256=sha(path))


def portable_replay(notebooks, bundle, figures):
    """Replay with only tracked evidence; no raw data/runs/results directories."""
    assets = {'registry/readable-notebooks-evidence-001.json',
              'registry/published-reanalysis-notebook-001.json',
              'registry/reliability-assessment-001.json',
              'registry/readable-paper-figures-001.json'}
    assets.update({'registry/paper-agent-comparison-001.json', 'registry/paper-agent-comparison-001.json.gz'})
    assets.add('registry/publication-retrieval-001.json')
    for name in ('registry/robustness-design-001.json','registry/robustness-assessment-001.json.gz'):
        if (ROOT/name).exists():assets.add(name)
    direct=read(ROOT/'registry/paper-agent-comparison-001.json')
    assets.update(v['path'] for v in direct['exports'].values())
    for paper in bundle['studies']:
        assets.update(x['path'] for x in paper['dossier']['provenance'].get('portable_tables', []))
    assets.update(p for figure in figures.values() for p in figure['paths'] if p.endswith('.png'))
    outcomes = {}
    with tempfile.TemporaryDirectory(prefix='ai4de-notebook-replay-') as folder:
        target = Path(folder)
        for relative in sorted(assets):
            dest = target / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, dest)
        for name, notebook in notebooks.items():
            fresh = nbformat.reads(nbformat.writes(notebook), as_version=4)
            for cell in fresh.cells:
                if cell.cell_type == 'code':
                    cell.outputs = []
                    cell.execution_count = None
            NotebookClient(fresh, timeout=600, kernel_name='python3',
                           resources={'metadata': {'path': folder}}).execute()
            assert all(o.output_type != 'error' for c in fresh.cells if c.cell_type == 'code' for o in c.outputs)
            outcomes[name] = 'All cells replayed without raw inputs or run files'
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--portable', action='store_true')
    args = parser.parse_args()
    archive = read(ROOT / 'registry/notebook-archive-2026-11-04.json')
    for entry in archive['archived_notebooks']:
        assert not (ROOT / entry['original']).exists(), entry['original']
        assert sha(ROOT / entry['archived']) == entry['sha256'], entry['archived']
    for entry in archive['existing_archive']:
        assert sha(ROOT / entry['path']) == entry['sha256'], entry['path']
    for path, expected in archive['protected_evidence'].items():
        assert sha(ROOT / path) == expected, path
    assert {p.name for p in (ROOT / 'notebooks').glob('*.ipynb')} == set(NAMES)
    notebooks, notebook_checks = {}, {}
    for name, count in NAMES.items():
        notebooks[name], notebook_checks[name] = check_notebook(ROOT / 'notebooks' / name, count)

    release = load_release(ROOT / 'data/capability/release-001')
    expected = {r['episode_id'] for r in release['schedule']}
    assessment = read(ROOT / 'registry/reliability-assessment-001.json')
    runs = assessment['runs']
    assert len(expected) == len(runs) == 780
    assert {r['episode_id'] for r in runs} == expected
    assert Counter(r['format_rounds'] for r in runs) == {0: 666, 1: 108, 2: 6}
    assert sum(r['strict_failure'] is not None for r in runs) == 114
    main_runs = [r for r in runs if r['role'] == 'pilot_new']
    assert len(main_runs) == 720
    assert Counter(r['condition_id'] for r in main_runs if r['reference_class'] == 'matches_frozen_tolerance') == {'specific': 358, 'ordinary': 88}
    assert len(assessment['repeat_pairs']) == 1560
    direct_manifest=read(ROOT/'registry/paper-agent-comparison-001.json')
    direct_path=ROOT/direct_manifest['data_path']
    assert sha(direct_path)==direct_manifest['data_sha256']
    direct=json.loads(gzip.decompress(direct_path.read_bytes()))
    sources=read(ROOT/'registry/publication-retrieval-001.json')
    assert len(sources['studies'])==13
    assert sources['counts']['matched_original_rows']==76388
    for r in sources['studies'].values():
        assert sha(ROOT/r['receipt_path'])==r['receipt_sha256']
    for sid, export in direct_manifest['exports'].items():
        assert sha(ROOT/export['path'])==export['sha256']
        assert export['rows']==len(direct['studies'][sid]['rows'])
    assert len(direct['studies'])==13
    assert {i for p in direct['studies'].values() for i in p['agent_ids']}==expected
    for p in direct['studies'].values():
        assert len(p['agent_ids'])==len(set(p['agent_ids']))==60
        if p['kind']!='named':
            assert Counter(r['condition_id'] for r in p['run_metrics'])=={'ordinary':30,'specific':30}
        if p['kind']=='numerical':
            for i, source in enumerate(p['rows']):
                assert 'p' in source
            for group in p['groups'].values():
                assert len(group['median_p'])==len(group['n_p'])==len(p['rows'])
            if p['study_id']=='GSE96566':
                assert p['source_available']['p']==0
            for r in p['run_metrics']:
                assert sum(r[k] for k in ['recovered','not_called','unassessed','opposite'])==r['paper_degs']
        if p['kind']=='ratios':
            assert all('paper_degs' not in r and 'agent_only_assessable' not in r for r in p['run_metrics'])
    for path,digest in direct['source_hashes'].items():
        assert sha(ROOT/path)==digest,path
    assert set(Counter((p['study_id'], p['config_id'], p['condition_id']) for p in assessment['repeat_pairs']).values()) == {10}
    for r in runs:
        for kind in ('result', 'code'):
            assert sha(ROOT / r[kind + '_path']) == r[kind + '_sha256'] == r['execution_evidence'][kind + '_sha256']
    for stage in ('complete-001', 'format-recovery-001'):
        selection = read(ROOT / 'results/capability' / stage / 'selection.json')['episodes']
        assert len(selection) == 780 and {r['episode_id'] for r in selection} == expected
        for record in selection:
            assert sha(Path(record['path']) / 'result.json') == record['result_sha256']

    bundle = read(ROOT / 'registry/published-reanalysis-notebook-001.json')
    assert len(bundle['studies']) == 13
    for paper in bundle['studies']:
        assert len(paper['frozen_run_summaries']) == 60
        assert sha(ROOT / paper['dossier_path']) == paper['dossier_sha256']
        for asset in paper['figures'] + paper['diagnostic_scripts'] + paper['dossier']['provenance'].get('portable_tables', []):
            assert sha(ROOT / asset['path']) == asset['sha256'], asset['path']
    saved = read(ROOT / 'registry/readable-notebooks-evidence-001.json')
    for path, expected_hash in saved['source_hashes'].items():
        assert sha(ROOT / path) == expected_hash, path
    for sid, prompts in saved['prompts'].items():
        for condition, prompt in prompts.items():
            assert prompt == (ROOT / 'data/capability/release-001/cases' / sid / condition / 'prompt.txt').read_text()
    assert saved['reference_program'] == (ROOT / 'scripts/reference_deseq2.R').read_text()
    figures = read(ROOT / 'registry/readable-paper-figures-001.json')
    assert len(figures) == 15
    for figure in figures.values():
        assert figure['data_unchanged_by_label_edit'] is True
        for path in figure['paths']:
            assert (ROOT / path).exists(), path
        assert sha(ROOT / next(p for p in figure['paths'] if p.endswith('.png'))) == figure['png_sha256']
    replay = portable_replay(notebooks, bundle, figures) if args.portable else 'Not requested'
    report = dict(schema_version=1, source_commit=archive['source_commit'], notebooks=notebook_checks,
                  archived_files_verified=12, frozen_evidence_and_selected_artifacts_unchanged=True,
                  cases=780, main_cases=720, studies=13, repeat_pairs=1560,
                  portable_replay=replay, paper_figures_verified=15,
                  scope='Presentation-only rewrite. No new model calls or statistical refits.',
                  source_hashes={str(p.relative_to(ROOT)): sha(p) for p in [Path(__file__), ROOT / 'scripts/build_readable_notebooks.py', *(ROOT / 'scripts/readable_notebooks').glob('*.py')]})
    (ROOT / 'registry/readable-notebooks-verification-001.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
