"""Read-only explanation of the non-near-zero Selp sign-reversal exception."""
import csv
import hashlib
import json
from pathlib import Path

from numeric_compare import read_table

BASE=Path('results/instruction-study/independent-review-inputs-001/source-inputs/GSE194273')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    gene='ENSMUSG00000076547.2'
    with (BASE/'counts.tsv').open() as h:row=next(r for r in csv.DictReader(h,delimiter='\t') if r['feature_id']==gene)
    with (BASE/'samples.tsv').open() as h:samples=list(csv.DictReader(h,delimiter='\t'))
    counts=[{'sample_id':r['sample_id'],'condition':r['condition'],'pair':r['pair'],'count':int(row[r['sample_id']])} for r in samples]
    details={'role':'Read-only investigator comparison of an actual blind-run sign reversal, source counts and existing controlled outputs; no new model fit.',
             'feature_id':gene,'gene_name':'Igkv4-70','source_counts':counts,
             'libraries_with_at_least_10_reads':sum(r['count']>=10 for r in counts),'controls':{},'source_sha256':{str(BASE/name):hashlib.sha256((BASE/name).read_bytes()).hexdigest() for name in ['counts.tsv','samples.tsv']}}
    for path in sorted((OUT/'controls/GSE194273').glob('*/results.tsv')):
        details['controls'][path.parent.name]={'values':read_table(path).get(gene),'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (OUT/'direction-outlier-details.json').write_text(json.dumps(details,indent=2)+'\n')
    print(json.dumps(details,indent=2))


if __name__=='__main__':main()
