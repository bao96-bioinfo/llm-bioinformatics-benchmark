import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from readable_notebooks.common import Notebook
from robustness.design import CONDITIONS,schedule_block
try:
    from readable_notebooks.robustness import append_robustness
except ImportError:append_robustness=None


class RobustnessNotebookTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(append_robustness,'Robustness notebook integration is missing')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);(self.root/'registry').mkdir()
        self.design={'conditions':CONDITIONS,'planned_analyses':264,'planned_histories':12,'prompts':{}}
        (self.root/'registry/robustness-design-001.json').write_text(json.dumps(self.design))

    def test_no_result_shaped_figures_before_empirical_outputs(self):
        notebook=Notebook('fixture');append_robustness(notebook,self.root)
        self.assertFalse([c for c in notebook.cells if c.metadata.get('ai4de_figure')])
        self.assertIn('264','\n'.join(c.source for c in notebook.cells))

    def test_partial_bundle_replays_all_panels_with_missing_cases_visible(self):
        from nbclient import NotebookClient
        protocol=json.loads((ROOT/'configs/robustness.json').read_text())
        rows=schedule_block(protocol,1)
        for row in rows:
            row.update(status='not_started',strict_status=None,format_rounds=0,execution_pass=False,
                       reporting_pass=False,reference_agreement=False,reference_comparison=None,
                       control_comparison=None,diagnostics=[])
            if row['condition_id'] in ('C00','C11','C21') and row['config_id']=='sol-low' and row['style']=='ordinary':
                row.update(status='completed',strict_status='completed',execution_pass=True,reporting_pass=True,
                    control_comparison={'deg_jaccard_union':1.0,'max_absolute_effect_difference':0.0},
                    report={'summary':'Engineering fixture'},code='fixture code',claim_checks={'details':[]})
        bundle={'rows':rows,'conditions':CONDITIONS,'protocol':protocol,'counts':{'scheduled':264,'completed':3,'remaining':261},
                'prompts':{},'histories':{},'prose_audit_status':'Engineering fixture'}
        with gzip.open(self.root/'registry/robustness-assessment-001.json.gz','wt') as stream:json.dump(bundle,stream)
        notebook=Notebook('fixture')
        notebook.code('''
import json, gzip, html
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display, HTML
ROOT=Path.cwd()
def details(title,value,as_table=False):print(title)
def table(value):print(value)
def show_figure(fig,name):display(fig);plt.close(fig)
''')
        append_robustness(notebook,self.root)
        nb=notebook.finish()
        figures=[i for i,c in enumerate(nb.cells) if c.metadata.get('ai4de_figure',{}).get('role')=='figure']
        self.assertEqual(len(figures),5)
        for index in figures:
            self.assertEqual(nb.cells[index-1].metadata['ai4de_figure']['role'],'design')
            self.assertEqual(nb.cells[index+1].metadata['ai4de_figure']['role'],'explanation')
        NotebookClient(nb,timeout=60,kernel_name='python3',resources={'metadata':{'path':str(self.root)}}).execute()
        text='\n'.join(str(o) for c in nb.cells if c.cell_type=='code' for o in c.outputs)
        self.assertIn('261',text)
        self.assertNotIn("'output_type': 'error'",text)


if __name__=='__main__':unittest.main()
