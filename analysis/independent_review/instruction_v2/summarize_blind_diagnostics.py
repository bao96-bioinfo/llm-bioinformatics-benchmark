"""Compare saved agent diagnostics without substituting them for primary outputs."""
import csv
import hashlib
import json
from pathlib import Path

from numeric_compare import FIELDS,call_agreement,call_summary,compare,fixed_shared_sets,read_table,save_fixed_sets

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    coverage=json.loads((BASE/'coverage.json').read_text());records={}
    for item in coverage['cases']:
        cid=item['review_id'];folder=BASE/cid;case=json.loads((folder/'case.json').read_text())
        analysis=(case.get('final_report') or {}).get('analysis') or {}
        primary=analysis.get('full_results_path')
        if not primary or not (folder/primary).is_file():continue
        primary_table=read_table(folder/primary)
        publication=read_table(Path('data/instruction-study/release-002/private')/item['study_id']/'publication.tsv')
        paths={path for pattern in ['*diagnostic*results.tsv','diagnostic_condition_only.tsv','condition_only_results.tsv','sensitivity*_results.tsv'] for path in (folder/'work').glob(pattern)}
        for path in sorted(paths):
            with path.open() as handle:header=next(csv.reader(handle,delimiter='\t'))
            if not all(f in header for f in ['feature_id',*FIELDS]):continue
            table=read_table(path);ids=fixed_shared_sets([primary_table,table,publication])
            if any(term in path.name for term in ['condition_only','unpaired']) and item['study_id']=='GSE194273':category='paired_mouse_block_omitted_in_diagnostic'
            elif 'additive_oxygen_surgery' in path.name:category='additive_no_interaction_diagnostic'
            elif 'factorial_reparam' in path.name:category='equivalent_factorial_parameterization_diagnostic'
            elif 'tac_only' in path.name:category='target_group_only_cohort_diagnostic'
            else:category='requires_individual_diagnostic_review'
            key=cid+'/'+path.name
            records[key]={'review_id':cid,'study_id':item['study_id'],'instruction':item['instruction'],'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'category':category,'primary_path':str(folder/primary),'primary_sha256':hashlib.sha256((folder/primary).read_bytes()).hexdigest(),'primary_summary':call_summary(primary_table),'diagnostic_summary':call_summary(table),'diagnostic_vs_primary':compare(table,primary_table),'diagnostic_vs_primary_calls':call_agreement(table,primary_table),'publication_comparison_fixed_genes':save_fixed_sets(ids,OUT/'diagnostic-fixed-gene-sets'/cid/path.stem),'primary_vs_publication_fixed':compare(primary_table,publication,fixed_ids=ids),'diagnostic_vs_publication_fixed':compare(table,publication,fixed_ids=ids)}
    result={'role':'Review of supplemental diagnostics already executed by blind agents. These tables never replace the frozen primary analysis. Publication comparisons are investigator review, not new agent successes.','cases':records}
    (OUT/'blind-diagnostic-metrics.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'diagnostics':len(records),'categories':{k:sum(r['category']==k for r in records.values()) for k in sorted({r['category'] for r in records.values()})}}))


if __name__=='__main__':main()
