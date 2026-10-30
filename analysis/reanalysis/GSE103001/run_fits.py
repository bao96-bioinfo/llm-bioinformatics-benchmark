"""Execute one study's isolated diagnostic script and save command, hashes and logs."""
from pathlib import Path
import argparse,datetime,hashlib,json,subprocess
p=argparse.ArgumentParser();p.add_argument('study');p.add_argument('--image',default='sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc')
p.add_argument('--script',default='fit.R');p.add_argument('--output-name',default='fits')
a=p.parse_args();root=Path(__file__).resolve().parents[3]
inp=root/'data/manuscript_reanalysis'/a.study
out=root/'results/manuscript_reanalysis'/a.study/a.output_name;out.mkdir(parents=True,exist_ok=True)
script=root/'analysis/reanalysis'/a.study/a.script
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
cmd=['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
     '--cpus','1','--memory','6g','--tmpfs','/tmp:rw,noexec,nosuid,size=1g',
     '--mount',f'type=bind,src={inp},dst=/input,readonly','--mount',f'type=bind,src={out},dst=/output',
     '--mount',f'type=bind,src={script},dst=/fit.R,readonly',a.image,'Rscript','/fit.R']
rec={'study_id':a.study,'command':cmd,'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
     'script_sha256':sha(script),'inputs':{x.name:sha(x) for x in inp.glob('*.tsv')},'image':a.image}
with (out/'stdout.txt').open('w') as stdout,(out/'stderr.txt').open('w') as stderr:
 r=subprocess.run(cmd,stdout=stdout,stderr=stderr,timeout=2400)
rec.update(returncode=r.returncode,finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
           outputs={x.name:sha(x) for x in out.glob('*') if x.is_file() and x.name!='execution.json'})
(out/'execution.json').write_text(json.dumps(rec,indent=2)+'\n')
print(a.study,r.returncode,flush=True)
raise SystemExit(r.returncode)
