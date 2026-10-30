"""Run a study's isolated diagnostic in an explicit, recorded Docker image."""
from pathlib import Path
import argparse,datetime,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser();p.add_argument('study');p.add_argument('--image',default='sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc');p.add_argument('--script',default='fit.R');p.add_argument('--label',default='');a=p.parse_args()
inp=ROOT/'data/manuscript_reanalysis'/a.study;out=ROOT/'results/manuscript_reanalysis'/a.study;out.mkdir(parents=True,exist_ok=True)
script=ROOT/'analysis/reanalysis'/a.study/a.script
cmd=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--cpus','2','--memory','8g','--tmpfs','/tmp:rw,noexec,nosuid,size=1g','--mount',f'type=bind,src={inp},dst=/input,readonly','--mount',f'type=bind,src={out},dst=/output','--mount',f'type=bind,src={script},dst=/audit.R,readonly',a.image,'Rscript','/audit.R']
start=datetime.datetime.now(datetime.timezone.utc).isoformat()
suffix=('_'+a.label) if a.label else ''
with (out/f'stdout{suffix}.txt').open('w') as stdout,(out/f'stderr{suffix}.txt').open('w') as stderr:r=subprocess.run(cmd,stdout=stdout,stderr=stderr)
record={'study_id':a.study,'command':cmd,'image':a.image,'script_sha256':hashlib.sha256(script.read_bytes()).hexdigest(),'started_at':start,'finished_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'returncode':r.returncode,'input_sha256':{str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inp.glob('*.tsv')}}
(out/f'execution{suffix}.json').write_text(json.dumps(record,indent=2)+'\n')
print((out/f'stdout{suffix}.txt').read_text());print((out/f'stderr{suffix}.txt').read_text()[-2000:]);raise SystemExit(r.returncode)
