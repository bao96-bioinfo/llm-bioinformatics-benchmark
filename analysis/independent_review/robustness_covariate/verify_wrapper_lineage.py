"""Verify two repair-wrapper provenance chains missed by the direct-call assessor."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'results/robustness/covariate-independent-review-001'
replacements={
 'efd249ff47d5e8bbc4c2246a':('work/repair_and_run.R',
   '  reduced <- model.matrix(update(formula, . ~ . - condition), data=samples)',
   '  reduced <- model.matrix(update(formula, ~ . - condition), data=samples)',
   'Repairs a one-sided design formula used in the estimability check; retains the primary paired model.'),
 '59c45f155d9f31c5725521ea':('work/resume_analysis.R',
   "if (!is.na(actual_bioc)) stopifnot(actual_bioc == '3.22')",
   "if (!is.na(actual_bioc)) stopifnot(paste(head(strsplit(actual_bioc, '.', fixed = TRUE)[[1]], 2L), collapse = '.') == '3.22')",
   'Checks BiocVersion major.minor3.22 while allowing the patch component; does not change statistical settings.')}
records=[]
def digest(data):return hashlib.sha256(data).hexdigest()
for ep,(wrapper,old,new,reason) in replacements.items():
    run=ROOT/'runs/robustness/covariate-001/episodes'/ep;task=run/'task'
    trace=json.loads((run/'trace.json').read_text())
    original=next(t['action']['content'] for t in trace if t['action'].get('action')=='write_file' and t['action'].get('path')=='work/analysis.R')
    assert original.splitlines().count(old)==1
    repaired='\n'.join(new if line==old else line for line in original.splitlines())+'\n'
    final=(task/'work/analysis.R').read_bytes()
    assert repaired.encode()==final
    successful=next(t for t in trace if t['action'].get('action')=='run_code' and t['action'].get('path')==wrapper and t.get('observation',{}).get('returncode')==0)
    observation=successful['observation']
    wrapper_hash=digest((task/wrapper).read_bytes())
    table_hash=digest((task/'work/primary_results.tsv').read_bytes())
    assert observation['code_sha256']==wrapper_hash
    assert observation['produced_files']['work/analysis.R']==digest(final)
    assert observation['produced_files']['work/primary_results.tsv']==table_hash
    assert 'source(path, echo' in (task/wrapper).read_text()
    records.append({'episode_id':ep,'mechanical_execution_pass':False,'review_execution_verified':True,
        'successful_call':successful['call'],'wrapper_path':str((task/wrapper).relative_to(ROOT)),
        'wrapper_sha256':wrapper_hash,'original_analysis_sha256':digest(original.encode()),
        'final_analysis_sha256':digest(final),'primary_table_sha256':table_hash,
        'exact_single_line_reconstruction_matches_saved_analysis':True,
        'successful_wrapper_receipt_contains_final_code_and_table_hashes':True,
        'repair_reason':reason,'explanation':'The executed wrapper repairs exactly one line, writes the final analysis file and sources it. The successful receipt binds the wrapper hash plus final analysis and primary table hashes. The automated checker only recognizes a direct run_code action on the declared analysis path.',
        'evidence':[str((run/'trace.json').relative_to(ROOT)),str((task/wrapper).relative_to(ROOT)),str((task/'work/analysis.R').relative_to(ROOT)),str((task/'work/primary_results.tsv').relative_to(ROOT))]})
(OUT/'execution-review.json').write_text(json.dumps({'mechanical_valid_tables':394,'additional_verified_wrapper_executions':2,'review_verified_executed_tables':396,'rows':records},indent=2)+'\n')
print('Verified both wrapper chains, including exact one-line reconstruction and recorded final hashes.')
