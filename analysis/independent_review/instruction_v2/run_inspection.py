"""Run one read-only saved-fit audit, recording a versioned execution log."""
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

root=Path.cwd()
source=root/'results/instruction-study/independent-review-inputs-001'
out=root/'results/instruction-study/independent-review-001'
script=root/'analysis/independent_review/instruction_v2/inspect_frozen_fits.R'
coverage=json.loads((source/'coverage.json').read_text())
hash_file=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
case_hashes={p.parent.name:hash_file(p) for p in source.glob('A*/case.json')}
script_hash=hash_file(script)
previous=json.loads((out/'fitted-object-audit.json').read_text()) if (out/'fitted-object-audit.json').exists() else {'cases':{}}
selected=[cid for cid,sha in sorted(case_hashes.items()) if previous['cases'].get(cid,{}).get('case_sha256')!=sha or previous['cases'].get(cid,{}).get('inspector_script_sha256')!=script_hash]
if not selected:
    print(json.dumps({'available':coverage['available'],'new_inspections':0,'note':'Cached inspections match immutable case and inspector hashes.'}))
    raise SystemExit(0)
stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
logdir=out/'inspection-executions'/stamp
logdir.mkdir(parents=True)
(logdir/'executed-script.R').write_bytes(script.read_bytes())
cmd=['docker','run','--rm','--network','none','--cpus','1','--memory','3g','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1','--volume',f'{source}:/cases:ro','--volume',f'{logdir}:/output','--volume',f'{script}:/inspection.R:ro','ai4de-reanalysis:001','Rscript','--vanilla','/inspection.R',*selected]
record={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'argv':cmd,'script_sha256':script_hash,'coverage':coverage,'selected_ids':selected,'case_json_sha256':case_hashes,'image_id':subprocess.check_output(['docker','image','inspect','ai4de-reanalysis:001','--format','{{.Id}}'],text=True).strip()}
with (logdir/'run.log').open('w') as log:
    result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
record.update(finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),exit_code=result.returncode)
if result.returncode==0 and (logdir/'fitted-object-audit.json').exists():
    content=(logdir/'fitted-object-audit.json').read_bytes()
    record['output_sha256']=hashlib.sha256(content).hexdigest()
    fresh=json.loads(content)
    for cid,row in fresh['cases'].items():
        row['case_sha256']=case_hashes[cid]
        row['inspector_script_sha256']=script_hash
        row['inspection_execution']=str(logdir.relative_to(root))
        previous['cases'][cid]=row
    previous['role']=fresh['role'];previous['latest_execution']=str(logdir.relative_to(root));previous['latest_VmHWM']=fresh['VmHWM']
    (out/'fitted-object-audit.json').write_text(json.dumps(previous,indent=2)+'\n')
(logdir/'execution.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'available':coverage['available'],'exit_code':result.returncode,'execution':str(logdir.relative_to(root))}))
raise SystemExit(result.returncode)
