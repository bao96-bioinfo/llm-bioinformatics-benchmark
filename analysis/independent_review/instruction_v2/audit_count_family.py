"""Publication-informed threshold check; no fits or episode modifications."""
import csv
import hashlib
import json
from pathlib import Path

BASE=Path('results/instruction-study/independent-review-inputs-001/source-inputs')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    report={}
    for study in ['GSE194273','GSE322686','GSE218522']:
        path=BASE/study/'counts.tsv'
        with path.open() as handle:
            reader=csv.reader(handle,delimiter='\t');header=next(reader)
            totals={r[0]:sum(int(v) for v in r[1:]) for r in reader}
        publication=Path('data/instruction-study/release-002/private')/study/'publication.tsv'
        with publication.open() as handle:
            ids={r['feature_id'] for r in csv.DictReader(handle,delimiter='\t')}
        common=ids & set(totals)
        r={'method':'Publication-informed investigation; not blind preprocessing discovery. Direct count-total threshold checks without fitting any models.',
           'sources':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [path,publication]},
           'n_samples':len(header)-1,'publication_ids_absent':len(ids-set(totals)),
           'minimum_published_total':min(totals[g] for g in common),
           'maximum_absent_total':max(totals[g] for g in totals.keys()-ids),'count_total_checks':[]}
        for minimum in [1,2,5,8,9,10,11,16,20,21,24,30,50,100]:
            keep={g for g,v in totals.items() if v>=minimum}
            r['count_total_checks'].append({'sum_minimum':minimum,'rows':len(keep),'pub_missing':len(ids-keep),'extra':len(keep-ids)})
        report[study]=r
    (OUT/'source-count-family-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({s:{k:r[k] for k in ['minimum_published_total','maximum_absent_total','publication_ids_absent']} for s,r in report.items()}))


if __name__=='__main__':main()
