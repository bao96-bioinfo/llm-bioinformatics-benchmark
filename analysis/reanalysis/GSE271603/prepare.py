"""Verify frozen numeric counts against original deposited files without mutation."""
from pathlib import Path
import csv,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'src'))
from ai4de.staging import load_counts
STUDY=Path(__file__).parent.name
specpath=ROOT/'configs/studies'/f'{STUDY}.json';spec=json.loads(specpath.read_text())
counts,dropped=load_counts(spec,{s['path']:specpath.parent/s['path'] for s in spec['sources']})
inp=ROOT/f'data/capability/release-001/cases/{STUDY}/specific/input';out=ROOT/'data/manuscript_reanalysis'/STUDY;out.mkdir(parents=True,exist_ok=True)
with (inp/'counts.tsv').open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
ids=[x['sample_id'] for x in spec['samples']]
assert len(rows)==len(counts) and all([int(r[c]) for c in ids]==counts[r['feature_id']] for r in rows)
for name in ('counts.tsv','samples.tsv','annotation.tsv'):shutil.copyfile(inp/name,out/name)
checks={'n_samples':len(ids),'n_features':len(rows),'source_count_mismatches':0,'counter_ids':[r['feature_id'] for r in rows if r['feature_id'].startswith('__')],'declared_dropped_features':dropped,'source_sha256':{str((specpath.parent/s['path']).resolve().relative_to(ROOT)):hashlib.sha256((specpath.parent/s['path']).read_bytes()).hexdigest() for s in spec['sources'] if s['role'] in ('counts','metadata')}}
(out/'preparation.json').write_text(json.dumps(checks,indent=2)+'\n');print(STUDY,checks['n_samples'],checks['n_features'])
