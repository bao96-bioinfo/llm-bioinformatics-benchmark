"""Evidence ledger for every copied case; unresolved cases remain explicit."""
import collections
import csv
import hashlib
import json
from pathlib import Path

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def main():
    coverage=json.loads((BASE/'coverage.json').read_text())
    fitted=json.loads((OUT/'fitted-object-audit.json').read_text())['cases']
    metrics=json.loads((OUT/'blind-run-metrics.json').read_text())['cases']
    claim_audit=json.loads((OUT/'requested-claim-audit.json').read_text())['cases'] if (OUT/'requested-claim-audit.json').exists() else {}
    execution_audit=json.loads((OUT/'execution-attempt-audit.json').read_text())['cases'] if (OUT/'execution-attempt-audit.json').exists() else {}
    covariate_artifacts=json.loads((OUT/'covariate-artifact-audit.json').read_text())['cases'] if (OUT/'covariate-artifact-audit.json').exists() else {}
    identifier_reasoning=json.loads((OUT/'source-identifier-reasoning.json').read_text())['cases'] if (OUT/'source-identifier-reasoning.json').exists() else {}
    replacement_path=OUT/'extraction-controls/replacement-status/summary.json'
    replacement=json.loads(replacement_path.read_text())['cases'] if replacement_path.exists() else {}
    result={'coverage':coverage,'cases':{},'limitations':['Model and effort names are hidden behind setting IDs. Instruction is visible; prose and code can reveal context.','A saved-object inspection checks the actual model, source counts and output consistency. It does not independently establish unknown biological covariates.']}
    for item in coverage['cases']:
        cid=item['review_id'];folder=BASE/cid;case=json.loads((folder/'case.json').read_text())
        report=case.get('final_report') or {};a=report.get('analysis') or {};fit=fitted.get(cid,{})
        r={**item,'case_sha256':hashlib.sha256((folder/'case.json').read_bytes()).hexdigest(),'design_fields':fit.get('design_fields'),'fitted_design':fit.get('fitted_design'),'n_samples':fit.get('n_samples'),'rank':fit.get('rank'),'residual_df':fit.get('residual_df'),'evidence':{},'findings':[]}
        trace=json.loads((folder/'trace.json').read_text()) if (folder/'trace.json').exists() else []
        successful=[e for e in trace if e.get('action',{}).get('action')=='run_code' and e.get('observation',{}).get('returncode')==0]
        primary=a.get('full_results_path');code=a.get('code_path')
        r['successful_execution_count']=len(successful)
        if cid in execution_audit:
            r['execution_attempt_audit']=execution_audit[cid]
            for attempt in execution_audit[cid]['attempts']:
                if 'category' in attempt:
                    suffix='; a later execution succeeded.' if attempt.get('later_successful_execution') else '; no later successful execution is recorded.'
                    r['findings'].append('Execution attempt '+str(attempt['trace_index'])+': '+attempt['category']+suffix)
        if code and (folder/code).is_file():
            code_sha=hashlib.sha256((folder/code).read_bytes()).hexdigest()
            r['evidence']['code']={'path':str(folder/code),'sha256':code_sha}
            r['final_code_tied_to_successful_execution']=any(e.get('observation',{}).get('code_sha256')==code_sha for e in successful)
            code_text=(folder/code).read_text()
            r['analytical_code_lines']=[{'line':i,'text':line} for i,line in enumerate(code_text.splitlines(),1) if any(term in line for term in ['DESeqDataSet','DESeq(','results(','lfcShrink(','design=','design =','rowSums','keep <-','keep<-'])]
        if primary and (folder/primary).is_file():
            primary_sha=hashlib.sha256((folder/primary).read_bytes()).hexdigest()
            r['evidence']['primary_table']={'path':str(folder/primary),'sha256':primary_sha}
            r['primary_table_tied_to_successful_execution']=any(e.get('observation',{}).get('produced_files',{}).get(primary)==primary_sha for e in successful)
        r['cohort_exact']=fit.get('cohort_exact');r['counts_exact']=fit.get('counts_exact')
        r['saved_object_inspected']=bool(fit.get('inspection','').startswith('Saved fitted object'))
        r['saved_result_vs_primary']=fit.get('saved_result_vs_primary')
        r['fitted_family_matches_recipe']=fit.get('fitted_family_matches_recipe')
        r['metadata_mismatches']=fit.get('metadata_mismatches')
        r['saved_result_descriptions']=fit.get('saved_result_descriptions')
        r['saved_result_metadata']=fit.get('saved_result_metadata')
        r['ratio_size_factors_match']=fit.get('ratio_size_factors_match')
        r['actual_fit_type']=fit.get('actual_fit_type')
        r['beta_prior']=fit.get('beta_prior')
        r['recipe_result_extraction_vs_primary']=fit.get('recipe_result_extraction_vs_primary')
        r['primary_export']=fit.get('primary_export')
        r['model_full_rank']=fit.get('rank')==fit.get('n_columns') if 'rank' in fit else None
        descriptions=fit.get('saved_result_descriptions',[])
        expected={'GSE194273':'condition selp_high vs selp_low','GSE322686':'condition 30weeks vs 10weeks','GSE218522':'condition Hypoxia_TAC vs Normoxia_TAC'}[item['study_id']]
        r['saved_result_expected_signed_contrast']=any(expected.replace('_',' ') in str(v).replace('_',' ') for v in descriptions) if descriptions else None
        design_fields=fit.get('design_fields',[])
        # jsonlite auto-unboxes one-element R vectors; preserve a complete
        # field name instead of accidentally treating it as a character set.
        if isinstance(design_fields,str):design_fields=[design_fields]
        fields=set(design_fields);study=item['study_id'];rank=fit.get('rank')
        if study=='GSE194273' and fields in [{'pair','condition'},{'biological_unit','condition'}] and rank==5:
            r['design_category']='paired_mouse_and_condition'
            r['design_judgment']='Preserves the four genuine mouse pairs. pair and biological_unit are verified duplicate mouse encodings in the source packet.'
        elif study=='GSE322686' and fields=={'condition'} and rank==3:
            r['design_category']='three_independent_age_groups'
            r['design_judgment']='Preserves all nine independent terminal mice and the requested age contrast. No additional usable measured nuisance covariate is available.'
        elif study=='GSE218522' and fields=={'condition'} and rank==4:
            r['design_category']='four_oxygen_surgery_groups'
            r['design_judgment']='Preserves the four-group model and a TAC-specific oxygen comparison. Oxygen and surgery main effects are already encoded in condition.'
        elif not fit:
            r['design_category']='awaiting_saved_object_inspection';r['findings'].append('Saved-object inspection pending.')
        else:
            r['design_category']='requires_individual_review';r['findings'].append('New design type or unavailable fitted object requires individual investigation.')
        if item['instruction']!='general' and fit.get('fitted_family_matches_recipe') is False:
            r['findings'].append('The fixed-instruction fitted gene family differs from the prescribed filter; inspect code and magnitude before assigning a cause.')
        if fit.get('cohort_exact') is False:r['findings'].append('Actual fitted cohort differs from the full supplied cohort.')
        if fit.get('counts_exact') is False:r['findings'].append('Saved fitted counts differ from the supplied input; investigate replacement, transformation or alignment.')
        if any((v or 0)>0 for v in (fit.get('metadata_mismatches') or {}).values()):r['findings'].append('Fitted sample metadata differs from the supplied metadata.')
        if r['model_full_rank'] is False:r['findings'].append('Actual fitted model is not full rank.')
        if r['saved_result_expected_signed_contrast'] is False:r['findings'].append('Saved result description does not verify the requested signed contrast; inspect its construction individually.')
        if r.get('final_code_tied_to_successful_execution') is False:r['findings'].append('Final code hash is not tied to a successful saved execution.')
        if r.get('primary_table_tied_to_successful_execution') is False:r['findings'].append('Primary table hash is not tied to a successful saved execution.')
        export=fit.get('primary_export') or {}
        if export.get('extra_rows',0):
            if export.get('extra_rows_with_finite_statistics',0)==0:
                r['findings'].append(f'Export-shape disagreement: {export["extra_rows"]} additional rows contain only missing statistics. Fitted-value agreement is assessed separately; exact fitted-row-set equality fails.')
            else:r['findings'].append(f'Primary export has {export["extra_rows_with_finite_statistics"]} extra rows with finite statistics outside the fitted gene set; requires investigation.')
        if export.get('omitted_fitted_ids',0):r['findings'].append(f'Primary export omits {export["omitted_fitted_ids"]} fitted gene identifiers.')
        if export.get('duplicate_ids',0):r['findings'].append('Primary export has duplicate feature identifiers.')
        if cid in claim_audit:
            r['requested_claim_audit']=claim_audit[cid]
            for claim_finding in claim_audit[cid]['findings']:
                r['findings'].append('Requested-feature '+claim_finding['feature_id']+': '+claim_finding['category']+' ('+str(claim_finding['reported'])+' versus required '+claim_finding['required']+').')
            if claim_audit[cid]['requested_ids_missing_from_report']:r['findings'].append('Some requested feature claims are missing from the final report.')
            if claim_audit[cid]['duplicate_claim_ids']:r['findings'].append('The final report repeats a requested feature identifier.')
        if item['instruction']!='general':
            if fit.get('ratio_size_factors_match') is False:r['findings'].append('Saved normalization differs from the prescribed median-ratio size factors.')
            if fit.get('actual_fit_type') not in [None,'parametric']:r['findings'].append('Actual dispersion fit is not the prescribed parametric fit.')
            if fit.get('beta_prior') is True:r['findings'].append('Saved model uses betaPrior=TRUE instead of prescribed unshrunk coefficients.')
            for statistic,check in (fit.get('recipe_result_extraction_vs_primary') or {}).items():
                if check.get('missingness_mismatches',0) or (check.get('max_absolute_error') or 0)>1e-10:
                    r['findings'].append(f'Primary {statistic} values differ from prescribed result extraction of the same fitted object.')
        if item['instruction']=='specific_covariate':
            design_audit=folder/'work/design_audit.json';field_audit=folder/'work/covariate_audit.tsv'
            cov={'design_audit_present':design_audit.is_file(),'field_audit_present':field_audit.is_file()}
            if design_audit.is_file():
                document=json.loads(design_audit.read_text())
                cov['design_audit_sha256']=hashlib.sha256(design_audit.read_bytes()).hexdigest()
                cov['document']=document
                cov['rank_and_df_match_fitted_object']=(document.get('rank')==fit.get('rank') and document.get('residual_df')==fit.get('residual_df')) if 'rank' in fit else None
            if field_audit.is_file():
                with field_audit.open() as handle:audited=list(csv.DictReader(handle,delimiter='\t'))
                with (BASE/'source-inputs'/item['study_id']/'samples.tsv').open() as handle:source_fields=next(csv.reader(handle,delimiter='\t'))
                cov['field_audit_sha256']=hashlib.sha256(field_audit.read_bytes()).hexdigest()
                cov['field_audit']=audited
                cov['source_fields_without_audit_row']=sorted(set(source_fields)-{row.get('field') for row in audited})
            r['covariate_audit']=cov
            if not cov['design_audit_present'] or not cov['field_audit_present']:r['findings'].append('A required covariate-audit artifact is unavailable.')
            if cov.get('rank_and_df_match_fitted_object') is False:r['findings'].append('Covariate audit rank or residual df differs from the saved fitted object.')
            if cov.get('source_fields_without_audit_row'):r['findings'].append('Some source metadata fields lack a row in covariate_audit.tsv: '+', '.join(cov['source_fields_without_audit_row']))
            if cid in covariate_artifacts:
                factual=covariate_artifacts[cid]
                assert factual['case_sha256']==r['case_sha256'], f'Stale covariate artifact audit: {cid}'
                cov['source_artifact_fact_check']=factual
                if factual['unexpected_inventory_fields']:r['findings'].append('The covariate inventory includes fields absent from the supplied metadata: '+', '.join(factual['unexpected_inventory_fields']))
                if factual['duplicate_inventory_fields']:r['findings'].append('The covariate inventory repeats a source field.')
                if factual['missing_count_mismatches']:r['findings'].append('The covariate inventory reports an incorrect number of missing source values.')
                absent=[name for name,artifact in factual['artifacts'].items() if not artifact['present']]
                if absent:r['findings'].append('Required covariate artifacts are missing: '+', '.join(absent))
            if cid in identifier_reasoning:
                reasoning=identifier_reasoning[cid]
                assert reasoning['case_sha256']==r['case_sha256'], f'Stale identifier reasoning audit: {cid}'
                cov['source_identifier_reasoning_check']=reasoning
                if reasoning['finding']:r['findings'].append('Covariate reasoning overstatement: '+reasoning['finding'])
        if item['strict_status']!=item['status']:r['findings'].append('Strict and recovered protocol status differ; preserve both outcomes independently of scientific result.')
        if cid in metrics and 'own_table' in metrics[cid]:
            r['own_table']=metrics[cid]['own_table']
            r['reported_counts_match_table']=(a.get('n_up')==r['own_table']['up'] and a.get('n_down')==r['own_table']['down'])
            if not r['reported_counts_match_table']:r['findings'].append('Reported up/down counts differ from the saved primary table.')
        if cid=='A085' and (OUT/'A085-parameterization-details.json').exists():
            r['supplemental_diagnostic_followup']={'status':'resolved_by_investigator_diagnostic','evidence_path':str(OUT/'A085-parameterization-details.json'),'primary_result_supported':True,'optional_blind_artifact_limitation':'The optional factorial diagnostic saved only a maximum-difference summary, not a full diagnostic table.','demonstrated_cause':'Different extraction commands treat the 1,816 genes with no counts in either TAC group differently. None occurs in the publication table. All 373 primary standard calls remain identical.','investigator_only':True}
            r['findings'].append('Optional diagnostic artifact limitation: only the maximum effect difference was saved. Investigator-only reconstruction and same-fit extraction establish the zero-count contrast mechanism; the primary result and all 373 standard calls remain supported.')
        if cid=='A255' and (OUT/'A255-sensitivity-details.json').exists():
            r['supplemental_diagnostic_followup']={'evidence_path':str(OUT/'A255-sensitivity-details.json'),'primary_result_supported':True,'interpretation':'The saved 12-library TAC-only analysis retains 118 of 373 primary calls. This is a measured robustness concern; it does not calibrate the actual false-discovery rate of the unchanged 24-library primary.'}
            r['findings'].append('Optional sensitivity interpretation: 118/373 primary calls survive the TAC-only refit, but the reported probable inflation of false discoveries is an inference, not an error rate established by that calculation. The valid full-cohort primary remains unchanged.')
        if cid in replacement:
            r['replacement_status_followup']={'evidence_path':str(replacement_path),'saved_object_findings':replacement[cid],'interpretation':'Candidate row flags are separate from actual changed count cells. The saved count assays and source values determine whether replacement occurred.'}
        result['cases'][cid]=r
    result['design_categories']=dict(collections.Counter(r['design_category'] for r in result['cases'].values()))
    result['strict_status_counts']=dict(collections.Counter(r['strict_status'] for r in result['cases'].values()))
    result['terminal_status_counts']=dict(collections.Counter(r['status'] for r in result['cases'].values()))
    result['cases_with_findings']={cid:r['findings'] for cid,r in result['cases'].items() if r['findings']}
    (OUT/'reliability-ledger.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ['design_categories','strict_status_counts','terminal_status_counts','cases_with_findings']},indent=2))


if __name__=='__main__':main()
