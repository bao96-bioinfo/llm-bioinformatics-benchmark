#!/usr/bin/env python3
"""Verify delivered notebooks, portable evidence and immutable selected outcomes."""
import hashlib,json,subprocess,sys
from collections import Counter
from pathlib import Path
import nbformat
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from ai4de.capability_release import load_release
READ=lambda p:json.loads(Path(p).read_text())
SHA=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def images(nb):return [o['data']['image/png'] for c in nb.cells if c.cell_type=='code' for o in c.get('outputs',[]) if 'image/png' in o.get('data',{})]
def main():
    release=load_release(ROOT/'data/capability/release-001');expected={e['episode_id'] for e in release['schedule']};assert len(expected)==780
    report={}
    notebooks={}
    for name,expected_images in [('agentic_de_format_recovery',10),('published_manuscript_reanalysis',15)]:
        p=ROOT/'notebooks'/f'{name}.executed.ipynb';n=nbformat.read(p,as_version=4);nbformat.validate(n);notebooks[name]=n
        codes=[c for c in n.cells if c.cell_type=='code'];errors=[o for c in codes for o in c.get('outputs',[]) if o.get('output_type')=='error']
        assert not errors and all(c.execution_count is not None for c in codes)
        assert len(images(n))==expected_images,(name,len(images(n)))
        warnings=[o.get('text','') for c in codes for o in c.get('outputs',[]) if 'FigureCanvasAgg' in str(o.get('text',''))];assert not warnings
        report[name]=dict(cells=len(n.cells),executed_code_cells=len(codes),embedded_png_panels=len(images(n)),errors=0,sha256=SHA(p))
    baseline=nbformat.reads(subprocess.run(['git','show','c9c14cf4adffb82658055ab595b8b81dca4bd301:notebooks/agentic_de_format_recovery.executed.ipynb'],cwd=ROOT,capture_output=True,text=True,check=True).stdout,as_version=4)
    current=notebooks['agentic_de_format_recovery'];assert images(current)[:6]==images(baseline)
    old_sources=[c.source for c in baseline.cells[1:]];new_sources=[c.source for c in current.cells[1:]]
    pos=0
    for source in old_sources:pos=new_sources.index(source,pos)+1
    control=next(c for c in current.cells if c.cell_type=='code' and c.source.startswith('PLOT_VIEW ='));assert control.metadata['jupyter']['source_hidden'] is True
    assessment=READ(ROOT/'registry/reliability-assessment-001.json');assert len(assessment['runs'])==780 and {r['episode_id'] for r in assessment['runs']}==expected
    assert len(assessment['repeat_pairs'])==1560
    group_counts=Counter((p['study_id'],p['config_id'],p['condition_id']) for p in assessment['repeat_pairs']);assert len(group_counts)==156 and set(group_counts.values())=={10}
    for r in assessment['runs']:
        assert SHA(ROOT/r['result_path'])==r['result_sha256']==r['execution_evidence']['result_sha256']
        assert SHA(ROOT/r['code_path'])==r['code_sha256']==r['execution_evidence']['code_sha256']
    for stage in ['complete-001','format-recovery-001']:
        selection=READ(ROOT/'results/capability'/stage/'selection.json')['episodes'];assert len(selection)==780 and {r['episode_id'] for r in selection}==expected
        for r in selection:assert SHA(Path(r['path'])/'result.json')==r['result_sha256']
    bundle=READ(ROOT/'registry/published-reanalysis-notebook-001.json');assert len(bundle['studies'])==13
    for p in bundle['studies']:
        assert SHA(ROOT/p['dossier_path'])==p['dossier_sha256']
        assert len(p['frozen_run_summaries'])==60
        for f in p['figures']:assert SHA(ROOT/f['path'])==f['sha256']
        for script in p['diagnostic_scripts']:assert SHA(ROOT/script['path'])==script['sha256']
        for asset in p['dossier']['provenance'].get('portable_tables',[]):assert SHA(ROOT/asset['path'])==asset['sha256']
    receipt=dict(schema_version=1,base_commit='c9c14cf4adffb82658055ab595b8b81dca4bd301',notebooks=report,n_identities=780,n_repeat_pairs=1560,original_six_plot_pngs_byte_identical=True,original_notebook_sources_preserved_except_title=True,user_control_folding_preserved=True,frozen_release_valid=True,selected_outcome_and_artifact_hashes_verified=True,
        scientific_scope='Investigator post hoc audits and reconstructions, preserving original strict/assisted scoring. GSE96566 uploaded Table S2 is incorporated with all60 original agents, checked identifiers/infinities, and12 diagnostic fits; full-genome raw-count refitting is outside this source-table comparison.',
        independent_reviews=['comprehensive_evidence_review','comprehensive_notebook_review','gse96566_table_s2_review'],source_hashes={str(p.relative_to(ROOT)):SHA(p) for p in [Path(__file__),ROOT/'registry/reliability-assessment-001.json',ROOT/'registry/published-reanalysis-notebook-001.json']})
    (ROOT/'registry/comprehensive-notebooks-verification-001.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
