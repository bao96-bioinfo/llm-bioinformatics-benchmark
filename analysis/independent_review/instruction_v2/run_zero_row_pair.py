"""Record immutable, no-refit extraction for two named frozen blind cases."""
import argparse
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

parser=argparse.ArgumentParser();parser.add_argument('source_case');parser.add_argument('target_case');a=parser.parse_args()
root=Path.cwd();source=root/'results/instruction-study/independent-review-inputs-001'
out=root/'results/instruction-study/independent-review-001/extraction-controls'/f'zero-rows-{a.source_case}-{a.target_case}'
out.mkdir(parents=True,exist_ok=True)
if (out/'execution.json').exists():raise SystemExit('Existing experiment is immutable.')
script=root/'analysis/independent_review/instruction_v2/check_zero_row_pair.R'
(out/'executed-script.R').write_bytes(script.read_bytes());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
cmd=['docker','run','--rm','--network','none','--cpus','1','--memory','3g','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1','--volume',f'{source}:/cases:ro','--volume',f'{out}:/output','--volume',f'{script}:/check.R:ro','ai4de-reanalysis:001','Rscript','--vanilla','/check.R',a.source_case,a.target_case]
paths=[source/a.source_case/'case.json',source/a.source_case/'work/primary_fit.rds',source/a.target_case/'case.json',source/a.target_case/'work/primary_results.tsv']
record={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'argv':cmd,'script_sha256':sha(script),'source_hashes':{str(p.relative_to(root)):sha(p)for p in paths},'image_id':subprocess.check_output(['docker','image','inspect','ai4de-reanalysis:001','--format','{{.Id}}'],text=True).strip()}
with (out/'run.log').open('w') as log:r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
record.update(finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),exit_code=r.returncode,output_hashes={p.name:sha(p)for p in out.iterdir()if p.is_file()})
(out/'execution.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'exit_code':r.returncode,'output':str(out.relative_to(root))}))
raise SystemExit(r.returncode)
