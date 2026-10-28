"""Paired, append-only human/self-review trajectories with two explicit checkpoints."""
import json
from pathlib import Path
import shutil

from .artifacts import digest, sha256_file, tree_hash, write_new_json, utc_now
from .providers import call_model
from .runner import validate_action, validate_launch
from .review_workflow import validate_review, validate_roster, validate_exposures, person_key
from .tools import TaskTools

ARMS=('self_review','expert')
STAGES=('design_revision','draft','final')


def runtime_identity(runtime):
    return {'container_image':runtime['container_image'],'probe_sha256':runtime['runtime_probe']['sha256'],
            'code_timeout_seconds':runtime.get('code_timeout_seconds',600)}


def build_supervision_schedule(protocol,eligibilities,supervision_protocol,condition_id='a_no_script'):
    from .protocol import build_schedule
    selected=[{**study,'cases':[c for c in study['cases'] if c['condition_id']==condition_id]} for study in eligibilities]
    if any(not study['cases'] for study in selected):raise ValueError('Every supervision study needs its declared eligible analysis case')
    episodes=build_schedule(protocol,selected,protocol['seed'])
    rows=[]
    for episode in episodes:
        if episode['repeat']<=supervision_protocol['repetitions']:
            rows.append({**episode,'episode':episode,'pair_id':digest({'episode':episode,'supervision':supervision_protocol})[:24],
                         'supervision_protocol_hash':digest(supervision_protocol)})
    return rows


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


def validate_stage_chains(root,pair):
    """An intact file seal is insufficient: bind every stage to its trajectory."""
    root=Path(root);case=Path(pair['episode']['case_path'])
    if pair['pair_id']!=digest({'episode':pair['episode'],'supervision':pair['supervision_protocol']})[:24]:
        raise ValueError('Pair identity differs from the scheduled episode/protocol')
    if tree_hash(case)!=pair['episode']['case_hash']:raise ValueError('Supervision source case changed')
    input_hash=tree_hash(case/'input');protocol_hash=digest(pair['supervision_protocol'])
    def check(path,stage,parent_hash,arm):
        result,sealed=read_stage(path)
        if (result.get('pair_id')!=pair['pair_id'] or result.get('stage')!=stage or result.get('arm')!=arm
                or result.get('parent_hash')!=parent_hash or result.get('supervision_protocol_hash')!=protocol_hash
                or result.get('input_hash')!=input_hash or tree_hash(path/'task/input')!=input_hash):
            raise ValueError('Stage identity, parent, protocol or inputs differ from the preserved trajectory')
        return result,sealed
    shared,shared_hash=check(root/'shared','design',None,None)
    arms=root/'arms'
    if arms.exists() and any(p.name not in ARMS for p in arms.iterdir()):raise ValueError('Unknown saved supervision arm')
    for arm in ARMS:
        parent_hash=shared_hash;previous=shared;gap=False
        for stage in STAGES:
            path=arms/arm/stage
            if not path.exists():gap=True;continue
            if gap or previous['status']!='completed':raise ValueError('Stage follows a missing or failed parent')
            previous,parent_hash=check(path,stage,parent_hash,arm)
    return True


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
            'supervision_protocol_hash':digest(pair['supervision_protocol']),'arm':None if stage=='design' else root.parent.name}
    write_new_json(root/'result.json',result);write_new_json(root/'seal.json',{'sha256':content_hash(root)})
    return result


def start_pair(episode,case_path,output,runtime,supervision_protocol,execute=False):
    validate_launch(episode,case_path,runtime)
    if supervision_protocol.get('arms')!=list(ARMS) or supervision_protocol.get('checkpoints')!=['design','draft']:
        raise ValueError('Unsupported supervision protocol')
    if supervision_protocol.get('revisions_per_checkpoint')!=1:raise ValueError('Exactly one revision per checkpoint required')
    pair={'pair_id':digest({'episode':episode,'supervision':supervision_protocol})[:24],
          'episode':episode,'supervision_protocol':supervision_protocol,'created_at':utc_now(),
          'runtime_identity':runtime_identity(runtime)}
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
    if runtime is not None:
        validate_launch(pair['episode'],pair['episode']['case_path'],runtime)
        if pair['runtime_identity']!=runtime_identity(runtime):raise ValueError('Paired arms must retain the same verified analysis runtime and action allowance')
    validate_stage_chains(root,pair)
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
            if checkpoint=='draft':
                design_feedback=json.loads((root/'arms/expert/design_revision/feedback.json').read_text())
                if person_key(validated['reviewer_id'])!=person_key(design_feedback['reviewer_id']):
                    raise ValueError('One supervisor must perform both checkpoints of a trajectory')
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


def materialize_arm(root,arm,output,preserve_episode_id=False):
    """Create a new scoring view; original stages remain immutable and hash-bound."""
    root,output=Path(root),Path(output);pair=load_pair(root)
    if arm not in ARMS:raise ValueError('Unknown supervision arm')
    stages=[root/'shared']+[root/'arms'/arm/s for s in STAGES]
    records=[];trace=[];transcript=None;previous_hash=None;feedback=[]
    for stage in stages:
        record,stage_hash=read_stage(stage)
        if record['parent_hash']!=previous_hash:raise ValueError('Parent stage hash differs from preserved trajectory')
        if record['status']!='completed':raise ValueError('Incomplete trajectory cannot be materialized as a completed output')
        records.append({'stage':record['stage'],'sha256':stage_hash});previous_hash=stage_hash
        trace.extend(json.loads((stage/'trace.json').read_text()));transcript=json.loads((stage/'transcript.json').read_text())
        if (stage/'feedback.json').exists():feedback.append(json.loads((stage/'feedback.json').read_text()))
    output.mkdir(parents=True,exist_ok=False)
    shutil.copytree(stages[-1]/'task',output/'task')
    episode={**pair['episode'],'episode_id':pair['episode']['episode_id'] if preserve_episode_id else pair['pair_id']+'-'+arm,
             'supervision_pair_id':pair['pair_id'],'supervision_arm':arm}
    write_new_json(output/'episode.json',episode);write_new_json(output/'trace.json',trace);write_new_json(output/'transcript.json',transcript)
    write_new_json(output/'result.json',{'episode_id':episode['episode_id'],'status':'completed','report':record['report'],
                                      'case_hash':episode['case_hash'],'protocol_hash':episode['protocol_hash']})
    write_new_json(output/'trajectory.json',{'pair_id':pair['pair_id'],'arm':arm,'stages':records,
        'active_seconds':sum(r['active_seconds'] for r in feedback),'takeover':any(r['takeover'] for r in feedback),
        'overrun':any(r['time_allowance_exceeded'] for r in feedback),
        'shared_model_calls':len(list((root/'shared/turns').glob('*'))),
        'arm_model_calls':sum(len(list((s/'turns').glob('*'))) for s in stages[1:])})
    return output


def run_self_review_episode(episode,case_path,output_root,runtime):
    """Run a supplementary condition through both fixed self-review checkpoints."""
    if runtime['protocol'].get('suite')!='supplementary' or episode.get('execution_workflow')!='self_review':
        raise ValueError('Supplementary execution requires a frozen self-review schedule')
    supervision_protocol=episode.get('self_review_protocol')
    if not isinstance(supervision_protocol,dict):raise ValueError('Schedule lacks its saved self-review stage policy')
    output_root=Path(output_root);root=output_root/episode['episode_id']
    trajectory=output_root/'.trajectories'/episode['episode_id']
    if root.exists() or trajectory.exists():raise FileExistsError('Original self-review attempt is preserved; no automatic retry')
    result=start_pair(episode,case_path,trajectory,runtime,supervision_protocol,execute=True)
    for _ in STAGES:
        if result['status']!='completed':break
        result=advance_pair(trajectory,'self_review',runtime,[],[],execute=True)
    if result['status']=='completed':
        materialize_arm(trajectory,'self_review',root,preserve_episode_id=True)
        record=json.loads((root/'result.json').read_text())
    else:
        root.mkdir(parents=True,exist_ok=False);write_new_json(root/'episode.json',episode)
        record={'episode_id':episode['episode_id'],'status':result['status'],'error':result.get('error'),
                'stage':result['stage'],'case_hash':episode['case_hash'],'protocol_hash':episode['protocol_hash']}
        write_new_json(root/'result.json',record)
    write_new_json(root/'runtime.json',{k:v for k,v in runtime.items() if k!='preflight'})
    return record
