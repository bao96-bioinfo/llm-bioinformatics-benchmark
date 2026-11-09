import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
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
            # The completed independent review names its case collection rows.
            (root/'decisions.json').write_text(json.dumps({'rows':decisions}));receipt()
            self.assertEqual(len(notebooks.load_evidence(assessment,root)[1]),396)
            (root/'decisions.json').write_text(json.dumps({'rows':decisions,'decisions':decisions}));receipt()
            with self.assertRaises(ValueError):notebooks.load_evidence(assessment,root)
            (root/'decisions.json').write_text(json.dumps({'decisions':decisions}));receipt()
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
            elif cell.metadata.get('robustness_covariate'):
                import mistune
                self.assertNotIn('<pre><code>',mistune.html(cell.source),
                                 'Narrative prose must render as prose, not an indented code block')
        self.assertIn('one repeat',text)
        self.assertIn('Pearson',text)
        self.assertIn('Spearman',text)
        self.assertIn('covariate',text)

    def test_reviewed_view_preserves_automatic_scores_and_requires_bound_execution(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory); review=root/'review';review.mkdir()
            assessment=root/'assessment.json.gz';assessment.write_bytes(b'immutable assessment')
            work=root/'run/task/work';work.mkdir(parents=True)
            for name in ['analysis.R','wrapper.R','results.tsv']:(work/name).write_text(name)
            row=dict(episode_id='case',control_episode_id='control',run_path='run',
                     numeric_table_valid=True,finite_effects=1,finite_raw_p=1,
                     valid_executed_table=False,control_numerics=None,reference_numerics=None,
                     report={'analysis':{'code_path':'work/analysis.R','full_results_path':'work/results.tsv'}})
            raw=dict(rows=[row],counts={'valid_executed_tables':0})
            proof=dict(episode_id='case',review_execution_verified=True,
                       exact_single_line_reconstruction_matches_saved_analysis=True,
                       successful_wrapper_receipt_contains_final_code_and_table_hashes=True,
                       wrapper_path='run/task/work/wrapper.R',wrapper_sha256=sha256_file(work/'wrapper.R'),
                       final_analysis_sha256=sha256_file(work/'analysis.R'),primary_table_sha256=sha256_file(work/'results.tsv'))
            comparison={'log2_fold_change':{'original':{'n':1,'mse':0}}}
            supplement=dict(assessment_sha256=sha256_file(assessment),rows=[dict(
                episode_id='case',control_episode_id='control',control_numerics=comparison,
                reference_numerics=comparison,artifacts={'run/task/work/results.tsv':sha256_file(work/'results.tsv')})])
            files={'execution-review.json':{'review_verified_executed_tables':1,'rows':[proof]},
                   'reviewed-control-comparisons.json':supplement,
                   'covariate-validation.json':[], 'independent-report-checks.json':[],
                   'controlled-matches.json':{'rows':[]}, 'order-control-review.json':{},
                   'reporting-review.json':{},'covariate-review.json':{}}
            for name,value in files.items():(review/name).write_text(json.dumps(value))
            (review/'investigation.md').write_text('Evidence and interpretation.')
            artifacts={p.name:sha256_file(p) for p in review.iterdir()}
            (review/'completion.json').write_text(json.dumps({'artifacts':artifacts}))
            with patch.object(notebooks,'ROOT',root),patch.object(notebooks,'load_evidence',return_value=(raw,[])):
                view,_=notebooks.load_reviewed_evidence(assessment,review)
                self.assertFalse(raw['rows'][0]['valid_executed_table'])
                self.assertIsNone(raw['rows'][0]['control_numerics'])
                self.assertFalse(view['rows'][0]['valid_executed_table'])
                self.assertEqual(view['counts']['valid_executed_tables'],0)
                self.assertTrue(view['rows'][0]['reviewed_execution_pass'])
                self.assertEqual(view['rows'][0]['reviewed_control_numerics'],comparison)
                self.assertEqual(view['reviewed_counts']['valid_executed_tables'],1)
                row['numeric_table_valid']=False
                with self.assertRaises(ValueError):notebooks.load_reviewed_evidence(assessment,review)
                row['numeric_table_valid']=True
                (work/'wrapper.R').write_text('changed')
                with self.assertRaises(ValueError):notebooks.load_reviewed_evidence(assessment,review)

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
