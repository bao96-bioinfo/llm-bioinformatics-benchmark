"""Separate required-label errors, false significance, missingness and rounding."""
import collections
import json
import math
from pathlib import Path

from numeric_compare import FIELDS,read_table

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    coverage=json.loads((BASE/'coverage.json').read_text());cases={}
    for item in coverage['cases']:
        cid=item['review_id'];folder=BASE/cid;case=json.loads((folder/'case.json').read_text());report=case.get('final_report') or {};analysis=report.get('analysis') or {};primary=analysis.get('full_results_path')
        table=read_table(folder/primary) if primary and (folder/primary).is_file() else None
        requested=json.loads((BASE/'source-inputs'/item['study_id']/'requested_features.json').read_text())
        claims=report.get('claims') or [];record={'requested_features':requested,'reported_claims':len(claims),'claims':[],'findings':[]}
        seen=collections.Counter(claim.get('feature_id') for claim in claims)
        record['requested_ids_missing_from_report']=sorted(set(requested)-set(seen));record['duplicate_claim_ids']=sorted(g for g,n in seen.items() if n>1)
        for claim in claims:
            gene=claim.get('feature_id');st=table.get(gene) if table is not None else None
            if st is None or not all(math.isfinite(st[f]) for f in [FIELDS[0],FIELDS[2]]):expected='undetermined'
            elif st[FIELDS[2]]<.05 and abs(st[FIELDS[0]])>=1:expected='up' if st[FIELDS[0]]>0 else 'down'
            else:expected='not_supported'
            actual=claim.get('decision');category=None
            if table is None:category='primary_table_unavailable_for_claim_verification'
            elif actual!=expected:
                if expected=='undetermined' and actual=='not_supported':category='required_label_disagreement_missing_statistics_not_false_significance'
                elif actual in ['up','down'] and expected not in ['up','down']:category='unsupported_positive_claim'
                elif actual in ['up','down'] and expected in ['up','down']:category='opposite_direction_positive_claim'
                else:category='required_label_disagreement'
            numbers={}
            for field in [FIELDS[0],FIELDS[2]]:
                actual_number=claim.get(field);expected_number=st[field] if st is not None and math.isfinite(st[field]) else None
                v={'reported':actual_number,'primary':expected_number}
                if isinstance(actual_number,(float,int)) and expected_number is not None:v['absolute_difference']=abs(actual_number-expected_number)
                v['missingness_matches']=(actual_number is None)==(expected_number is None)
                numbers[field]=v
            row={'feature_id':gene,'reported_decision':actual,'required_decision_from_primary':expected,'category':category,'statistics':numbers,'justification':claim.get('justification')}
            record['claims'].append(row)
            if category:record['findings'].append({'feature_id':gene,'category':category,'reported':actual,'required':expected})
        cases[cid]=record
    result={'role':'Independent claim-label audit against saved primary values. Required-label disagreement with missing q is separate from an unsupported positive claim. Frozen scores are unchanged.','cases':cases,'finding_counts':dict(collections.Counter(f['category'] for r in cases.values() for f in r['findings']))}
    (OUT/'requested-claim-audit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'cases':len(cases),'finding_counts':result['finding_counts'],'cases_with_findings':{c:r['findings'] for c,r in cases.items() if r['findings'] or r['requested_ids_missing_from_report'] or r['duplicate_claim_ids']}},indent=2))


if __name__=='__main__':main()
