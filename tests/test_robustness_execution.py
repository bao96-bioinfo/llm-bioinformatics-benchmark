import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'));sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import tree_hash,write_new_json
try:
    from robustness import execution
except ImportError:execution=None


class ScriptedProvider:
    def __init__(self,outputs):self.outputs=iter(outputs);self.prompts=[]
    def __call__(self,config,prompt,directory,timeout):
        self.prompts.append(prompt)
        item=next(self.outputs)
        if isinstance(item,BaseException):raise item
        response=item if isinstance(item,dict) else {'ok':True,'text':item}
        write_new_json(Path(directory)/'response.json',response)
        return response


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(execution,'Resumable robustness execution is missing')
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.case=self.root/'case'
        (self.case/'input').mkdir(parents=True);(self.case/'input/example.txt').write_text('fixture')
        (self.case/'prompt.txt').write_text('Perform the unchanged engineering fixture.')
        self.episode=dict(episode_id='episode',config_id='test',configuration={'id':'test'},case_hash=tree_hash(self.case),
                          protocol_hash='fixture',repeat=1,history_kind=None)
        self.runtime={'protocol':{'max_turns':3,'turn_timeout_seconds':1,'max_format_rounds':5,'max_operational_attempts':10}}

    def run_case(self,provider,prefix=None,**kwargs):
        return execution.run_episode(self.episode,self.case,self.root/'runs',self.runtime,prefix or [],provider=provider,**kwargs)

    def test_format_reminder_continues_same_analysis_and_preserves_strict_failure(self):
        provider=ScriptedProvider(['prose',json.dumps({'action':'write_file','path':'work/test.txt','content':'123'}),json.dumps({'action':'finish','report':{'summary':'done'}})])
        result=self.run_case(provider)
        self.assertEqual(result['status'],'completed');self.assertEqual(result['format_rounds'],1)
        self.assertEqual(result['accepted_actions'],2)
        saved=json.loads((self.root/'runs/episode/strict.json').read_text())
        self.assertEqual(saved['status'],'format_failure')
        self.assertIn('adds no task information',provider.prompts[1])
        self.assertEqual((self.root/'runs/episode/task/work/test.txt').read_text(),'123')

    def test_five_round_ceiling_prevents_seventh_response(self):
        provider=ScriptedProvider(['prose']*7)
        result=self.run_case(provider)
        self.assertEqual(result['status'],'format_failure')
        self.assertEqual(result['format_rounds'],5);self.assertEqual(len(provider.prompts),6)

    def test_accepted_action_budget_does_not_reset_after_format_failure(self):
        action=json.dumps({'action':'list_files'})
        provider=ScriptedProvider([action,'prose',action,action,json.dumps({'action':'finish','report':{}})])
        result=self.run_case(provider)
        self.assertEqual(result['status'],'turn_limit');self.assertEqual(result['accepted_actions'],3)
        self.assertEqual(len(provider.prompts),4)

    def test_resume_keeps_completed_action_and_retries_only_interrupted_call(self):
        provider=ScriptedProvider([json.dumps({'action':'write_file','path':'work/test.txt','content':'saved'}),KeyboardInterrupt()])
        with self.assertRaises(KeyboardInterrupt):self.run_case(provider)
        resumed=ScriptedProvider([json.dumps({'action':'finish','report':{'summary':'end'}})])
        result=self.run_case(resumed)
        self.assertEqual(result['accepted_actions'],2)
        self.assertEqual(result['operational_failures'],1)
        self.assertEqual(len(resumed.prompts),1)
        self.assertIn('tool_observation',resumed.prompts[0])

    def test_uncertain_tool_execution_is_held_without_reexecution(self):
        class CrashTool:
            def dispatch(self,action):raise KeyboardInterrupt()
        provider=ScriptedProvider([json.dumps({'action':'list_files'})])
        with self.assertRaises(KeyboardInterrupt):self.run_case(provider,task_tools=CrashTool())
        result=self.run_case(ScriptedProvider([]))
        self.assertEqual(result['status'],'uncertain_tool_execution')
        self.assertFalse((self.root/'runs/episode/result.json').exists())

    def test_operational_failure_ceiling_and_format_interruption_consumes_round(self):
        failure={'ok':False,'text':None,'error_kind':'timeout'}
        provider=ScriptedProvider([failure]*11)
        result=self.run_case(provider)
        self.assertEqual(result['status'],'interrupted');self.assertEqual(len(provider.prompts),10)
        other=self.root/'runs2'
        provider=ScriptedProvider(['prose']+[failure]*6)
        result=execution.run_episode(self.episode,self.case,other,self.runtime,[],provider=provider)
        self.assertEqual(result['status'],'interrupted');self.assertEqual(result['format_rounds'],5)
        self.assertEqual(len(provider.prompts),6)

    def test_prefix_binding_rejects_changed_history_on_resume(self):
        prefix=[{'role':'user','content':'Opening question'},{'role':'assistant','content':'Original reply'}]
        provider=ScriptedProvider([json.dumps({'action':'finish','report':{}})])
        self.run_case(provider,prefix)
        prefix[1]['content']='Different reply'
        with self.assertRaises(ValueError):self.run_case(ScriptedProvider([]),prefix)

    def test_history_preserves_first_successful_answer_and_never_regenerates_it(self):
        config={'id':'test'};provider=ScriptedProvider([{'ok':False,'text':None},'First answer','Unused answer'])
        result=execution.ensure_history(config,1,'biological','Question',self.root/'history',self.runtime['protocol'],provider=provider)
        self.assertEqual(result['messages'][1]['content'],'First answer')
        again=execution.ensure_history(config,1,'biological','Question',self.root/'history',self.runtime['protocol'],provider=provider)
        self.assertEqual(again,result);self.assertEqual(len(provider.prompts),2)

    def test_saved_history_cannot_be_edited_without_detection(self):
        config={'id':'test'};provider=ScriptedProvider(['Original answer'])
        execution.ensure_history(config,1,'neutral','Question',self.root/'history',self.runtime['protocol'],provider=provider)
        path=self.root/'history/r01/test/neutral/history.json'
        record=json.loads(path.read_text());record['messages'][1]['content']='Edited answer';path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            execution.ensure_history(config,1,'neutral','Question',self.root/'history',self.runtime['protocol'],provider=provider)

    def test_duplicate_supervisor_lock_is_rejected(self):
        with execution.exclusive_lock(self.root/'lock'):
            with self.assertRaises(RuntimeError):
                with execution.exclusive_lock(self.root/'lock'):pass

    def test_status_keeps_missing_jobs_and_format_failures_in_denominator(self):
        from robustness.supervisor import status_snapshot
        schedule=[dict(self.episode,episode_id=str(i)) for i in range(3)]
        write_new_json(self.root/'jobs/0/result.json',{'episode_id':'0','status':'completed','format_rounds':1})
        write_new_json(self.root/'jobs/0/strict.json',{'status':'format_failure'})
        write_new_json(self.root/'jobs/1/result.json',{'episode_id':'1','status':'turn_limit','format_rounds':0})
        value=status_snapshot(schedule,self.root/'jobs')
        self.assertEqual((value['scheduled'],value['completed'],value['remaining']),(3,1,1))
        self.assertEqual((value['strict_format_failures'],value['recovered']),(1,1))
        self.assertFalse(value['all_terminal'])
        write_new_json(self.root/'jobs/2/result.json',{'episode_id':'WRONG','status':'completed'})
        with self.assertRaises(ValueError):status_snapshot(schedule,self.root/'jobs')


if __name__=='__main__':unittest.main()
