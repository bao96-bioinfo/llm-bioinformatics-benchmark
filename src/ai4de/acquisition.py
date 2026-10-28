"""Explicit reconstruction of a deposited XLOC-to-symbol codebook, never alias guessing."""
from collections import Counter
import csv
import gzip
from pathlib import Path


def original_symbol_codebook(source,output):
    opener=gzip.open if Path(source).suffix=='.gz' else open
    with opener(source,'rt') as stream:rows=list(csv.DictReader(stream,delimiter='\t'))
    counts=Counter(r['gene'] for r in rows if ',' not in r['gene'])
    with Path(output).open('x') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n')
        writer.writerow(['feature_id','gene_name','gene_biotype','mapping_status'])
        for row in rows:
            name=row['gene'];status='ambiguous_multiple_names' if ',' in name else 'repeated_symbol' if counts[name]>1 else 'single_original_symbol'
            writer.writerow([row['gene_id'],name if status=='single_original_symbol' else '','',status])
