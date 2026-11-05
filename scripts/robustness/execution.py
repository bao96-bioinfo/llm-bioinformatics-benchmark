"""Append-only calls and action receipts with bounded format-only continuations."""
from contextlib import contextmanager
import copy
import fcntl
import json
from pathlib import Path
import shutil

from ai4de.artifacts import digest, tree_hash, utc_now, write_new_json
from ai4de.providers import call_model
from ai4de.runner import validate_action
from ai4de.tools import TaskTools
from .release import read_json

FORMAT_MESSAGE=('This message clarifies response formatting only; it adds no task information. '
    'Continue using the unchanged task and information already in this transcript. Return exactly one valid JSON '
    'action object per response, with no introductory text, explanation, markdown fence, or trailing text. '
    'If your preceding response contained a JSON action that was rejected for formatting, resend that same action '
    'without the surrounding prose. It has not been executed. Use this format for every remaining response. '
    'The available actions and their requirements are unchanged. No additional scientific clarification is available.')


@contextmanager
def exclusive_lock(path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+') as stream:
        try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise RuntimeError('An existing supervisor owns this experiment')
        try:yield
        finally:fcntl.flock(stream,fcntl.LOCK_UN)


def bind(path,value):
    if Path(path).exists():
        if read_json(path)!=value:raise ValueError('Immutable binding changed: '+str(path))
    else:write_new_json(path,value)


def atomic_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');temp.replace(path)


def ensure_history(config,repeat,kind,question,root,protocol,provider=call_model):
    root=Path(root)/f'r{repeat:02d}'/config['id']/kind
    binding=dict(configuration=config,repeat=repeat,kind=kind,question=question)
    bind(root/'binding.json',binding)
    if (root/'history.json').exists():
        saved=read_json(root/'history.json')
        successful=[]
        for path in sorted((root/'attempts').glob('*/response.json')):
            response=read_json(path)
            if response.get('ok') and isinstance(response.get('text'),str):successful.append((int(path.parent.name),response))
        if not successful:raise ValueError('History has no successful source response')
        attempt,response=successful[0]
        expected=[dict(role='user',content=question),dict(role='assistant',content=response['text'])]
        if (any(saved.get(k)!=v for k,v in binding.items()) or saved.get('attempt')!=attempt
            or saved.get('response_sha256')!=digest(response) or saved.get('messages')!=expected):
            raise ValueError('Saved history differs from its first successful source response')
        return saved
    maximum=protocol['max_operational_attempts']
    for attempt in range(1,maximum+1):
        directory=root/'attempts'/f'{attempt:02d}'
        if (directory/'response.json').exists():response=read_json(directory/'response.json')
        elif directory.exists():
            # A reserved but unfinalized call consumes an operational attempt.
            response={'ok':False,'error_kind':'interrupted_history_call','text':None}
            bind(directory/'interruption.json',response)
        else:
            write_new_json(directory/'reservation.json',dict(at=utc_now(),binding_hash=digest(binding)))
            response=provider(config,question,directory,protocol['turn_timeout_seconds'])
            if not (directory/'response.json').exists():write_new_json(directory/'response.json',response)
        if response.get('ok') and isinstance(response.get('text'),str):
            record=dict(**binding,messages=[dict(role='user',content=question),dict(role='assistant',content=response['text'])],
                        attempt=attempt,answer_words=len(response['text'].split()),
                        exceeds_requested_words=len(response['text'].split())>150,
                        response_sha256=digest(response),created_at=utc_now())
            write_new_json(root/'history.json',record);return record
    return dict(**binding,status='history_interrupted',attempts=maximum,messages=None)


def _outcome(episode,state):
    return dict(episode_id=episode['episode_id'],case_hash=episode['case_hash'],protocol_hash=episode['protocol_hash'],
        status=state['status'],format_rounds=state['format_rounds'],accepted_actions=len(state['trace']),
        operational_failures=state['operational_failures'],model_calls=state['calls'],
        report=state['report'],error=state['error'],started_at=state['started_at'],finished_at=utc_now())


def run_episode(episode,case_path,output,runtime,prefix,provider=call_model,task_tools=None):
    """Resume from finalized events. Never restart an analysis after a scientific failure.

    If a process dies during a tool action before its receipt is saved, hold that
    episode for investigation; reexecuting an uncertain action could change data.
    """
    case=Path(case_path);root=Path(output)/episode['episode_id'];protocol=runtime['protocol']
    if tree_hash(case)!=episode['case_hash']:raise ValueError('Case changed before launch')
    binding=dict(episode=episode,runtime_hash=digest(runtime),prefix=prefix)
    bind(root/'binding.json',binding)
    task=root/'task'
    if not (task/'input').exists():shutil.copytree(case/'input',task/'input')
    if tree_hash(task/'input')!=tree_hash(case/'input'):raise ValueError('Agent input copy changed')
    (task/'work').mkdir(exist_ok=True)
    initial=dict(messages=copy.deepcopy(prefix)+[dict(role='user',content=(case/'prompt.txt').read_text())],
        trace=[],calls=0,format_rounds=0,operational_failures=0,status='running',report=None,error=None,started_at=utc_now())
    if (root/'initial.json').exists():initial=read_json(root/'initial.json')
    else:write_new_json(root/'initial.json',initial)
    events=sorted((root/'events').glob('*.json')) if (root/'events').exists() else []
    if [p.stem for p in events]!=[f'{i:04d}' for i in range(1,len(events)+1)]:raise ValueError('Event gap')
    state=read_json(events[-1]) if events else initial
    tools=task_tools or TaskTools(task/'input',task/'work',runtime)
    while state['status']=='running':
        state=copy.deepcopy(state)
        if len(state['trace'])>=protocol['max_turns']:
            state['status']='turn_limit';break
        index=state['calls']+1;directory=root/'calls'/f'{index:04d}'
        prompt='Continue this public task transcript. Return only the next JSON action.\n'+json.dumps(state['messages'],ensure_ascii=False)
        reservation=dict(prompt_sha256=digest(prompt),accepted_actions=len(state['trace']),format_round=state['format_rounds'])
        existing=(directory/'reservation.json').exists()
        bind(directory/'reservation.json',reservation)
        if (directory/'response.json').exists():response=read_json(directory/'response.json')
        elif existing:
            response=dict(ok=False,text=None,error_kind='interrupted_model_call')
            bind(directory/'interruption.json',response)
        else:
            response=provider(episode['configuration'],prompt,directory,protocol['turn_timeout_seconds'])
            if not (directory/'response.json').exists():write_new_json(directory/'response.json',response)
        state['calls']=index
        if not response.get('ok'):
            state['operational_failures']+=1;state['error']=response
            if state['operational_failures']>=protocol['max_operational_attempts']:
                state['status']='interrupted'
            elif state['format_rounds']:
                if state['format_rounds']>=protocol['max_format_rounds']:state['status']='interrupted'
                else:
                    state['format_rounds']+=1
                    state['messages'].append(dict(role='user',content=FORMAT_MESSAGE))
        else:
            state['messages'].append(dict(role='assistant',content=response['text']))
            try:action=validate_action(response['text'])
            except ValueError as exc:
                state['error']=str(exc)
                if not (root/'strict.json').exists():
                    strict=copy.deepcopy(state);strict['status']='format_failure'
                    write_new_json(root/'strict.json',_outcome(episode,strict))
                if state['format_rounds']>=protocol['max_format_rounds']:state['status']='format_failure'
                else:
                    state['format_rounds']+=1
                    state['messages'].append(dict(role='user',content=FORMAT_MESSAGE))
            else:
                state['error']=None
                if action['action']=='finish':
                    state['report']=action['report'];state['status']='completed'
                    state['trace'].append(dict(turn=len(state['trace'])+1,action=action,call=index))
                else:
                    dispatched=(directory/'dispatch.json').exists()
                    bind(directory/'dispatch.json',action)
                    if (directory/'tool.json').exists():observation=read_json(directory/'tool.json')
                    elif dispatched:
                        return dict(_outcome(episode,state),status='uncertain_tool_execution',error=str(directory))
                    else:
                        try:observation=tools.dispatch(action)
                        except (ValueError,OSError) as exc:observation=dict(error=type(exc).__name__,message=str(exc))
                        write_new_json(directory/'tool.json',observation)
                    state['trace'].append(dict(turn=len(state['trace'])+1,action=action,observation=observation,call=index))
                    state['messages'].append(dict(role='user',content=json.dumps({'tool_observation':observation})))
                    if observation.get('infrastructure_error'):
                        # This is an observed execution interruption, not permission to restart.
                        state['error']=observation;state['status']='infrastructure_failure'
        write_new_json(root/'events'/f'{index:04d}.json',state)
        atomic_json(root/'status.json',_outcome(episode,state))
    finalization=root/'finalization.json'
    if finalization.exists():
        saved=read_json(finalization)
        if saved['state_sha256']!=digest(state):raise ValueError('Final event changed after finalization')
        result=saved['result']
    else:
        result=_outcome(episode,state)
        # Preserve an already written terminal receipt when upgrading a partial
        # engineering run; verify every substantive value before finishing it.
        if (root/'result.json').exists():
            existing=read_json(root/'result.json')
            if any(existing.get(k)!=v for k,v in result.items() if k!='finished_at'):
                raise ValueError('Existing terminal result differs from saved events')
            result=existing
        write_new_json(finalization,dict(state_sha256=digest(state),result=result))
    bind(root/'transcript.json',state['messages']);bind(root/'trace.json',state['trace'])
    bind(root/'result.json',result)
    if not (root/'strict.json').exists():
        if state['format_rounds']:raise ValueError('Missing original format-failure receipt')
        write_new_json(root/'strict.json',result)
    return result
