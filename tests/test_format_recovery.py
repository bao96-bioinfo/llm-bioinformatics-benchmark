"""Continuation must not silently add task information or reset its budget."""
import contextlib
import importlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))


def module():
    if not (ROOT/'scripts/format_recovery.py').exists():
        raise AssertionError('Missing format-only continuation implementation')
    return importlib.import_module('format_recovery')


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj))


def fixture(root, status='format_failure', accepted=0):
    case=root/'case';case.mkdir()
    (case/'prompt.txt').write_text('Use the supplied inputs. Return JSON actions.')
    (case/'input').mkdir();(case/'input/counts.txt').write_text('unchanged input')
    episode={'episode_id':'e1','case_hash':'case','protocol_hash':'protocol',
             'order':1,'case_path':str(case),'configuration':{'id':'fixture','provider':'fixture'}}
    source=root/'original/e1';(source/'task/input').mkdir(parents=True)
    (source/'task/input/counts.txt').write_text('unchanged input')
    (source/'task/work').mkdir();(source/'task/work/earlier.txt').write_text('original work')
    messages=[{'role':'user','content':(case/'prompt.txt').read_text()}]
    trace=[]
    for i in range(accepted):
        action={'action':'list_files'};observation={'files':[]}
        messages.extend([{'role':'assistant','content':json.dumps(action)},
                         {'role':'user','content':json.dumps({'tool_observation':observation})}])
        trace.append({'turn':i+1,'action':action,'observation':observation})
    messages.append({'role':'assistant','content':'Next, write.\n{"action":"write_file","path":"work/next.txt","content":"new work"}'})
    save(source/'episode.json',episode)
    save(source/'result.json',{k:episode[k] for k in ('episode_id','case_hash','protocol_hash')} |
         {'status':status,'report':None,'private_test_sentinel':'NEVER_IN_MODEL_PROMPT'})
    save(source/'transcript.json',messages);save(source/'trace.json',trace)
    baseline={'episode_id':'e1','order':1,'path':str(source),'status':status}
    runtime={'protocol':{'max_turns':32,'turn_timeout_seconds':600}}
    return episode,baseline,runtime


def model_responses(responses, prompts):
    iterator=iter(responses)
    def invoke(configuration,prompt,directory,timeout):
        prompts.append(prompt)
        response=next(iterator)
        result=response if isinstance(response,dict) else {'ok':True,'text':response}
        save(directory/'response.json',result)
        return result
    return invoke


class FormatRecoveryTests(unittest.TestCase):
    def test_infrastructure_failure_on_last_action_is_not_eligible_for_empty_rounds(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root,accepted=31);rec=root/'recovery'
            (Path(base['path'])/'task/work/analysis.R').write_text('print(1)')
            job=mod.inspect_chain(episode,base,rec);dest=mod.reserve_round(job,rec,'policy')
            with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses([
                '{"action":"run_code","path":"work/analysis.R"}'],[])), \
                 patch.object(mod.TaskTools,'_run',return_value={'infrastructure_error':'code_launch_error','returncode':None}):
                result=mod.continue_episode(episode,Path(job['source']),dest,runtime,{})
            self.assertEqual(result['status'],'infrastructure_failure')
            job=mod.inspect_chain(episode,base,rec)
            self.assertFalse(job['eligible'])
            self.assertTrue(job['action_budget_exhausted'])
            self.assertEqual(job['selected']['status'],'infrastructure_failure')
            with self.assertRaises(ValueError):mod.reserve_round(job,rec,'policy')
            self.assertFalse((rec/'attempts/e1/0002').exists())

    def test_resume_preserves_history_and_executes_only_resubmitted_action(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root,accepted=2)
            source=Path(base['path']);before=mod.tree_hash(source);prompts=[]
            messages=json.loads((source/'transcript.json').read_text())
            with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses([
                '{"action":"write_file","path":"work/next.txt","content":"new work"}',
                '{"action":"finish","report":{"answer":"done"}}'],prompts)):
                result=mod.continue_episode(episode,source,root/'round',runtime,{'id':'test'})
            destination=root/'round/e1'
            self.assertEqual(result['status'],'completed')
            self.assertEqual((destination/'task/work/next.txt').read_text(),'new work')
            self.assertFalse((source/'task/work/next.txt').exists())
            self.assertEqual(mod.tree_hash(source),before)
            first=json.loads(prompts[0].split('\n',1)[1])
            self.assertEqual(first[:-1],messages)
            self.assertEqual(first[-1],{'role':'user','content':mod.FORMAT_MESSAGE})
            self.assertNotIn('NEVER_IN_MODEL_PROMPT',prompts[0])
            trace=json.loads((destination/'trace.json').read_text())
            self.assertEqual([t['turn'] for t in trace],[1,2,3,4])
            self.assertEqual(trace[2]['action']['action'],'write_file')
            (destination/'task/work/earlier.txt').write_text('independent new bytes')
            self.assertEqual((source/'task/work/earlier.txt').read_text(),'original work')

    def test_invalid_response_is_not_extracted_or_executed(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root);prompts=[]
            with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses([
                'Here it is: {"action":"write_file","path":"work/leaked.txt","content":"bad"}'],prompts)):
                result=mod.continue_episode(episode,Path(base['path']),root/'round',runtime,{})
            self.assertEqual(result['status'],'format_failure')
            self.assertFalse((root/'round/e1/task/work/leaked.txt').exists())
            self.assertEqual(json.loads((root/'round/e1/trace.json').read_text()),[])

    def test_remaining_action_slots_are_not_reset(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root,accepted=31);prompts=[]
            with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses([
                '{"action":"list_files"}'],prompts)):
                result=mod.continue_episode(episode,Path(base['path']),root/'round',runtime,{})
            self.assertEqual(result['status'],'turn_limit')
            self.assertEqual(len(prompts),1)
            self.assertEqual(len(json.loads((root/'round/e1/trace.json').read_text())),32)

    def test_five_rounds_are_total_not_reset_after_restart(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root);recovery=root/'recovery'
            for index in range(1,6):
                job=mod.inspect_chain(episode,base,recovery)
                self.assertTrue(job['eligible'])
                dest=mod.reserve_round(job,recovery,'policy')
                self.assertEqual(dest.name,f'{index:04d}')
                with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses(['Still not JSON'],[])):
                    mod.continue_episode(episode,Path(job['source']),dest,runtime,{})
            job=mod.inspect_chain(episode,base,recovery)
            self.assertFalse(job['eligible'])
            self.assertEqual(job['rounds_used'],5)
            self.assertEqual(job['selected']['status'],'format_failure')
            with self.assertRaisesRegex(ValueError,'eligible|budget'):
                mod.reserve_round(job,recovery,'policy')
            self.assertFalse((recovery/'attempts/e1/0006').exists())

    def test_completed_baseline_and_first_completed_continuation_are_not_retried(self):
        mod=module()
        for initial in ('completed','format_failure'):
            with self.subTest(initial=initial),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);episode,base,runtime=fixture(root,status=initial);rec=root/'recovery'
                if initial=='format_failure':
                    job=mod.inspect_chain(episode,base,rec);dest=mod.reserve_round(job,rec,'policy')
                    with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses(['{"action":"finish","report":{}}'],[])):
                        mod.continue_episode(episode,Path(job['source']),dest,runtime,{})
                job=mod.inspect_chain(episode,base,rec)
                self.assertFalse(job['eligible']);self.assertEqual(job['selected']['status'],'completed')
                with self.assertRaises(ValueError):mod.reserve_round(job,rec,'policy')

    def test_source_mutation_is_rejected(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root);rec=root/'recovery'
            mod.reserve_round(mod.inspect_chain(episode,base,rec),rec,'policy')
            (Path(base['path'])/'task/work/earlier.txt').write_text('tampered')
            with self.assertRaisesRegex(ValueError,'changed'):
                mod.inspect_chain(episode,base,rec)

    def test_interrupted_round_consumes_budget_and_discards_partial_workspace(self):
        mod=module()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);episode,base,runtime=fixture(root);rec=root/'recovery'
            first=mod.reserve_round(mod.inspect_chain(episode,base,rec),rec,'policy')
            partial=first/'e1/task/work';partial.mkdir(parents=True)
            (partial/'uncommitted.txt').write_text('partial execution')
            job=mod.inspect_chain(episode,base,rec)
            self.assertEqual(job['rounds_used'],1);self.assertEqual(job['source'],base['path'])
            self.assertEqual(job['selected']['status'],'interrupted')
            second=mod.reserve_round(job,rec,'policy')
            with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=model_responses(['{"action":"finish","report":{}}'],[])):
                mod.continue_episode(episode,Path(job['source']),second,runtime,{})
            self.assertFalse((second/'e1/task/work/uncommitted.txt').exists())
            self.assertEqual((partial/'uncommitted.txt').read_text(),'partial execution')

    def test_invalid_source_identity_or_modified_inputs_prevent_model_calls(self):
        mod=module()
        for target in ('identity','inputs','prompt'):
            with self.subTest(target=target),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);episode,base,runtime=fixture(root);source=Path(base['path'])
                if target=='identity':save(source/'episode.json',episode|{'episode_id':'wrong'})
                elif target=='inputs':(source/'task/input/counts.txt').write_text('wrong')
                else:
                    messages=json.loads((source/'transcript.json').read_text());messages[0]['content']='new guidance'
                    save(source/'transcript.json',messages)
                with patch.object(mod,'validate_launch'),patch.object(mod,'call_model',side_effect=AssertionError('must not call')):
                    with self.assertRaises(ValueError):mod.continue_episode(episode,source,root/'round',runtime,{})


def supervisor():
    if not (ROOT/'scripts/recover_capability_formats.py').exists():
        raise AssertionError('Missing format recovery supervisor')
    return importlib.import_module('recover_capability_formats')


@contextlib.contextmanager
def supervisor_fixture(mod, root, repeated_failure=False):
    episode,base,runtime=fixture(root)
    original=Path(base['path']).parent
    second=episode|{'episode_id':'e2','order':2}
    completed=original/'e2'
    save(completed/'episode.json',second)
    save(completed/'result.json',{k:second[k] for k in ('episode_id','case_hash','protocol_hash')}|{'status':'completed'})
    baseline=root/'baseline/selection.json'
    save(baseline,{'episodes':[base,{'episode_id':'e2','order':2,'path':str(completed),'status':'completed'}]})
    batch=root/'batch';save(batch/'manifest.json',{})
    runtime_file=root/'runtime.json';save(runtime_file,{})
    save(original/'batch.json',{'batch':str(batch),'manifest_sha256':mod.sha256_file(batch/'manifest.json'),
                              'runtime_sha256':mod.sha256_file(runtime_file)})
    args=SimpleNamespace(batch=batch,runtime=runtime_file,primary=original,baseline=baseline,
                         recovery=root/'recovery',output=root/'output',execute=True,retry_seconds=1)
    release={'schedule':[episode,second],'protocol':runtime['protocol']}
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(mod,'load_release',return_value=release))
        stack.enter_context(patch.object(mod,'load_verified_runtime',return_value={}))
        stack.enter_context(patch.object(mod,'active_writers',return_value=[]))
        stack.enter_context(patch.object(mod,'active_containers',return_value=[]))
        stack.enter_context(patch.object(mod,'preflight',return_value={'records':[{'status':'ready'}]}))
        stack.enter_context(patch.object(mod,'validate_launch'))
        core=module();stack.enter_context(patch.object(core,'validate_launch'))
        prompts=[]
        responses=['Invalid']*5 if repeated_failure else ['{"action":"finish","report":{}}']
        stack.enter_context(patch.object(core,'call_model',side_effect=model_responses(responses,prompts)))
        stack.enter_context(patch.object(mod,'export_results',side_effect=lambda r,b,p,o,j:mod.progress_counts(j)))
        yield args,release,prompts


class FormatSupervisorTests(unittest.TestCase):
    def test_preflight_source_mutation_is_rejected_and_binding_persists(self):
        mod=supervisor()
        for target in ('transcript','workspace'):
            with self.subTest(target=target),tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
                def mutate(*a,**kw):
                    if target=='transcript':
                        path=args.primary/'e1/transcript.json';messages=json.loads(path.read_text())
                        messages.append({'role':'user','content':'EXTRA SCIENTIFIC GUIDANCE'})
                        save(path,messages)
                    else:(args.primary/'e1/task/work/earlier.txt').write_text('EXTRA SCIENTIFIC GUIDANCE')
                    return {'records':[{'status':'ready'}]}
                with patch.object(mod,'preflight',side_effect=mutate):
                    with self.assertRaisesRegex(ValueError,'changed'):
                        mod.recover(args)
                self.assertEqual(prompts,[]);self.assertFalse((args.recovery/'attempts').exists())
                # Restart must not adopt the modified source as a new baseline.
                with self.assertRaisesRegex(ValueError,'changed'):
                    mod.recover(args)
                self.assertEqual(prompts,[])

    def test_frozen_software_drift_after_preflight_prevents_first_model_call(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            drift=False
            def verify(*a,**kw):
                if drift:raise ValueError('Frozen software changed')
                return release
            def mutate(*a,**kw):
                nonlocal drift
                drift=True
                return {'records':[{'status':'ready'}]}
            with patch.object(mod,'load_release',side_effect=verify),patch.object(mod,'preflight',side_effect=mutate):
                with self.assertRaisesRegex(ValueError,'software changed'):
                    mod.recover(args)
            self.assertEqual(prompts,[]);self.assertFalse((args.recovery/'attempts').exists())

    def test_supervisor_uses_five_rounds_then_stops_without_touching_completed_case(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp),True) as (args,release,prompts):
            before=module().tree_hash(args.primary)
            result=mod.recover(args)
            self.assertEqual(result['n_completed'],1);self.assertEqual(result['n_format_failure'],1)
            self.assertEqual(result['n_remaining'],0);self.assertEqual(result['n_budget_exhausted'],1)
            self.assertEqual(len(prompts),5)
            # The shared lock is a control file; all original episode trees stay unchanged.
            self.assertFalse((args.recovery/'attempts/e2').exists())
            self.assertEqual(json.loads((args.primary/'e1/result.json').read_text())['status'],'format_failure')
            count=len(prompts);mod.recover(args)
            self.assertEqual(len(prompts),count)

    def test_supervisor_stops_after_first_completion_without_scoring_selection(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            result=mod.recover(args)
            self.assertEqual(result['n_completed'],2);self.assertEqual(result['n_recovered'],1)
            self.assertEqual(result['n_remaining'],0);self.assertEqual(len(prompts),1)
            self.assertFalse((args.recovery/'attempts/e1/0002').exists())

    def test_baseline_duplicate_or_missing_ids_are_rejected(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            records=json.loads(args.baseline.read_text())['episodes']
            for altered in (records[:1],[records[0],records[0]]):
                save(args.baseline,{'episodes':altered})
                with self.assertRaisesRegex(ValueError,'schedule|identit|duplicate'):
                    mod.load_baseline(release,args.baseline)
            self.assertEqual(prompts,[])

    def test_preflight_runtime_change_prevents_reservation_and_calls(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            def changed(*a,**kw):
                args.runtime.write_text('{"changed":true}')
                return {'records':[{'status':'ready'}]}
            with patch.object(mod,'preflight',side_effect=changed):
                with self.assertRaisesRegex(ValueError,'binding|changed'):
                    mod.recover(args)
            self.assertEqual(prompts,[]);self.assertFalse((args.recovery/'attempts').exists())

    def test_lock_contender_does_not_modify_status(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            save(args.recovery/'status.json',{'status':'running'})
            with mod.exclusive_lock(args.primary/'.completion.lock'):
                with self.assertRaisesRegex(RuntimeError,'already'):
                    mod.recover(args)
            self.assertEqual(json.loads((args.recovery/'status.json').read_text()),{'status':'running'})
            self.assertEqual(prompts,[])

    def test_failed_export_can_retry_without_new_model_calls(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            with patch.object(mod,'export_results',side_effect=RuntimeError('plot failed')):
                with self.assertRaisesRegex(RuntimeError,'plot failed'):mod.recover(args)
            result=mod.recover(args)
            self.assertEqual(result['n_completed'],2);self.assertEqual(len(prompts),1)

    def test_reporter_does_not_use_old_receipt_for_new_recovery(self):
        reporter=importlib.import_module('schedule_capability_reports')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            save(root/'results/capability/complete-001/completion.json',
                 {'status':'complete_terminal_outcomes','n_terminal_outcomes':780})
            with patch.object(reporter,'ROOT',root),patch.object(reporter,'RECEIPT',root/'results/capability/complete-001/completion.json'):
                self.assertTrue(reporter.completed())
                self.assertFalse(reporter.completed('format-recovery'))
                save(root/'results/capability/format-recovery-001/completion.json',
                     {'status':'finished_format_recovery','n_scheduled':780,'n_remaining':0,'n_completed':779})
                self.assertTrue(reporter.completed('format-recovery'))
                self.assertIn('format-recovery-001/status.json',reporter.message(phase='format-recovery'))

    def test_export_rejects_duplicate_or_incomplete_selection_before_scoring(self):
        mod=supervisor()
        actual=mod.export_results
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            baseline=mod.load_baseline(release,args.baseline)
            jobs=[module().inspect_chain(e,baseline[e['episode_id']],args.recovery) for e in release['schedule']]
            # Terminal fixture, but one episode is duplicated and the other omitted.
            invalid=[jobs[1],jobs[1]]
            # Use the actual exporter rather than the fixture's lightweight end-of-loop substitute.
            with self.assertRaisesRegex(ValueError,'identit|schedule|duplicate'):
                actual(release,baseline,args.recovery,args.output,invalid)
            self.assertFalse(args.output.exists())

    def test_existing_completion_receipt_is_verified_not_blindly_returned(self):
        mod=supervisor()
        with tempfile.TemporaryDirectory() as tmp,supervisor_fixture(mod,Path(tmp)) as (args,release,prompts):
            save(args.output/'completion.json',{'status':'finished_format_recovery','n_completed':780})
            with self.assertRaisesRegex(ValueError,'receipt|completion'):
                mod.recover(args)
            self.assertEqual(prompts,[])


if __name__=='__main__':unittest.main()
