from pathlib import Path
import tempfile
import unittest

from ai4de.analysis import summarize
from ai4de.plotting import plot_overview, plot_panel, plot_layout_preview


class PlottingTests(unittest.TestCase):
    def test_no_empirical_figures_from_empty_results(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'figures'
            summary=summarize([],[])
            self.assertEqual(plot_overview(summary,root),[])
            self.assertEqual(plot_panel('A',summary,root),[])
            self.assertFalse(root.exists())

    def test_layout_preview_is_explicitly_not_a_result(self):
        with tempfile.TemporaryDirectory() as directory:
            files=plot_layout_preview(Path(directory))
            self.assertEqual({p.suffix for p in files},{'.svg','.png','.pdf'})
            svg=next(p for p in files if p.suffix=='.svg').read_text()
            self.assertIn('LAYOUT PREVIEW',svg)
            self.assertIn('No experimental results',svg)
            self.assertTrue(all(p.stat().st_size>1000 for p in files))


if __name__=='__main__': unittest.main()
