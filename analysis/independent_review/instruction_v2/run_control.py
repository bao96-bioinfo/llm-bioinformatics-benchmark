"""Execute one isolated diagnostic at a time and retain exact invocation provenance."""
import argparse
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

parser=argparse.ArgumentParser()
parser.add_argument('study',choices=['GSE194273','GSE322686','GSE218522'])
parser.add_argument('family')
parser.add_argument('model',default='baseline',nargs='?')
parser.add_argument('--image')
parser.add_argument('--engine',choices=['deseq2','edger334','edger_current'],default='deseq2')
parser.add_argument('--supplemental',action='store_true',help='Keep a targeted episode diagnostic separate from the main reconstruction comparison.')
args=parser.parse_args()
root=Path.cwd()
if args.image is None:args.image='ai4de-reanalysis-legacy:001' if args.engine=='edger334' else 'ai4de-reanalysis:001'
script=root/'analysis/independent_review/instruction_v2'/('fit_deseq2_controls.R' if args.engine=='deseq2' else 'fit_edger_controls.R')
inputs=root/'results/instruction-study/independent-review-inputs-001/source-inputs'/args.study
publication=root/'data/instruction-study/release-002/private'/args.study/'publication.tsv'
identity=f'{args.family}-{args.model}' if args.engine=='deseq2' else f'{args.engine}-{args.family}-{args.model}'
out=root/'results/instruction-study/independent-review-001'/('supplemental-controls' if args.supplemental else 'controls')/args.study/identity
out.mkdir(parents=True,exist_ok=True)
if (out/'execution.json').exists():
    raise SystemExit('Retain the existing execution; choose a new control identity rather than overwrite.')
snapshot=out/'executed-script.R'
snapshot.write_bytes(script.read_bytes())
cmd=['docker','run','--rm','--network','none','--cpus','1','--memory','3g','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1','--volume',f'{inputs}:/input:ro','--volume',f'{publication}:/publication.tsv:ro','--volume',f'{script}:/analysis.R:ro','--volume',f'{out}:/output',args.image,'Rscript','--vanilla','/analysis.R',args.study,args.family,args.model,args.engine]
hash_file=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
record={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'argv':cmd,'script_sha256':hash_file(script),'script_snapshot':str(snapshot.relative_to(root)),'input_sha256':{p.name:hash_file(p) for p in inputs.iterdir() if p.is_file()},'publication_sha256':hash_file(publication),'image_id':subprocess.check_output(['docker','image','inspect',args.image,'--format','{{.Id}}'],text=True).strip(),'analysis_role':'investigator-only control; preserves original episodes'}
with (out/'run.log').open('w') as log:
    result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
record.update(finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),exit_code=result.returncode,output_sha256={p.name:hash_file(p) for p in out.iterdir() if p.is_file()})
(out/'execution.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'output':str(out.relative_to(root)),'exit_code':result.returncode}))
if (out/'summary.json').exists():print((out/'summary.json').read_text())
raise SystemExit(result.returncode)
