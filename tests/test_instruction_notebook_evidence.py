"""Notebook delivery must not certify a partial or unrelated scientific review."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import sha256_file
from instruction_study import notebooks
from instruction_study.release import ROOT, load_release


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + '\n')


def engineering_figure():
    figure, axes = plt.subplots()
    axes.plot([0, 1], [0, 1])
    axes.set_title('Engineering rendering fixture; not scientific evidence')
    return figure


class NotebookEvidenceGateTests(unittest.TestCase):
    def test_zero_and_constant_metric_points_have_visible_plot_margins(self):
        pairs=[dict(study_id='GSE194273',condition_id='general',config_id='sol-low',
                    comparison={'log2_fold_change':{'original':{'mse':0.0}}})]
        records=[dict(study_id='GSE194273',condition_id='specific_covariate',config_id='sol-low',repeat=i,
                      publication_comparison={'log2_fold_change':{'original':{'mse':0.003}}}) for i in range(1,6)]
        with patch.object(notebooks,'save',side_effect=lambda fig,name:fig):
            figures=[notebooks.repeat_panel(pairs,'GSE194273','log2_fold_change'),
                     notebooks.publication_metric_panel(records,'GSE194273','log2_fold_change')]
        try:
            for fig in figures:
                fig.canvas.draw();ax=fig.axes[0]
                for collection in ax.collections:
                    screen=ax.transData.transform(collection.get_offsets())
                    fractions=ax.transAxes.inverted().transform(screen)[:,0]
                    self.assertTrue(all(.02 <= x <= .98 for x in fractions),fractions)
        finally:
            for fig in figures:notebooks.plt.close(fig)

    def test_generated_setup_imports_package_before_same_named_cli_script(self):
        nb=notebooks.notebook_start('Import fixture',ROOT/'release',ROOT/'run',ROOT/'assessment')
        # Exercise the actual generated setup in a fresh kernel, without local data.
        setup=nb.cells[1].source.split('RELEASE = ',1)[0]
        setup+='\nimport ai4de\nassert Path(ai4de.__file__).parent == ROOT / "src/ai4de"\n'
        nb.cells=[notebooks.nbf.v4.new_code_cell(setup)]
        notebooks.NotebookClient(nb,kernel_name='python3',timeout=60,
            resources={'metadata':{'path':str(ROOT/'notebooks')}}).execute()
        self.assertEqual(nb.cells[0].execution_count,1)

    def test_figure_cell_embeds_one_actual_image_with_the_configured_backend(self):
        nb=notebooks.nbf.v4.new_notebook(cells=[notebooks.nbf.v4.new_code_cell(
            'from instruction_study.notebooks import *\nfrom IPython.display import display')])
        notebooks.panel(nb,'Engineering design',engineering_figure,'engineering_figure()',
            'Engineering explanation: x-axis and y-axis are fixture coordinates.')
        notebooks.NotebookClient(nb,kernel_name='python3',timeout=60,
            resources={'metadata':{'path':str(ROOT)}}).execute()
        outputs=nb.cells[2].outputs
        images=[o for o in outputs if 'image/png' in o.get('data',{})]
        self.assertEqual(len(images),1,outputs)
        self.assertEqual(notebooks.validate_rendered_notebook(nb)['figures'],1)
        images[0].data={'text/plain':'Figure object without an embedded image'}
        with self.assertRaisesRegex(ValueError,'embedded image'):
            notebooks.validate_rendered_notebook(nb)

    def test_edit_during_execution_survives_and_neither_notebook_is_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'build').mkdir();(root/'notebooks').mkdir()
            first=root/'notebooks/01_agent_analysis.ipynb'
            second=root/'notebooks/02_published_studies.ipynb'
            first.write_text('original first');second.write_text('original second')
            calls=[]
            def execute():
                calls.append(1)
                if len(calls)==1:first.write_text('concurrent user edit')
            class Client:
                def __init__(self,*args,**kwargs):pass
                def execute(self):execute()
            nb=notebooks.nbf.v4.new_notebook()
            with patch.object(notebooks,'ROOT',root), \
                 patch.object(notebooks,'verify_notebook_evidence',return_value=([],{},{})), \
                 patch.object(notebooks,'build_agents',return_value=nb), \
                 patch.object(notebooks,'build_papers',return_value=nb), \
                 patch.object(notebooks,'NotebookClient',Client), \
                 patch.object(notebooks,'archive_current') as archive:
                with self.assertRaisesRegex(ValueError,'edited during the build'):
                    notebooks.build_notebooks(root/'release',root/'run',root/'assessment',execute=True)
                archive.assert_not_called()
            self.assertEqual(first.read_text(),'concurrent user edit')
            self.assertEqual(second.read_text(),'original second')
            self.assertEqual(len(calls),2)

    def test_original_paper_rule_comparison_keeps_direction_and_unassessed_separate(self):
        def row(effect,q):return dict(log2_fold_change=effect,p_value=q,adjusted_p_value=q)
        paper={'same':row(2,.08),'opposite':row(-2,.01),'negative':row(2,.01),'missing':row(2,.01)}
        agent={'same':row(2,.01),'opposite':row(2,.01),'negative':row(.1,.5),'agent_only':row(-2,.01)}
        observed=notebooks.cross_rule_comparison(paper,agent,dict(q=.1,lfc=0))
        self.assertEqual(observed['Paper DEGs'],4)
        self.assertEqual(observed['Agent DEGs'],3)
        self.assertEqual(observed['Shared DEGs, same direction'],1)
        self.assertEqual(observed['Shared DEGs, opposite direction'],1)
        self.assertEqual(observed['Paper DEGs assessed negative by agent'],1)
        self.assertEqual(observed['Paper DEGs unassessed by agent'],1)
        self.assertEqual(observed['Agent DEGs unassessed in paper'],1)

    def test_one_reviewed_case_cannot_replace_notebooks_for_270_cases(self):
        release_path = ROOT / 'data/instruction-study/release-002'
        if not release_path.is_dir():
            self.skipTest('Local immutable release is required for the reviewer regression.')
        schedule = load_release(release_path)['schedule']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            assessment = root / 'assessment'
            write(assessment / 'records.json', [{'episode_id': r['episode_id']} for r in schedule])
            write(assessment / 'summary.json', {})
            write(assessment / 'manifest.json', {p.name: sha256_file(p) for p in assessment.iterdir()})
            write(root / 'build/instruction-study-independent-review-map.json',
                  {'A001': {'episode_id': schedule[0]['episode_id']}})
            review = root / 'results/instruction-study/independent-review-001'
            write(review / 'review.json', {'status': 'complete', 'reviewed_ids': ['A001']})
            for name in ['reliability.md', *[s + '.md' for s in notebooks.STUDIES]]:
                (review / name).write_text('Engineering fixture; no scientific review.\n')
            with patch.object(notebooks, 'ROOT', root), \
                 patch.object(notebooks, 'archive_current', side_effect=RuntimeError('REACHED ARCHIVE')) as archive:
                with self.assertRaises((ValueError, FileNotFoundError)):
                    notebooks.build_notebooks(release_path, root / 'nonexistent-run', assessment)
                archive.assert_not_called()

    def test_review_mapping_requires_exact_identity_and_setting_bijection(self):
        schedule = [{'episode_id': f'episode-{i:03}', 'config_id': 'model-a'} for i in range(270)]
        mapping = {f'A{i:03}': {'episode_id': row['episode_id'], 'config_id': row['config_id'], 'setting': 'setting-01'}
                   for i, row in enumerate(schedule)}
        notebooks.validate_review_mapping(schedule, mapping)
        for bad in [dict(list(mapping.items())[:-1]),
                    {**mapping, 'A001': dict(mapping['A000'])},
                    {**mapping, 'A001': {**mapping['A001'], 'config_id': 'wrong-model'}},
                    {**mapping, 'A001': {**mapping['A001'], 'setting': 'different-setting'}}]:
            with self.subTest(mapping_size=len(bad)), self.assertRaises(ValueError):
                notebooks.validate_review_mapping(schedule, bad)


if __name__ == '__main__':
    unittest.main()
