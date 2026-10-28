"""Study-specific human roles and artifact-bound decisions; no automatic approval."""
from datetime import datetime
import math
import re

ROLES={'reference','assessment','supervision','conventional'}
REFERENCE_CHECKS={'source_cohort_assessed','design_assessed','annotation_assessed',
                  'independent_analysis_completed','task_answers_assessed'}
DECISIONS={'reference':{'approved','changes_required','unresolved'},
           'assessment':{'pass','fail','unresolved'},
           'supervision':{'accept','revise','takeover','unresolved'},
           'conventional':{'completed','unresolved'}}


def person_key(value):
    if not isinstance(value,str) or not value.strip():raise ValueError('A nonempty person identifier is required')
    return ' '.join(value.casefold().split())


def validate_exposures(assignments, exposures):
    """Self-reported prior exposure is part of eligibility, even after reassignment."""
    history={}
    for event in exposures:
        key=(event['study_id'],person_key(event['person_id']))
        if event.get('kind') not in ('reference','model_output','model_identity','supervision','conventional'):
            raise ValueError('Unknown exposure kind')
        history.setdefault(key,set()).add(event['kind'])
    for row in assignments:
        seen=history.get((row['study_id'],person_key(row['person_id'])),set())
        if 'supervision' in row['roles'] and seen&{'reference','conventional','model_identity','model_output'}:
            raise ValueError('Supervisor was exposed to same-study reference, comparator, model identity or prior output')
        if 'conventional' in row['roles'] and seen&{'reference','model_output','supervision'}:
            raise ValueError('Conventional analyst was exposed to same-study analysis or model outputs')
    return True


def authorize_assignment(task,assignments,exposures):
    counts=validate_roster(assignments,{r['study_id'] for r in assignments},require_complete=False)
    validate_exposures(assignments,exposures)
    people=[person_key(p) for p in task.get('assigned_reviewers',[])]
    if not people or len(people)!=len(set(people)):raise ValueError('Assignment needs distinct named people')
    if not set(people)<=counts.get(task['study_id'],{}).get(task['kind'],set()):raise ValueError('Task person is not assigned this study and role')
    return True


def validate_roster(assignments, study_ids, conventional_studies=(), require_complete=True):
    studies=set(study_ids);conventional=set(conventional_studies)
    if not conventional.issubset(studies):raise ValueError('Conventional subset contains an unknown study')
    seen=set();counts={sid:{role:set() for role in ROLES} for sid in studies}
    for row in assignments:
        sid=row.get('study_id');person=person_key(row.get('person_id'));roles=row.get('roles')
        if sid not in studies:raise ValueError('Role assignment names an unknown study')
        if not isinstance(roles,list) or not roles or len(roles)!=len(set(roles)) or not set(roles)<=ROLES:
            raise ValueError('Unknown, empty or repeated human role')
        if (sid,person) in seen:raise ValueError('Duplicate same-study person assignment')
        seen.add((sid,person))
        if 'supervision' in roles and len(roles)>1:
            raise ValueError('A supervisor cannot curate, assess or conventionally analyze the same study')
        if 'conventional' in roles and 'reference' in roles:
            raise ValueError('Conventional timing requires a separate reference-naive analyst')
        for role in roles:counts[sid][role].add(person)
    if require_complete:
        for sid,roles in counts.items():
            for role,minimum in [('reference',2),('assessment',2),('supervision',1)]:
                if len(roles[role])<minimum:raise ValueError(f'{sid} needs {minimum} independent {role} reviewer(s)')
            if sid in conventional and not roles['conventional']:
                raise ValueError(f'{sid} needs an unexposed conventional analyst')
    return counts


def validate_review(record, task, assignments, expert_seconds=900):
    """Validate a declaration, not the truth of an analyst's scientific judgment."""
    kind=task.get('kind')
    if kind not in ROLES or record.get('schema_version')!=1:raise ValueError('Unknown review kind/schema')
    for field in ('study_id','task_id','kind','artifact_hash'):
        if record.get(field)!=task.get(field):raise ValueError(f'Review {field} differs from the assigned artifact')
    if not re.fullmatch('[0-9a-f]{64}',str(record.get('artifact_hash',''))):raise ValueError('Invalid review artifact hash')
    counts=validate_roster(assignments,{r['study_id'] for r in assignments},require_complete=False)
    person=person_key(record.get('reviewer_id'))
    if person not in counts.get(task['study_id'],{}).get(kind,set()):raise ValueError('Reviewer is not assigned this study/role')
    if task.get('assigned_reviewers') is not None and person not in {person_key(p) for p in task['assigned_reviewers']}:
        raise ValueError('Reviewer is not assigned this particular task')
    try:
        signed=datetime.fromisoformat(record['signed_at'].replace('Z','+00:00'))
        if signed.tzinfo is None:raise ValueError('Timezone required')
    except (KeyError,AttributeError,TypeError,ValueError) as exc:raise ValueError('A dated, timezone-aware signature is required') from exc
    seconds=record.get('active_seconds')
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<0:
        raise ValueError('Active analyst seconds must be finite and nonnegative')
    if not isinstance(record.get('notes'),str) or not record['notes'].strip():raise ValueError('Review notes are required')
    decision=record.get('decision')
    if decision not in DECISIONS[kind]:raise ValueError('Unknown decision for this review kind')
    checks=record.get('checks')
    if not isinstance(checks,dict):raise ValueError('Explicit scientific check decisions are required')
    required=(REFERENCE_CHECKS if kind=='reference' else
              {'prose_supported','scientific_reasoning_valid'} if kind=='assessment' else
              {'analysis_completed'} if kind=='conventional' else set())
    if kind=='assessment' and task.get('analysis_required'):required=required|{'analysis_contract_valid'}
    if not required<=checks.keys() or any(checks[k] is not None and type(checks[k]) is not bool for k in required):
        raise ValueError('Each required check must explicitly be true, false or unresolved')
    if decision in ('approved','pass','completed') and any(checks[k] is not True for k in required):
        raise ValueError('A positive decision requires all required checks to pass')
    if kind=='assessment' and decision=='fail' and not any(checks[k] is False for k in required):
        raise ValueError('A failing assessment must identify a failed required check; otherwise record unresolved')
    if kind=='assessment' and type(record.get('blinding_broken')) is not bool:
        raise ValueError('Assessment must record whether blinding was broken')
    validated=dict(record)
    if kind=='supervision':
        if record.get('checkpoint')!=task.get('checkpoint') or task.get('checkpoint') not in ('design','draft'):
            raise ValueError('Feedback belongs to a different checkpoint')
        if not isinstance(record.get('feedback'),str) or not record['feedback'].strip():raise ValueError('Expert feedback is required')
        citations=record.get('source_citations')
        if not isinstance(citations,list) or not citations or any(not isinstance(c,str) or not c.strip() for c in citations):
            raise ValueError('Expert feedback requires explicit permitted-source citations')
        if task.get('allowed_sources') is not None and not set(citations)<=set(task['allowed_sources']):
            raise ValueError('Feedback cites a source outside the permitted checkpoint materials')
        if type(record.get('takeover')) is not bool or type(record.get('contains_computed_results')) is not bool:
            raise ValueError('Feedback must declare takeover and computed-result contributions')
        if record['takeover']!=(decision=='takeover') or (record['contains_computed_results'] and not record['takeover']):
            raise ValueError('Computed results/code takeover cannot be counted as agent completion')
        validated['time_allowance_exceeded']=seconds>expert_seconds
    return validated


def reference_decision(task, reviews, assignments, required=2):
    if task.get('kind')!='reference':raise ValueError('Reference approvals require a reference task')
    validated=[validate_review(r,task,assignments) for r in reviews]
    people=[person_key(r['reviewer_id']) for r in validated]
    if len(people)!=len(set(people)):raise ValueError('Duplicate reference reviewer')
    decisions={r['decision'] for r in validated}
    if 'unresolved' in decisions:status='unresolved'
    elif 'changes_required' in decisions:status='changes_required'
    elif len(validated)<max(required,len(task.get('assigned_reviewers',[]))):status='pending'
    else:status='approved'
    return {'status':status,'artifact_hash':task['artifact_hash'],'reviewers':people,
            'n_reviews':len(validated),'n_required':max(required,len(task.get('assigned_reviewers',[])))}
