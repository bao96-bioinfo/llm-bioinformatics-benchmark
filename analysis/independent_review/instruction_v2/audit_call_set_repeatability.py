"""Compare actual signed DEG identities, rather than inferring equality from counts."""
import collections
import hashlib
import json
from pathlib import Path

from numeric_compare import FIELDS, de_genes, read_table

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    coverage=json.loads((BASE/'coverage.json').read_text())
    metrics=json.loads((OUT/'blind-run-metrics.json').read_text())['cases']
    records={};groups=collections.defaultdict(dict)
    for item in coverage['cases']:
        cid=item['review_id'];folder=BASE/cid
        case=json.loads((folder/'case.json').read_text())
        metric=metrics.get(cid,{})
        if 'table_sha256' not in metric:
            records[cid]={'case_sha256':digest(folder/'case.json'),'status':'no_audited_primary_table'}
            continue
        path=folder/'work/primary_results.tsv'
        if digest(path)!=metric['table_sha256']:
            raise ValueError(f'{cid} primary table differs from numerical audit')
        table=read_table(path);positive=de_genes(table)
        calls=[[g,'up' if table[g][FIELDS[0]]>0 else 'down'] for g in sorted(positive)]
        signature=hashlib.sha256(json.dumps(calls,separators=(',',':')).encode()).hexdigest()
        records[cid]={'case_sha256':digest(folder/'case.json'),'table_sha256':digest(path),
            'study_id':case['study_id'],'instruction':case['instruction'],'status':'compared',
            'n_calls':len(calls),'signed_call_set_sha256':signature}
        group=groups[case['study_id']].setdefault(signature,{'n_calls':len(calls),'signed_calls':calls,'case_ids':[],'instruction_counts':collections.Counter()})
        group['case_ids'].append(cid);group['instruction_counts'][case['instruction']]+=1
    result={'role':'Read-only comparison of saved blind-agent standard calls. Equality requires the same gene identities and up/down directions, not merely equal totals. No model is fitted or outcome edited.',
        'command':'.venv/bin/python analysis/independent_review/instruction_v2/audit_call_set_repeatability.py',
        'script_sha256':digest(__file__),'available':coverage['available'],'cases':records,'studies':dict(groups)}
    (OUT/'call-set-repeatability.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({study:[{'n_calls':g['n_calls'],'n_cases':len(g['case_ids']),'instructions':g['instruction_counts']} for g in values.values()] for study,values in groups.items()},indent=2))


if __name__=='__main__':
    main()
