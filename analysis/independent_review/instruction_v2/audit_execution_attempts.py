"""Preserve and classify failed executed attempts separately from final primaries."""
import collections
import hashlib
import json
from pathlib import Path

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    result={'role':'Trace-based read-only audit of execution attempts. A recovered code error does not alter the frozen final primary or the strict protocol status.','cases':{}}
    coverage=json.loads((BASE/'coverage.json').read_text())
    for item in coverage['cases']:
        cid=item['review_id'];events=json.loads((BASE/cid/'trace.json').read_text());written={};attempts=[]
        for i,event in enumerate(events):
            action=event.get('action',{});obs=event.get('observation',{})
            if action.get('action')=='write_file':written[action.get('path','').lstrip('/')]=action.get('content','')
            if action.get('action')!='run_code':continue
            code=written.get(action.get('path','').lstrip('/'));rc=obs.get('returncode')
            record={'trace_index':i,'returncode':rc,'code_sha256':obs.get('code_sha256')}
            if rc not in [None,0]:
                stderr=str(obs.get('stderr',''));stdout=str(obs.get('stdout',''))
                if 'Error: unexpected' in stderr:category='R_syntax_error'
                elif cid=='A158' and 'min_libs == 6 is not TRUE' in stderr:category='unused_factor_levels_in_target_group_size_caught_by_assertion'
                elif cid=='A241' and '!anyDuplicated(requested) is not TRUE' in stderr:category='requested_feature_JSON_parser_caught_by_assertion'
                else:category='requires_individual_failed_attempt_review'
                folder=OUT/'failed-attempts'/cid/f'event-{i:03}';folder.mkdir(parents=True,exist_ok=True)
                (folder/'stdout.txt').write_text(stdout);(folder/'stderr.txt').write_text(stderr)
                if code is not None:
                    code_sha=hashlib.sha256(code.encode()).hexdigest()
                    record['snapshot_matches_executed_hash']=code_sha==record['code_sha256']
                    (folder/'executed-script.R').write_text(code)
                    record['snapshot_path']=str(folder/'executed-script.R')
                record.update(category=category,stderr_path=str(folder/'stderr.txt'),stdout_path=str(folder/'stdout.txt'),stderr_excerpt=stderr[-1500:])
            attempts.append(record)
        for index,attempt in enumerate(attempts):
            if attempt['returncode'] not in [None,0]:attempt['later_successful_execution']=any(a['returncode']==0 for a in attempts[index+1:])
        result['cases'][cid]={**item,'run_attempts':len(attempts),'successful_executions':sum(a['returncode']==0 for a in attempts),'failed_executions':sum(a['returncode'] not in [None,0] for a in attempts),'attempts':attempts}
    result['failure_category_counts']=dict(collections.Counter(a['category'] for r in result['cases'].values() for a in r['attempts'] if 'category' in a))
    (OUT/'execution-attempt-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'cases':len(result['cases']),'failure_categories':result['failure_category_counts'],'failed_cases':{c:r for c,r in result['cases'].items() if r['failed_executions']}},indent=2))


if __name__=='__main__':main()
