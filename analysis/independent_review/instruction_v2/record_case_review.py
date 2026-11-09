"""Append explicitly named reviewer decisions; never infer review from availability."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('ids',nargs='+')
    p.add_argument('--judgment',required=True)
    p.add_argument('--note',required=True)
    args=p.parse_args()
    path=OUT/'case-review-decisions.json'
    data=json.loads(path.read_text()) if path.exists() else {'role':'Independent reviewer judgments explicitly entered after examining source evidence, executed code, fitted objects and numerical results. Availability alone never creates a decision.','cases':{}}
    ledger=json.loads((OUT/'reliability-ledger.json').read_text())['cases']
    for cid in args.ids:
        case=BASE/cid/'case.json'
        digest=hashlib.sha256(case.read_bytes()).hexdigest()
        if cid in data['cases']:
            if data['cases'][cid]['case_sha256']!=digest:raise ValueError(f'{cid} changed after review')
            raise ValueError(f'{cid} already has a decision; do not silently overwrite it')
        row=ledger[cid]
        data['cases'][cid]={'reviewed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'case_sha256':digest,'judgment':args.judgment,'note':args.note,'design_category':row['design_category'],'strict_status':row['strict_status'],'terminal_status':row['status'],'findings_at_review':row['findings'],'code_sha256':row.get('evidence',{}).get('code',{}).get('sha256'),'table_sha256':row.get('evidence',{}).get('primary_table',{}).get('sha256')}
    path.write_text(json.dumps(data,indent=2)+'\n')
    print(json.dumps({'recorded':args.ids,'reviewed_total':len(data['cases'])}))


if __name__=='__main__':main()
