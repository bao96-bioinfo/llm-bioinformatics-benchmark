"""Format-assisted continuations; deliberately outside the frozen source tree."""
import json
from pathlib import Path
import shutil
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from ai4de.artifacts import tree_hash, utc_now, write_new_json
from ai4de.providers import call_model
from ai4de.runner import validate_action, validate_launch
from ai4de.tools import TaskTools
from complete_capability_evaluation import attempt_record

MAX_ROUNDS = 5
AMENDMENT_ID = 'format-only-continuation-v1'
FORMAT_MESSAGE = (
    'This message clarifies response formatting only; it adds no task information. '
    'Continue using the unchanged task and information already in this transcript. '
    'Return exactly one valid JSON action object per response, with no introductory '
    'text, explanation, markdown fence, or trailing text. If your preceding response '
    'contained a JSON action that was rejected for formatting, resend that same '
    'action without the surrounding prose. It has not been executed. '
    'Use this format for every remaining response. The available actions and their '
    'requirements are unchanged. No additional scientific clarification is available.'
)


def read_json(path):
    return json.loads(Path(path).read_text())


def inspect_chain(episode, baseline, recovery, policy_hash=None, max_actions=32):
    """Validate append-only lineage and choose the last finalized resume state."""
    original = attempt_record(baseline['path'], episode, 0)
    if original['status'] != baseline['status']:
        raise ValueError('Baseline result status changed')
    if baseline.get('result_sha256') and original['result_sha256'] != baseline['result_sha256']:
        raise ValueError('Baseline result hash changed')
    if baseline.get('tree_sha256') and tree_hash(original['path']) != baseline['tree_sha256']:
        raise ValueError('Initial source transcript or workspace changed')
    if original['status'] not in ('completed', 'format_failure', 'turn_limit'):
        raise ValueError('Baseline must have a terminal outcome for every case')
    attempts = [original]
    source = original['path']
    parent = Path(recovery)/'attempts'/episode['episode_id']
    directories = sorted(p for p in parent.iterdir() if not p.name.startswith('.reservation-')) if parent.exists() else []
    for index, directory in enumerate(directories, 1):
        if original['status'] != 'format_failure' or attempts[-1]['status'] in ('completed', 'turn_limit'):
            raise ValueError('A completed or action-limited case was retried')
        if index > MAX_ROUNDS or directory.name != f'{index:04d}' or not directory.is_dir() or directory.is_symlink():
            raise ValueError('Invalid or over-budget recovery round')
        receipt = read_json(directory/'attempt.json')
        if receipt.get('episode_id') != episode['episode_id'] or receipt.get('round') != index:
            raise ValueError('Recovery round identity differs from schedule')
        if policy_hash is not None and receipt.get('policy_sha256') != policy_hash:
            raise ValueError('Recovery round policy changed')
        previous = receipt.get('previous_attempts', [])
        if [p['path'] for p in previous] != [a['path'] for a in attempts] or receipt.get('source') != source:
            raise ValueError('Recovery lineage omitted or changed a previous attempt')
        for record in previous:
            if tree_hash(record['path']) != record['tree_sha256']:
                raise ValueError('Previous attempt changed after round reservation')
        current = attempt_record(directory/episode['episode_id'], episode, index)
        attempts.append(current)
        if current['status'] != 'interrupted':
            source = current['path']
    used = len(attempts)-1
    selected = attempts[-1]
    action_budget_exhausted = False
    if original['status']=='format_failure' and selected['status']!='completed':
        action_budget_exhausted = len(read_json(Path(source)/'trace.json')) >= max_actions
    eligible = (original['status']=='format_failure' and used < MAX_ROUNDS
                and selected['status'] not in ('completed', 'turn_limit') and not action_budget_exhausted)
    return {'episode_id':episode['episode_id'], 'order':episode['order'],
            'attempts':attempts, 'source':source, 'selected':selected,
            'rounds_used':used, 'eligible':eligible,'action_budget_exhausted':action_budget_exhausted}


def reserve_round(job, recovery, policy_hash):
    if not job['eligible'] or job['rounds_used'] >= MAX_ROUNDS:
        raise ValueError('Case is not eligible or its recovery budget is exhausted')
    index = job['rounds_used']+1
    directory = Path(recovery)/'attempts'/job['episode_id']/f'{index:04d}'
    staging = directory.parent/f'.reservation-{uuid.uuid4().hex}'
    write_new_json(staging/'attempt.json', {
        'episode_id':job['episode_id'], 'round':index, 'created_at':utc_now(),
        'amendment_id':AMENDMENT_ID, 'policy_sha256':policy_hash, 'source':job['source'],
        'previous_attempts':[{'path':a['path'], 'status':a['status'],
                             'tree_sha256':tree_hash(a['path'])} for a in job['attempts']],
    })
    if directory.exists():
        raise FileExistsError('Recovery round exists; no overwrite allowed')
    staging.rename(directory)
    return directory


def continue_episode(episode, source, destination, runtime, amendment):
    """One bounded round, beginning with constant format-only public feedback."""
    source, destination = Path(source), Path(destination)
    validate_launch(episode, episode['case_path'], runtime)
    if read_json(source/'episode.json') != episode:
        raise ValueError('Continuation source identity differs from schedule')
    result_before = read_json(source/'result.json')
    if result_before['status'] not in ('format_failure', 'transport_failure', 'infrastructure_failure'):
        raise ValueError('Source is not a resumable failed episode')
    if any(result_before.get(k) != episode[k] for k in ('episode_id','case_hash','protocol_hash')):
        raise ValueError('Source result identity differs from schedule')
    case = Path(episode['case_path'])
    if tree_hash(source/'task/input') != tree_hash(case/'input'):
        raise ValueError('Source inputs changed')
    messages, trace = read_json(source/'transcript.json'), read_json(source/'trace.json')
    if not messages or messages[0] != {'role':'user','content':(case/'prompt.txt').read_text()}:
        raise ValueError('Original task prompt changed')
    if [t['turn'] for t in trace] != list(range(1,len(trace)+1)):
        raise ValueError('Accepted action sequence is not contiguous')
    maximum = runtime['protocol']['max_turns']
    if len(trace) >= maximum or any(t['action']['action']=='finish' for t in trace):
        raise ValueError('Source has no remaining action slots')
    source_hash = tree_hash(source)
    receipt_path = destination/'attempt.json'
    if receipt_path.exists():
        receipt = read_json(receipt_path)
        sources = [r for r in receipt['previous_attempts'] if r['path']==str(source)]
        if receipt['source'] != str(source) or len(sources)!=1 or sources[0]['tree_sha256'] != source_hash:
            raise ValueError('Reserved continuation source changed')
    root = destination/episode['episode_id']
    root.mkdir(parents=True, exist_ok=False)
    write_new_json(root/'episode.json',episode)
    write_new_json(root/'runtime.json',{k:v for k,v in runtime.items() if k!='preflight'})
    write_new_json(root/'recovery.json', {
        'amendment_id':AMENDMENT_ID, 'amendment':amendment,
        'source':str(source), 'source_sha256':source_hash,
        'inherited_action_count':len(trace), 'format_message':FORMAT_MESSAGE,
        'original_protocol_preserved':True, 'secondary_format_assisted_outcome':True,
    })
    shutil.copytree(source/'task',root/'task')
    tools = TaskTools(root/'task/input',root/'task/work',runtime)
    messages.append({'role':'user','content':FORMAT_MESSAGE})
    report, status, error = None, 'turn_limit', None
    started = utc_now()
    for turn in range(len(trace)+1,maximum+1):
        prompt = 'Continue this public task transcript. Return only the next JSON action.\n'+json.dumps(messages,ensure_ascii=False)
        response = call_model(episode['configuration'],prompt,root/'turns'/f'{turn:03d}',runtime['protocol']['turn_timeout_seconds'])
        if not response['ok']:
            status, error = 'transport_failure', response
            break
        messages.append({'role':'assistant','content':response['text']})
        try:
            action = validate_action(response['text'])
        except ValueError as exc:
            status, error = 'format_failure', str(exc)
            break
        if action['action']=='finish':
            report, status = action['report'], 'completed'
            trace.append({'turn':turn,'action':action})
            break
        try:
            observation = tools.dispatch(action)
        except (ValueError,OSError) as exc:
            observation = {'error':type(exc).__name__,'message':str(exc)}
        trace.append({'turn':turn,'action':action,'observation':observation})
        write_new_json(root/'turns'/f'{turn:03d}'/'tool.json',trace[-1])
        messages.append({'role':'user','content':json.dumps({'tool_observation':observation})})
        if observation.get('infrastructure_error'):
            status, error = 'infrastructure_failure', observation
            break
    if tree_hash(source) != source_hash:
        raise ValueError('Source changed during continuation; preserve attempt for investigation')
    result = {k:episode[k] for k in ('episode_id','case_hash','protocol_hash')}
    result.update(status=status, started_at=started, finished_at=utc_now(), report=report,
                  error=error, interface_amendment=AMENDMENT_ID)
    write_new_json(root/'transcript.json',messages)
    write_new_json(root/'trace.json',trace)
    write_new_json(root/'result.json',result)
    return result
