import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
import nbformat

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from ai4de.artifacts import sha256_file
try:
    from robustness_covariate import notebooks
except ImportError:
    notebooks=None


class NotebookTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(notebooks,'Robustness notebook extension is missing')

    def test_review_cannot_silently_omit_or_duplicate_an_episode(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);assessment=root/'assessment.json.gz'
            rows=[dict(episode_id=str(i)) for i in range(396)]
            with gzip.open(assessment,'wt') as f:json.dump(dict(rows=rows,counts={'all_terminal':True,'scheduled':396}),f)
            (root/'source-first.md').write_text('Initial independent observations.')
            def receipt(status='completed'):
                (root/'completion.json').write_text(json.dumps(dict(status=status,assessment_sha256=sha256_file(assessment),
                    decisions_sha256=sha256_file(root/'decisions.json'),source_first_sha256=sha256_file(root/'source-first.md'))))
            decisions=[dict(episode_id=str(i),classification='no_issue',explanation='Read the saved evidence.',evidence=['source']) for i in range(395)]
            (root/'decisions.json').write_text(json.dumps({'decisions':decisions}))
            receipt()
            with self.assertRaises(ValueError):notebooks.load_evidence(assessment,root)
            decisions.append(dict(decisions[-1]))
            (root/'decisions.json').write_text(json.dumps({'decisions':decisions}))
            receipt()
            with self.assertRaises(ValueError):notebooks.load_evidence(assessment,root)
            decisions[-1]['episode_id']='395'
            (root/'decisions.json').write_text(json.dumps({'decisions':decisions}))
            receipt()
            bundle,review=notebooks.load_evidence(assessment,root)
            self.assertEqual(len(review),396)
            receipt(status='pending')
            with self.assertRaises(ValueError):notebooks.load_evidence(assessment,root)
            decisions[-1]['classification']='pending'
            (root/'decisions.json').write_text(json.dumps({'decisions':decisions}));receipt()
            with self.assertRaises(ValueError):notebooks.load_evidence(assessment,root)
            decisions[-1]['classification']='unresolved'
            (root/'decisions.json').write_text(json.dumps({'decisions':decisions}));receipt()
            notebooks.load_evidence(assessment,root)
            (root/'source-first.md').write_text('Changed after review completion.')
            with self.assertRaises(ValueError):notebooks.load_evidence(assessment,root)

    def test_section_retains_base_cells_and_explains_every_figure(self):
        base=nbformat.v4.new_notebook(cells=[nbformat.v4.new_markdown_cell('Existing three-study content')])
        bundle=dict(counts=dict(scheduled=396,completed=390,strict_completed=380,recovered=10,
                               valid_executed_tables=385,remaining=0),rows=[])
        result=notebooks.append_section(base,bundle,Path('/tmp/assessment.json.gz'),Path('/tmp/review'))
        self.assertEqual(result.cells[0].source,'Existing three-study content')
        figures=[i for i,c in enumerate(result.cells) if c.metadata.get('robustness_figure')]
        self.assertEqual(len(figures),6)
        for i in figures:
            self.assertIn('Experiment',result.cells[i-1].source)
            self.assertIn('x-axis',result.cells[i+1].source)
            self.assertIn('y-axis',result.cells[i+1].source)
            self.assertIn('meaning',result.cells[i+1].source)
        text='\n'.join(c.source for c in result.cells)
        for cell in result.cells:
            if cell.cell_type=='code':
                compile(cell.source,'generated-notebook-cell','exec')
        self.assertIn('one repeat',text)
        self.assertIn('Pearson',text)
        self.assertIn('Spearman',text)
        self.assertIn('covariate',text)

    def test_all_numeric_panels_render_with_zero_error_and_missing_pairs(self):
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from robustness_covariate.assessment import numerical_comparison
        from robustness.design import CONDITIONS
        configs=['sol-low','sol-medium','sol-xhigh','opus-low','opus-medium','opus-xhigh']
        a=[dict(feature_id='a',log2_fold_change=1.,p_value=.01,adjusted_p_value=.02),
           dict(feature_id='b',log2_fold_change=-1.,p_value=.03,adjusted_p_value=.04)]
        comparison=numerical_comparison(a,a)
        rows=[dict(condition_id=c,config_id=config,style=style,valid_executed_table=True,
                   control_numerics=comparison if c!='C01' else None)
              for c,_ in CONDITIONS for style in notebooks.ROBUST_STYLES for config in configs]
        bundle=dict(rows=rows,conditions=CONDITIONS,configurations=[{'id':x} for x in configs])
        figures=[notebooks.robust_execution_panel(bundle)]
        for metric in ['direction','log2_fold_change/original','p_value/negative_log10','adjusted_p_value/negative_log10','decisions']:
            fig=notebooks.robust_comparison_panel(bundle,metric,'Synthetic plotting fixture')
            image=fig.axes[0].images[0].get_array()
            self.assertEqual(image.shape,(22,18))
            self.assertTrue(image.mask[1,:].all())
            figures.append(fig)
        for fig in figures:
            fig.canvas.draw()
            plt.close(fig)


if __name__=='__main__':unittest.main()
