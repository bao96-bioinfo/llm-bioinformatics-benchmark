from pathlib import Path
import sys,json,shutil
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from ai4de.runtime import load_verified_runtime
from instruction_study.qualification import execute_once
from ai4de.artifacts import sha256_file,write_new_json
base=ROOT/'results/publication-expansion/gap-review-metabolic-001/GSE193544'
dest=base/'residual_investigation';inputs=dest/'input';work=dest/'work';inputs.mkdir(parents=True,exist_ok=True);work.mkdir(exist_ok=True)
sources=[(base/'controlled/full_family_beta_prior/work/controlled_dds.rds',inputs/'controlled_dds.rds'),(ROOT/'analysis/publication-expansion/metabolic-001/inspect_dispersion.R',work/'inspect_dispersion.R')]
for source,target in sources:
 if not target.exists():shutil.copyfile(source,target)
 assert sha256_file(source)==sha256_file(target)
runtime=load_verified_runtime(ROOT/'data/runtime/evaluation-001/runtime.json');runtime['protocol']={'suite':'capability'}
if not (dest/'source_hashes.json').exists():write_new_json(dest/'source_hashes.json',{str(s.relative_to(ROOT)):sha256_file(s) for s,t in sources})
execute_once(inputs,work,runtime,dict(action='run_code',path='work/inspect_dispersion.R',args=[]),dest/'execution.json')
print((work/'residual_outlier_fit_diagnostics.tsv').read_text())
