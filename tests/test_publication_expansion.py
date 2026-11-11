import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


class PublicationExpansionTests(unittest.TestCase):
    def module(self):
        self.assertIsNotNone(importlib.util.find_spec('publication_expansion'), 'expansion package missing')
        from publication_expansion import release
        return release

    def packets(self, root):
        paths=[]
        for i in range(10):
            p=root/f'GSE9000{i:02d}';p.mkdir();paths.append(str(p))
            spec=dict(study_id=p.name,title=f'Test study {i}',doi=f'10.test/{i}',paper_url=f'https://example.org/{i}',
                condition_a='control',condition_b='treated',baseline_design='~ condition',paired=False,
                columns={k:k for k in ('sample_id','condition','biological_unit')},unavailable_information=['sex'],
                publication_effect_type='unshrunk',publication_rule=dict(q=.05,lfc=0),publication_method='PRIVATE_METHOD_MARKER',
                source_urls=['https://example.org/data'],eligibility=dict(full_tested_table=True,full_table_evidence='Includes all tested genes, including non-significant rows.'))
            (p/'spec.json').write_text(json.dumps(spec))
            (p/'counts.tsv').write_text('feature_id\ts1\ts2\ts3\ts4\ts5\ts6\ng1\t10\t11\t12\t40\t41\t42\ng2\t50\t49\t48\t51\t50\t49\n')
            (p/'samples.tsv').write_text('sample_id\tcondition\tbiological_unit\n'+''.join(f's{k}\t'+('control' if k<4 else 'treated')+f'\tu{k}\n' for k in range(1,7)))
            (p/'annotation.tsv').write_text('feature_id\tgene_name\ng1\tGene1\ng2\tNA\n')
            (p/'publication.tsv').write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\ng1\t2\t.001\t.002\ng2\t0\t.9\t.9\n')
        manifest=root/'selection.json';manifest.write_text(json.dumps(dict(packets=paths)))
        return manifest,paths

    def test_exact_identity_and_private_exclusion(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,packets=self.packets(root)
            m.prepare_release(source,root/'release');r=m.load_release(root/'release')
            self.assertEqual(len(r['schedule']),10)
            self.assertEqual(len({x['episode_id'] for x in r['schedule']}),10)
            self.assertEqual({x['repeat'] for x in r['schedule']},{1})
            self.assertEqual({x['config_id'] for x in r['schedule']},{'opus-xhigh'})
            for case in r['manifest']['cases']:
                public=root/'release'/case['path']
                self.assertNotIn('PRIVATE_METHOD_MARKER',''.join(p.read_text() for p in public.rglob('*') if p.is_file()))
                self.assertFalse((public/'input/publication.tsv').exists())
                self.assertIn('may revise the PRIMARY design',(public/'prompt.txt').read_text())
            target=root/'release'/r['manifest']['cases'][0]['path']/'prompt.txt'
            target.write_text(target.read_text()+'changed')
            with self.assertRaisesRegex(ValueError,'changed'):m.load_release(root/'release')

    def test_duplicate_publication_rejected(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,packets=self.packets(root)
            p=Path(packets[1])/'spec.json';s=json.loads(p.read_text());s['doi']='10.test/0';p.write_text(json.dumps(s))
            with self.assertRaisesRegex(ValueError,'publication'):m.prepare_release(source,root/'release')

    def test_invalid_source_packets_rejected(self):
        m=self.module()
        for filename,old,new,pattern in [('counts.tsv','10\t11','10.5\t11','integer'),('counts.tsv','10\t11','-1\t11','integer'),
                                       ('samples.tsv','s1\tcontrol','missing\tcontrol','sample'),('publication.tsv','g2\t0\t.9\t.9','g1\t0\t.9\t.9','duplicate')]:
            with self.subTest(filename=filename,new=new),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);source,packets=self.packets(root);p=Path(packets[0])/filename;p.write_text(p.read_text().replace(old,new))
                with self.assertRaisesRegex(ValueError,pattern):m.prepare_release(source,root/'release')

    def test_significant_only_table_rejected(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,packets=self.packets(root);p=Path(packets[0])/'spec.json'
            s=json.loads(p.read_text());s['eligibility']['full_tested_table']=False;p.write_text(json.dumps(s))
            with self.assertRaisesRegex(ValueError,'full tested'):m.prepare_release(source,root/'release')

    def test_supervisor_dry_run_counts_all_ten_without_model_calls(self):
        self.assertIsNotNone(importlib.util.find_spec('publication_expansion.supervisor'), 'supervisor missing')
        from publication_expansion.supervisor import supervise
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,_=self.packets(root);m.prepare_release(source,root/'release')
            status=supervise(root/'release',root/'nonexistent-runtime',root/'run')
            self.assertEqual(status['remaining'],10);self.assertEqual(status['completed'],0)
            self.assertFalse((root/'run').exists())

    def test_completed_report_without_table_is_not_executed(self):
        self.assertIsNotNone(importlib.util.find_spec('publication_expansion.assessment'), 'assessment missing')
        from publication_expansion.assessment import assess_record
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,_=self.packets(root);m.prepare_release(source,root/'release');release=m.load_release(root/'release')
            row=release['schedule'][0];ep=root/'run/episodes'/row['episode_id'];ep.mkdir(parents=True)
            (ep/'result.json').write_text(json.dumps(dict(status='completed',report={'analysis':{}},format_rounds=0)))
            (ep/'strict.json').write_text(json.dumps(dict(status='completed')))
            (ep/'trace.json').write_text('[]')
            record=assess_record(row,release,root/'run',{})
            self.assertFalse(record['checks']['executed_table'])
            self.assertNotIn('publication_comparison',record)

    def test_unknown_paper_rule_does_not_invent_a_threshold(self):
        from publication_expansion import assessment
        self.assertTrue(hasattr(assessment,'known_rule'),'rule availability check missing')
        self.assertIsNone(assessment.known_rule({'q':None,'lfc':None}))
        self.assertEqual(assessment.known_rule({'q':.05,'lfc':1,'note':'private note'}),{'q':.05,'lfc':1})

    def test_documented_partial_pairing_retains_all_samples(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,packets=self.packets(root);p=Path(packets[0])
            s=json.loads((p/'spec.json').read_text());s.update(paired=True,baseline_design='~ pair + condition');s['columns']['pair']='Same biological unit in both groups when observed.'
            (p/'spec.json').write_text(json.dumps(s))
            samples='sample_id\tcondition\tbiological_unit\tpair\n'+''.join(f's{k}\t'+('control' if k<4 else 'treated')+f'\tp{(k-1)%3+1}\tp{(k-1)%3+1}\n' for k in range(1,7))+'s7\ttreated\tp4\tp4\n'
            (p/'samples.tsv').write_text(samples)
            (p/'counts.tsv').write_text('feature_id\ts1\ts2\ts3\ts4\ts5\ts6\ts7\ng1\t10\t11\t12\t40\t41\t42\t43\ng2\t50\t49\t48\t51\t50\t49\t49\n')
            packet=m.validate_packet(p);self.assertEqual(len(packet['samples']),7)

    def test_notebook_extension_preserves_existing_cells_and_is_replaceable(self):
        self.assertIsNotNone(importlib.util.find_spec('publication_expansion.notebook'),'notebook builder missing')
        import nbformat as nbf
        from publication_expansion.notebook import merge_extension, TAG
        original=nbf.v4.new_notebook(cells=[nbf.v4.new_markdown_cell('Existing study'),nbf.v4.new_code_cell('1+1',outputs=[nbf.v4.new_output('stream',name='stdout',text='old output')])])
        extension=nbf.v4.new_notebook(cells=[nbf.v4.new_markdown_cell('Ten new studies')])
        new=merge_extension(original,extension,'New overview')
        self.assertEqual(new.cells[1:3],original.cells)
        updated=merge_extension(new,extension,'Updated overview')
        self.assertEqual(len(updated.cells),4)
        self.assertEqual(updated.cells[1:3],original.cells)
        self.assertIn(TAG,updated.cells[-1].metadata['tags'])

    def test_generated_notebook_cells_compile_and_preserve_zero_coverage(self):
        import ast
        import nbformat as nbf
        from unittest.mock import patch
        from publication_expansion import notebook as n
        from instruction_study.numerics import read_table,compare_tables
        from ai4de.artifacts import sha256_file
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,packets=self.packets(root);m.prepare_release(source,root/'release');r=m.load_release(root/'release')
            (root/'notebooks/archive').mkdir(parents=True);nbf.write(nbf.v4.new_notebook(cells=[nbf.v4.new_markdown_cell('Original')]),root/'notebooks/02_published_studies.ipynb')
            a=root/'assessment';a.mkdir();records=[]
            for i,row in enumerate(r['schedule']):
                paper=read_table(root/'release/private'/row['study_id']/'publication.tsv')
                comparison=compare_tables(paper,paper if i else {'absent':paper['g1']})
                records.append(dict(row,status='completed',source_episode='unused',checks={'executed_table':True},analysis={'design':'~ condition'},publication_comparison=comparison,
                    publication_effect_type='unshrunk',publication_rule={'q':.05,'lfc':0},publication_original_rule={},publication_standard_DEG_comparison=comparison,table_path='unused'))
            (a/'records.json').write_text(json.dumps(records));(a/'summary.json').write_text(json.dumps(dict(status=dict(strict_completed=10,recovered=0),check_pass_counts=dict(executed_table=10))))
            (a/'manifest.json').write_text(json.dumps({p.name:sha256_file(p) for p in a.iterdir()}))
            review=root/'results/publication-expansion/independent-review-001';review.mkdir(parents=True)
            (root/'hypotheses.json').write_text('{}')
            (review/'records.json').write_text(json.dumps([dict(study_id=x['study_id'],first_run_summary={'shared_rows':2},interpretation_markdown='Source-based review.',evidence_markdown='Original source.',
                initial_hypotheses_path='hypotheses.json',source_hashes={'hypotheses.json':sha256_file(root/'hypotheses.json')}) for x in records]))
            (root/'build').mkdir()
            with patch.object(n,'ROOT',root),patch.object(n,'verify_notebook_evidence'):
                n.build_notebook(root/'release',root/'run',a)
            result=nbf.read(root/'notebooks/02_published_studies.ipynb',as_version=4)
            namespace={}
            for cell in result.cells:
                if cell.cell_type!='code':continue
                parsed=ast.parse(cell.source)
                if 'EXP_ROOT=Path.cwd()' in cell.source:
                    imports=[x for x in parsed.body if isinstance(x,(ast.Import,ast.ImportFrom))]
                    exec(compile(ast.Module(body=imports,type_ignores=[]),'<generated-imports>','exec'),namespace)
            for cell in result.cells:
                if cell.cell_type=='code' and 'def numerical_scatter' in cell.source:
                    definitions=[x for x in ast.parse(cell.source).body if isinstance(x,ast.FunctionDef)]
                    exec(compile(ast.Module(body=definitions,type_ignores=[]),'<generated-figure>','exec'),namespace)
                    fig=namespace['numerical_scatter'](paper,paper,'Fixture')
                    namespace['plt'].close(fig)
                    break
            self.assertEqual(result.cells[1].source,'Original')

    def test_schedule_cannot_be_relaunched_in_another_output(self):
        from unittest.mock import patch
        from publication_expansion import supervisor as s
        self.assertTrue(hasattr(s,'claim_identities'),'durable execution identity claim missing')
        rows=[dict(episode_id='one',case_hash='case',protocol_hash='protocol')]
        with tempfile.TemporaryDirectory() as tmp,patch.object(s,'ROOT',Path(tmp)):
            with s.claim_identities(rows,Path(tmp)/'first'):pass
            with s.claim_identities(rows,Path(tmp)/'first'):pass
            with self.assertRaisesRegex(ValueError,'binding changed'):
                with s.claim_identities(rows,Path(tmp)/'second'):pass

    def test_notebook_rejects_mismatched_assessment_binding(self):
        from publication_expansion import notebook as n
        self.assertTrue(hasattr(n,'verify_notebook_evidence'),'notebook source binding validation missing')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'release').mkdir();(root/'assessment').mkdir();(root/'run').mkdir()
            (root/'release/manifest.json').write_text('{}')
            (root/'assessment/binding.json').write_text(json.dumps({'release_manifest_sha256':'different'}))
            with self.assertRaisesRegex(ValueError,'release'):
                n.verify_notebook_evidence({'root':root/'release','schedule':[]},root/'run',root/'assessment',[])

    def test_publication_labels_remain_private(self):
        m=self.module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source,packets=self.packets(root);p=Path(packets[0])
            (p/'publication_original_labels.tsv').write_text('feature_id\toriginal_label\ng1\tUp\ng2\tNot Signif\n')
            m.prepare_release(source,root/'release')
            self.assertTrue((root/'release/private'/p.name/'publication_original_labels.tsv').exists())
            self.assertFalse(list((root/'release/cases').rglob('*labels*')))

    def test_source_coverage_distinguishes_unavailable_counts_from_agent_filtering(self):
        from publication_expansion import assessment as a
        self.assertTrue(hasattr(a,'source_coverage'),'source coverage check missing')
        row={'log2_fold_change':1.,'p_value':.01,'adjusted_p_value':.02}
        value=a.source_coverage({'g1':row,'g2':row,'g3':row},{'g1','g2'},{'g1':row})
        self.assertEqual(value['publication_rows_without_counts'],1)
        self.assertEqual(value['publication_rows_with_counts_missing_from_agent'],1)
        self.assertEqual(value['publication_nonmissing_without_counts']['p_value'],1)

    def test_notebook_rejects_changed_live_table_and_program(self):
        from unittest.mock import patch
        from publication_expansion import notebook as n
        from ai4de.artifacts import sha256_file
        for changed in ('table.tsv','analysis.R'):
            with self.subTest(changed=changed),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);release=root/'release';run=root/'run';a=root/'assessment';work=run/'episodes/one/task/work'
                for p in (release,a,work):p.mkdir(parents=True)
                (release/'manifest.json').write_text('{}');h=sha256_file(release/'manifest.json')
                binding={'manifest_sha256':h};(run/'binding.json').write_text(json.dumps(binding))
                (run/'completion.json').write_text(json.dumps(dict(binding=binding,identities=['one'],terminal_receipts={})))
                (a/'binding.json').write_text(json.dumps(dict(release_manifest_sha256=h,completion_sha256=sha256_file(run/'completion.json'))))
                for name in ('table.tsv','analysis.R'):(work/name).write_text('original')
                record=dict(episode_id='one',source_episode=str(run/'episodes/one'),table_path=str(work/'table.tsv'),table_sha256=sha256_file(work/'table.tsv'),
                    artifact_hashes={'task/work/'+p.name:sha256_file(p) for p in work.iterdir()})
                with patch.object(n,'verify_terminal_receipts'):
                    n.verify_notebook_evidence(dict(root=release,schedule=[{'episode_id':'one'}]),run,a,[record])
                    (work/changed).write_text('changed')
                    with self.assertRaisesRegex(ValueError,'changed after assessment'):
                        n.verify_notebook_evidence(dict(root=release,schedule=[{'episode_id':'one'}]),run,a,[record])

    def test_review_hash_change_is_rejected_before_display(self):
        from publication_expansion import notebook as n
        from ai4de.artifacts import sha256_file
        self.assertTrue(hasattr(n,'verify_reviews'),'Review evidence is not verified')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'hypotheses.json';p.write_text('{}')
            table=root/'control.tsv';table.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\ng1\t1\t.01\t.02\n')
            review=dict(study_id='one',initial_hypotheses_path=p.name,source_hashes={p.name:sha256_file(p)},
                        diagnostics=[dict(table_path=table.name,sha256=sha256_file(table))])
            n.verify_reviews([review],{'one'},root)
            table.write_text(table.read_text().replace('.01','.04'))
            with self.assertRaisesRegex(ValueError,'review evidence changed'):
                n.verify_reviews([review],{'one'},root)

    def test_review_summary_table_is_not_read_as_gene_results(self):
        from publication_expansion import notebook as n
        self.assertTrue(hasattr(n,'diagnostic_kind'),'Review table schema is not distinguished')
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'review.tsv'
            p.write_text('variant\tscope\tlog2_fold_change_mse\nfirst\tfixed\t.4\n')
            self.assertEqual(n.diagnostic_kind(p),'summary')
            p.write_text('feature_id\tlog2_fold_change\tp_value\tadjusted_p_value\ng1\t1\t.01\t.02\n')
            self.assertEqual(n.diagnostic_kind(p),'gene_results')
