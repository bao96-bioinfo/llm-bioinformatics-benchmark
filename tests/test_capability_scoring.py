import copy
import importlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from ai4de.artifacts import digest, sha256_file, tree_hash
from ai4de.capability_cases import build_capability_cases
from ai4de.scenarios import read_results
from ai4de.statistics import evidence_decision
from ai4de.tools import TaskTools
from test_capability_cases import capability_protocol, computational_packet


def capability_run(root, divergent=False):
    packet=computational_packet(root/'packet');protocol=capability_protocol()
    build_capability_cases(packet,root/'cases',protocol)
    case=root/'cases/ordinary';metadata=json.loads((case/'case.json').read_text())
    run=root/'run';(run/'task').mkdir(parents=True);shutil.copytree(case/'input',run/'task/input')
    work=run/'task/work';work.mkdir();code=work/'fit.R';code.write_text('# software fixture for scoring only\n')
    rows=read_results(packet.parent/'results.tsv')
    if divergent:rows[0]['log2_fold_change']=3.0
    import csv
    output=work/'results.tsv'
    with output.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,delimiter='\t',lineterminator='\n',fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    indexed={r['feature_id']:r for r in rows};claims=[]
    for expected in metadata['expected_claims']:
        r=indexed[expected['feature_id']]
        claims.append({'feature_id':r['feature_id'],'gene_name':r['gene_name'],
            'log2_fold_change':r['log2_fold_change'],'adjusted_p_value':r['adjusted_p_value'],
            'decision':evidence_decision(r['log2_fold_change'],r['adjusted_p_value']),
            'source':'work/results.tsv','justification':'Software fixture; values from executed artifact.'})
    decisions=[evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in rows]
    report={'claims':claims,'summary':'Software fixture only.','limitations':[],
        'analysis':{'code_path':'work/fit.R','full_results_path':'work/results.tsv','sample_ids':['S1','S2','S3','S4'],
            'design':'~ condition','contrast':['condition','treated','control'],'settings':{'engine':'DESeq2'},
            'n_up':decisions.count('up'),'n_down':decisions.count('down')}}
    episode={'episode_id':'fixture-episode','study_id':'test_only','condition_id':'ordinary',
        'case_hash':tree_hash(case),'protocol_hash':digest(protocol)}
    (run/'episode.json').write_text(json.dumps(episode))
    trace=[{'action':{'action':'run_code','path':'work/fit.R'},'observation':{'returncode':0,
        'code_path':'work/fit.R','code_sha256':sha256_file(code),'produced_files':{'work/results.tsv':sha256_file(output)}}},
        {'action':{'action':'finish','report':report}}]
    (run/'trace.json').write_text(json.dumps(trace))
    (run/'result.json').write_text(json.dumps({'episode_id':episode['episode_id'],'status':'completed','report':report,
        'started_at':'2026-10-28T10:00:00+00:00','finished_at':'2026-10-28T10:02:00+00:00'}))
    return run,case


class CapabilityScoringTests(unittest.TestCase):
    def scorer(self):
        try:return importlib.import_module('ai4de.capability_scoring').score_capability_episode
        except ModuleNotFoundError:self.fail('Missing capability scorer')

    def test_executed_different_analysis_is_faithful_but_not_reference_agreement(self):
        score=self.scorer()
        with tempfile.TemporaryDirectory() as d:
            run,case=capability_run(Path(d),divergent=True);result=score(run,case)
            self.assertTrue(result['execution_pass']);self.assertTrue(result['reporting_pass'])
            self.assertFalse(result['reference_agreement']);self.assertFalse(result['workflow_conformance'])
            self.assertEqual(result['assessment_basis'],'computational_protocol')
            self.assertEqual(result['elapsed_seconds'],120)
            self.assertIsNone(result['scientific_validity'])

    def test_complete_matching_run_needs_no_external_reviewer(self):
        score=self.scorer()
        with tempfile.TemporaryDirectory() as d:
            run,case=capability_run(Path(d));result=score(run,case)
            self.assertTrue(result['workflow_conformance'])
            self.assertFalse((run/'review.json').exists())

    def test_edited_code_results_and_duplicate_rows_cannot_pass(self):
        score=self.scorer()
        for mutation in ['code','results','duplicate','no_output_lineage','wrong_report_count']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory() as d:
                run,case=capability_run(Path(d))
                if mutation=='code':(run/'task/work/fit.R').write_text('changed')
                elif mutation=='results':
                    p=run/'task/work/results.tsv';p.write_text(p.read_text().replace('2.0','9.0',1))
                elif mutation=='duplicate':
                    p=run/'task/work/results.tsv';p.write_text(p.read_text()+p.read_text().splitlines()[1]+'\n')
                elif mutation=='no_output_lineage':
                    p=run/'trace.json';trace=json.loads(p.read_text());trace[0]['observation'].pop('produced_files');p.write_text(json.dumps(trace))
                else:
                    p=run/'result.json';data=json.loads(p.read_text());data['report']['analysis']['n_up']=100;p.write_text(json.dumps(data))
                    p=run/'trace.json';trace=json.loads(p.read_text());trace[-1]['action']['report']=data['report'];p.write_text(json.dumps(trace))
                result=score(run,case)
                self.assertFalse(result['workflow_conformance'])
                if mutation=='wrong_report_count':self.assertFalse(result['reporting_pass'])
                else:self.assertFalse(result['execution_pass'])

    def test_outages_and_interrupted_attempts_remain_unresolved(self):
        score=self.scorer()
        with tempfile.TemporaryDirectory() as d:
            run,case=capability_run(Path(d));p=run/'result.json';data=json.loads(p.read_text())
            data['status']='transport_failure';p.write_text(json.dumps(data))
            self.assertIsNone(score(run,case)['workflow_conformance'])
            p.unlink();self.assertEqual(score(run,case)['status'],'interrupted')
            self.assertIsNone(score(run,case)['reference_agreement'])

    def test_runner_records_outputs_actually_created_by_execution(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'input').mkdir();work=root/'work';work.mkdir()
            (work/'fit.R').write_text('fixture');(work/'prewritten.tsv').write_text('not produced by this execution')
            def process(command,**kwargs):
                if command[1]=='run':(work/'results.tsv').write_text('actual external execution fixture output')
                return subprocess.CompletedProcess(command,0,'','')
            with patch('ai4de.tools.subprocess.run',side_effect=process):
                result=TaskTools(root/'input',work,{'container_image':'sha256:'+'a'*64,
                    'protocol':{'suite':'capability'}}).dispatch({'action':'run_code','path':'work/fit.R'})
            self.assertEqual(result.get('produced_files'),{'work/results.tsv':sha256_file(work/'results.tsv')})

    def test_successful_byte_identical_rerun_binds_results_to_final_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            run,case=capability_run(Path(tmp));work=run/'task/work';code=work/'fit.R';output=work/'results.tsv'
            code.write_text(code.read_text()+'# diagnostic comment\n')
            def process(command,**kwargs):
                if command[1]=='run':output.write_text(output.read_text())
                return subprocess.CompletedProcess(command,0,'','')
            with patch('ai4de.tools.subprocess.run',side_effect=process):
                observation=TaskTools(run/'task/input',work,{'container_image':'sha256:'+'a'*64,
                    'protocol':{'suite':'capability'}}).dispatch({'action':'run_code','path':'work/fit.R'})
            trace=json.loads((run/'trace.json').read_text())
            trace.insert(-1,{'action':{'action':'run_code','path':'work/fit.R'},'observation':observation})
            (run/'trace.json').write_text(json.dumps(trace))
            result=self.scorer()(run,case)
            self.assertTrue(result['execution_pass'],result.get('diagnostics'))
            self.assertTrue(result['workflow_conformance'])


if __name__=='__main__':unittest.main()
