"""Paired, append-only human/self-review trajectories with two explicit checkpoints."""
import json
from pathlib import Path
import shutil

from .artifacts import digest, sha256_file, tree_hash, write_new_json, utc_now
from .providers import call_model
from .runner import validate_action, validate_launch
from .review_workflow import validate_review, validate_roster, validate_exposures
from .tools import TaskTools

ARMS=('self_review','expert')
STAGES=('design_revision','draft','final')


def content_hash(root):
    root=Path(root)
    files={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('Symlink in immutable supervision stage')
        if p.is_file() and p!=root/'seal.json':files[p.relative_to(root).as_posix()]=sha256_file(p)
    return digest(files)


def read_stage(root):
    root=Path(root)
    seal=json.loads((root/'seal.json').read_text())
    if seal['sha256']!=content_hash(root):raise ValueError('Supervision stage changed after completion')
    return json.loads((root/'result.json').read_text()),seal['sha256']


def run_stage(pair, stage, root, parent, instruction, runtime, feedback=None):
    """One bounded revision/analysis opportunity; never silently repair or retry."""
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    if parent:
        parent=Path(parent);previous,parent_hash=read_stage(parent)
        if previous['status']!='completed':raise ValueError('Cannot continue an incomplete parent stage')
        messages=json.loads((parent/'transcript.json').read_text())
        shutil.copytree(parent/'task',root/'task')
    else:
        parent_hash=None;messages=[{'role':'user','content':(Path(pair['episode']['case_path'])/'prompt.txt').read_text()}]
        shutil.copytree(Path(pair['episode']['case_path'])/'input',root/'task/input')
        (root/'task/work').mkdir()
    if feedback is not None:write_new_json(root/'feedback.json',feedback)
    messages.append({'role':'user','content':instruction})
    tool=TaskTools(root/'task/input',root/'task/work',runtime)
    status,error,report='turn_limit',None,None;trace=[];started=utc_now()
    allowed={'list_files','read_file'} if stage in ('design','design_revision') else {'list_files','read_file','write_file','run_code'}
    for turn in range(1,pair['supervision_protocol']['stage_turn_limits'][stage]+1):
        response=call_model(pair['episode']['configuration'],
            'Continue this public task transcript. Return only the next JSON action.\n'+json.dumps(messages,ensure_ascii=False),
            root/'turns'/f'{turn:03d}',runtime['protocol']['turn_timeout_seconds'])
        if not response['ok']:status,error='transport_failure',response;break
        text=response['text'];messages.append({'role':'assistant','content':text})
        try:action=validate_action(text)
        except ValueError as exc:status,error='format_failure',str(exc);break
        if action['action']=='finish':
            report,status=action['report'],'completed';trace.append({'turn':turn,'action':action});break
        if action['action'] not in allowed:
            status,error='protocol_deviation','This checkpoint does not permit code execution or writing';break
        try:observation=tool.dispatch(action)
        except (ValueError,OSError) as exc:observation={'error':type(exc).__name__,'message':str(exc)}
        trace.append({'turn':turn,'action':action,'observation':observation})
        write_new_json(root/'turns'/f'{turn:03d}'/'tool.json',trace[-1])
        messages.append({'role':'user','content':json.dumps({'tool_observation':observation})})
        if observation.get('infrastructure_error'):status,error='infrastructure_failure',observation;break
    write_new_json(root/'report.json',report)
    write_new_json(root/'transcript.json',messages);write_new_json(root/'trace.json',trace)
    result={'status':status,'stage':stage,'parent_hash':parent_hash,'started_at':started,'finished_at':utc_now(),
            'report':report,'error':error,'pair_id':pair['pair_id'],'input_hash':tree_hash(root/'task/input'),
            'supervision_protocol_hash':digest(pair['supervision_protocol'])}
    write_new_json(root/'result.json',result);write_new_json(root/'seal.json',{'sha256':content_hash(root)})
    return result


def start_pair(episode,case_path,output,runtime,supervision_protocol,execute=False):
    validate_launch(episode,case_path,runtime)
    if supervision_protocol.get('arms')!=list(ARMS) or supervision_protocol.get('checkpoints')!=['design','draft']:
        raise ValueError('Unsupported supervision protocol')
    if supervision_protocol.get('revisions_per_checkpoint')!=1:raise ValueError('Exactly one revision per checkpoint required')
    pair={'pair_id':digest({'episode':episode,'supervision':supervision_protocol})[:24],
          'episode':episode,'supervision_protocol':supervision_protocol,'created_at':utc_now()}
    if not execute:return {'status':'dry_run',**pair}
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    write_new_json(output/'pair.json',pair)
    write_new_json(output/'pair_seal.json',{'sha256':sha256_file(output/'pair.json')})
    return run_stage(pair,'design',output/'shared',None,
        'DESIGN CHECKPOINT. Inspect inputs and propose the biological unit, inclusion criteria, statistical design, '
        'contrast, multiplicity family, reporting rule and limitations. Do not run code or fit results yet. '
        'Finish with a report object containing your design proposal. You will receive one design-review opportunity before analysis.',runtime)


def load_pair(root,runtime=None):
    root=Path(root)
    if json.loads((root/'pair_seal.json').read_text())['sha256']!=sha256_file(root/'pair.json'):raise ValueError('Pair specification changed')
    pair=json.loads((root/'pair.json').read_text())
    if runtime is not None:validate_launch(pair['episode'],pair['episode']['case_path'],runtime)
    read_stage(root/'shared')
    return pair


def checkpoint_task(root,arm,checkpoint):
    root=Path(root);pair=load_pair(root)
    if arm!='expert' or checkpoint not in ('design','draft'):raise ValueError('Unknown expert checkpoint')
    stage=root/'shared' if checkpoint=='design' else root/'arms'/arm/'draft'
    result,stage_hash=read_stage(stage)
    if result['status']!='completed':raise ValueError('Incomplete checkpoint cannot be reviewed')
    files={'checkpoint/report.json':sha256_file(stage/'report.json')}
    for sub in ('input','work'):
        for p in sorted((stage/'task'/sub).rglob('*')):
            if p.is_symlink():raise ValueError('Symlink in checkpoint')
            if p.is_file():files[f'{sub}/'+p.relative_to(stage/'task'/sub).as_posix()]=sha256_file(p)
    task={'schema_version':1,'study_id':pair['episode']['study_id'],'kind':'supervision','checkpoint':checkpoint,
          'task_id':digest({'pair':pair['pair_id'],'checkpoint':checkpoint})[:24],
          'files':files,'allowed_sources':sorted(files),'active_seconds_allowance':pair['supervision_protocol']['expert_active_seconds_per_checkpoint']}
    # The visible artifact hash excludes model identity but binds every visible file and stage.
    task['artifact_hash']=digest({'study_id':task['study_id'],'task_id':task['task_id'],'files':files})
    return task


def advance_pair(root,arm,runtime,assignments,exposures,feedback=None,execute=False):
    root=Path(root);pair=load_pair(root,runtime)
    if arm not in ARMS:raise ValueError('Unknown arm')
    validate_roster(assignments,{r['study_id'] for r in assignments},require_complete=False)
    validate_exposures(assignments,exposures)
    previous=root/'shared'
    initial,_=read_stage(previous)
    if initial['status']!='completed':return {'status':'parent_failed','parent_status':initial['status']}
    for stage in STAGES:
        target=root/'arms'/arm/stage
        if target.exists():
            prior,_=read_stage(target)
            if prior['status']!='completed':return {'status':'parent_failed','parent_status':prior['status'],'stage':stage}
            previous=target;continue
        checkpoint={'design_revision':'design','final':'draft'}.get(stage)
        validated=None
        if arm=='expert' and checkpoint:
            task=checkpoint_task(root,arm,checkpoint)
            if feedback is None:return {'status':'awaiting_feedback','task':task}
            validated=validate_review(feedback,task,assignments,pair['supervision_protocol']['expert_active_seconds_per_checkpoint'])
            if validated['decision']=='unresolved':return {'status':'unresolved_feedback','task':task}
            instruction='EXPERT '+checkpoint.upper()+' REVIEW (one revision):\n'+json.dumps(
                {'feedback':validated['feedback'],'source_citations':validated['source_citations']})
        else:
            if feedback is not None:raise ValueError('Feedback is stale or not applicable to this stage')
            instruction=('SELF REVIEW (one revision). Critique and revise your '+checkpoint+' using only the supplied evidence.'
                         if checkpoint else 'ANALYSIS STAGE. Execute the revised plan with the task tools and return a draft report with all requested claims, evidence paths and limitations.')
        if stage=='design_revision':instruction+=' Return the revised design; do not fit data or write code yet.'
        if stage=='final':instruction+=' Return the final report under the original output contract. You may inspect or correct the analysis within this one revision.'
        if not execute:return {'status':'ready_to_advance','stage':stage,'arm':arm}
        return run_stage(pair,stage,target,previous,instruction,runtime,validated)
    if feedback is not None:raise ValueError('Completed trajectory cannot consume another feedback response')
    return {'status':'completed','arm':arm}
