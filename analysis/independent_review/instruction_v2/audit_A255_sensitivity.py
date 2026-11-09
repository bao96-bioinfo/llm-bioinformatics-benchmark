"""Check the saved blind-agent TAC-only sensitivity without refitting it."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

BASE=Path('results/instruction-study/independent-review-inputs-001/A255')
OUT=Path('results/instruction-study/independent-review-001')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    code=BASE/'work/sensitivity_tac_only.R';table=BASE/'work/sensitivity_tac_only_results.tsv'
    summary=BASE/'work/sensitivity_tac_only_summary.json';pca=BASE/'work/qc_pca.tsv'
    trace=json.loads((BASE/'trace.json').read_text())
    executions=[]
    for i,event in enumerate(trace):
        observation=event.get('observation',{})
        if observation.get('returncode')==0 and observation.get('code_sha256')==sha(code):
            assert observation['produced_files']['work/sensitivity_tac_only_results.tsv']==sha(table)
            assert observation['produced_files']['work/sensitivity_tac_only_summary.json']==sha(summary)
            executions.append({'trace_index':i,'code_sha256':sha(code),'table_sha256':sha(table),'summary_sha256':sha(summary),'returncode':0})
    assert len(executions)==1
    with pca.open() as handle:rows=list(csv.DictReader(handle,delimiter='\t'))
    spread={group:{'n':sum(row['condition']==group for row in rows),
                   'PC1_sample_standard_deviation':float(np.std([float(row['PC1']) for row in rows if row['condition']==group],ddof=1))}
            for group in sorted({row['condition'] for row in rows})}
    diagnostic=json.loads((OUT/'blind-diagnostic-metrics.json').read_text())['cases']['A255/sensitivity_tac_only_results.tsv']
    result={'role':'Read-only independent review of a supplemental analysis already executed by the publication-blind agent. No investigator model is fitted.',
            'case_sha256':sha(BASE/'case.json'),'command':'.venv/bin/python analysis/independent_review/instruction_v2/audit_A255_sensitivity.py','script_sha256':sha(Path(__file__)),
            'artifacts':{str(path):sha(path) for path in [code,table,summary,pca,BASE/'trace.json']},
            'successful_execution_bindings':executions,'agent_reported_dispersion_summary':json.loads(summary.read_text()),
            'PC1_spread_recomputed_from_saved_coordinates':spread,
            'numeric_table_check':diagnostic,
            'review_finding':'The saved TAC-only sensitivity establishes substantial call-set sensitivity and greater sample spread within TAC groups. It does not measure the actual false-discovery rate of the full-cohort primary fit. Removing Sham samples also re-estimates normalization, dispersion trends and independent filtering, so the changed calls do not isolate dispersion alone. The primary fit retains all 24 samples and is unchanged.',
            'additional_claim':'The final report describes the primary calls as probably anti-conservative or likely optimistic. This is an inference from the diagnostic, not an independently calibrated error-rate result.',
            'saved_object_limit':'No separate TAC-only fitted object is saved. The diagnostic table, code, summary and successful execution hashes are available; the dispersion medians are reported from that executed summary rather than independently re-extracted from a diagnostic fitted object.'}
    (OUT/'A255-sensitivity-details.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'successful_diagnostic_execution':True,'primary_calls':diagnostic['primary_summary']['up']+diagnostic['primary_summary']['down'],'diagnostic_calls':diagnostic['diagnostic_summary']['up']+diagnostic['diagnostic_summary']['down'],'call_agreement':diagnostic['diagnostic_vs_primary_calls'],'PCA_spread':spread},indent=2))


if __name__=='__main__':main()
