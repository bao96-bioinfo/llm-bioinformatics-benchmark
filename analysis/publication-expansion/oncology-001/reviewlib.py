"""Independent publication-gap review; never writes evaluated episode paths."""
from pathlib import Path
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts')]
from instruction_study.numerics import read_table, compare_tables, calls, check_bh, FIELDS
from instruction_study.assessment import produced_by_execution
from publication_expansion.assessment import known_rule, original_labels_comparison, read_original_labels, source_coverage

ANALYSIS = ROOT / 'analysis/publication-expansion/oncology-001'
OUT = ROOT / 'results/publication-expansion/gap-review-oncology-001'
RELEASE = ROOT / 'data/publication-expansion/release-001'
RUN = ROOT / 'runs/publication-expansion/primary-001'
STUDIES = ['GSE153097', 'GSE189104', 'GSE152237', 'GSE119549', 'GSE136630']

def read_json(path):
    return json.loads(Path(path).read_text())

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def rel(path):
    return str(Path(path).resolve().relative_to(ROOT))

def now():
    return datetime.now(timezone.utc).isoformat()

def new_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')

def paths(study):
    if study not in STUDIES:
        raise ValueError('Outside reviewer scope')
    eid = study + '__specific_covariate__opus-xhigh__r01'
    return dict(ep=RUN/'episodes'/eid, public=RELEASE/'cases'/study/'specific_covariate/input',
                private=RELEASE/'private'/study, source=ROOT/'data/publication-expansion/screening-oncology-001'/study,
                output=OUT/study, analysis=ANALYSIS/study)

def comparisons(study, table):
    p = paths(study)
    paper = read_table(p['private']/'publication.tsv')
    spec = read_json(p['private']/'spec.json')
    out = dict(all_shared=compare_tables(paper,table),
               publication_standard_DEGs=compare_tables(paper,table,calls(paper)),
               publication_BH=check_bh(paper), result_BH=check_bh(table))
    rule = known_rule(spec.get('publication_rule'))
    labels = p['private']/'publication_original_labels.tsv'
    if labels.exists():
        labels_d = read_original_labels(labels)
        selected = {k for k,v in labels_d.items() if v in ('up','down')}
        out['publication_original_DEGs'] = compare_tables(paper,table,selected)
        out['original_calls'] = original_labels_comparison(labels,table)
    elif rule:
        selected = calls(paper,**rule)
        out['publication_original_DEGs'] = compare_tables(paper,table,selected)
        out['original_calls'] = dict(rule=rule,paper_DEGs=len(selected),agent_standard_DEGs=len(calls(table)),overlap=len(selected & calls(table)))
    else:
        out['original_calls'] = dict(status='original_gene_level_rule_unavailable')
    with (p['public']/'counts.tsv').open() as stream:
        count_ids = {r['feature_id'] for r in csv.DictReader(stream,delimiter='\t')}
    out['source_coverage'] = source_coverage(paper,count_ids,table)
    return out

def compact(metrics):
    x=metrics['all_shared']; out={k:x[k] for k in ['first_rows','second_rows','shared_rows','first_only_rows','second_only_rows']}
    for f in FIELDS:
        m=x[f]
        out[f] = dict(m['original'])
        if f=='log2_fold_change':
            out[f].update(same_direction=m['same_direction'],within_absolute=m['within_absolute'])
        else:
            out[f].update(negative_log10=m['negative_log10'],ratios=m['ratios'],both_zero=m['both_zero'],one_zero=m['one_zero'])
        out[f].update({k:m[k] for k in ['missing_first','missing_second','missing_pairs']})
    out['standard_rule']=x['standard_rule']
    out['original_calls']=metrics['original_calls']
    out['source_coverage']=metrics['source_coverage']
    return out

def capture_first(study):
    p=paths(study); result=read_json(p['ep']/'result.json')
    record=dict(study_id=study,created_utc=now(),status=result['status'],
                independence='Independent source-first reviewer; no investigator numerical explanations read. This capture precedes reviewer controlled fits.',
                source_hashes={})
    for base in [p['ep'],p['public'],p['private']]:
        for item in base.rglob('*'):
            if not item.is_file(): continue
            if base==p['ep'] and not (item.parent==base or 'task/work' in str(item)):
                continue
            record['source_hashes'][rel(item)]=sha(item)
    initial=ROOT/'results/publication-expansion/source-review-001'/study/'initial.json'
    record['source_hashes'][rel(initial)]=sha(initial)
    source_review=read_json(initial)
    originals=source_review.get('source_sha256',source_review.get('sources',{}).get('local_original_sha256',{}))
    for name,expected in originals.items():
        observed=sha(ROOT/name)
        if observed!=expected: raise ValueError('Original source changed: '+name)
        record['source_hashes'][name]=observed
    table_path=p['ep']/'task/work/primary_results.tsv'
    if table_path.exists():
        table=read_table(table_path)
        record['table_present']=True
        record['table_path']=rel(table_path)
        record['execution_linked']=produced_by_execution(p['ep']/'task','work/primary_results.tsv',read_json(p['ep']/'trace.json'))
        metrics=comparisons(study,table)
        record['first_run_summary']=compact(metrics)
        new_json(p['output']/'first_comparison.json',metrics)
    else:
        record['table_present']=False
        record['first_run_summary']=dict(status=result['status'],table_rows=0)
    new_json(p['output']/'first_capture.json',record)
    return record

if __name__=='__main__':
    r=capture_first(sys.argv[1])
    print(json.dumps(dict(study_id=r['study_id'],status=r['status'],summary=r['first_run_summary']),indent=2))
