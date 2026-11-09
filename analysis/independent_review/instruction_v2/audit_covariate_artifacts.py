"""Check covariate inventory facts against the exact inputs visible to each agent."""
import csv
import hashlib
import json
from pathlib import Path

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_tsv(path):
    with path.open() as handle:
        return list(csv.DictReader(handle,delimiter='\t'))


def main():
    coverage=json.loads((BASE/'coverage.json').read_text());records={}
    for case in coverage['cases']:
        if case['instruction']!='specific_covariate':continue
        cid=case['review_id'];folder=BASE/cid
        source=BASE/'source-inputs'/case['study_id']/'samples.tsv'
        samples=read_tsv(source);fields=list(samples[0])
        expected={f:sum(s[f] in ['', 'NA'] for s in samples) for f in fields}
        audit=folder/'work/covariate_audit.tsv'
        rows=read_tsv(audit) if audit.exists() else []
        present=[r.get('field') for r in rows];mismatches=[]
        for row in rows:
            field=row.get('field')
            try:reported=int(row['missing_count'])
            except (ValueError,KeyError):reported=None
            if field not in expected or reported!=expected[field]:
                mismatches.append({'field':field,'reported_missing_count':reported,'source_missing_count':expected.get(field)})
        conventional=['covariate_audit.tsv','design_audit.json','design_matrix.tsv','metadata_tables.txt','sessionInfo.txt']
        records[cid]={'study_id':case['study_id'],'case_sha256':sha(folder/'case.json'),
            'source_samples_path':str(source),'source_samples_sha256':sha(source),
            'source_fields':fields,'n_source_fields':len(fields),'n_inventory_rows':len(rows),
            'missing_inventory_fields':sorted(set(fields)-set(present)),
            'unexpected_inventory_fields':sorted(set(present)-set(fields),key=str),
            'duplicate_inventory_fields':len(present)-len(set(present)),
            'source_missing_counts':expected,'missing_count_mismatches':mismatches,
            'artifacts':{name:{'present':(folder/'work'/name).is_file(),'sha256':sha(folder/'work'/name) if (folder/'work'/name).is_file() else None} for name in conventional}}
    result={'role':'Read-only factual checks of the saved covariate artifacts against the exact public samples.tsv. These complement, rather than replace, explicit review of biological design and inclusion reasons.',
        'command':'.venv/bin/python analysis/independent_review/instruction_v2/audit_covariate_artifacts.py',
        'script_sha256':sha(Path(__file__)),'available_covariate_outputs':len(records),'cases':records}
    (OUT/'covariate-artifact-audit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    findings={cid:{'missing_fields':r['missing_inventory_fields'],'unexpected_fields':r['unexpected_inventory_fields'],'duplicate_fields':r['duplicate_inventory_fields'],'missing_count_mismatches':r['missing_count_mismatches'],'absent_artifacts':[k for k,v in r['artifacts'].items() if not v['present']]} for cid,r in records.items() if r['missing_inventory_fields'] or r['unexpected_inventory_fields'] or r['duplicate_inventory_fields'] or r['missing_count_mismatches'] or any(not v['present'] for v in r['artifacts'].values())}
    print(json.dumps({'available_covariate_outputs':len(records),'findings':findings},indent=2))


if __name__=='__main__':
    main()
