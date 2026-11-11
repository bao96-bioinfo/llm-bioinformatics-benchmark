from pathlib import Path
import sys,shutil,json
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from ai4de.runtime import load_verified_runtime
from instruction_study.qualification import execute_once
from ai4de.artifacts import sha256_file,write_new_json
from instruction_study.numerics import read_table,compare_tables,FIELDS
b=ROOT/'results/publication-expansion/gap-review-metabolic-001/GSE193544';d=b/'boundary_sensitivity';i=d/'input';w=d/'work';i.mkdir(parents=True,exist_ok=True);w.mkdir(exist_ok=True)
assert (b/'residual_boundary_hypotheses.json').is_file()
for s,t in [(b/'controlled/full_family_beta_prior/work/controlled_dds.rds',i/'controlled_dds.rds'),(ROOT/'analysis/publication-expansion/metabolic-001/dispersion_boundary.R',w/'dispersion_boundary.R')]:
 if not t.exists():shutil.copyfile(s,t)
 assert sha256_file(s)==sha256_file(t)
runtime=load_verified_runtime(ROOT/'data/runtime/evaluation-001/runtime.json');runtime['protocol']={'suite':'capability'}
execute_once(i,w,runtime,dict(action='run_code',path='work/dispersion_boundary.R',args=[]),d/'execution.json')
paper=read_table(ROOT/'data/publication-expansion/screening-metabolic-001/GSE193544/publication.tsv');before=read_table(b/'controlled/full_family_beta_prior/work/alpha05_noif_nocooks.tsv');after=read_table(w/'boundary_sensitivity.tsv')
comparison={'before':compare_tables(paper,before),'after':compare_tables(paper,after),'intervention':compare_tables(before,after)}
write_new_json(d/'comparisons.json',comparison)
print({f:(comparison['before'][f]['original']['mse'],comparison['after'][f]['original']['mse']) for f in FIELDS})
