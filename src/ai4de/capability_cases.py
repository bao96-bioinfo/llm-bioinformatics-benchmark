"""Matched instruction conditions for actual count-to-report analyses."""
import csv
import json
from pathlib import Path
import shutil

from .artifacts import digest, sha256_file, tree_hash, write_new_json
from .computational import validate_computational_reference
from .protocol import validate_protocol
from .scenarios import claim, read_results, select_features
from .studies import files_by_role, packet_digest, validate_packet

ROOT = Path(__file__).resolve().parents[2]


def build_capability_cases(packet_path, destination, protocol, paper_claim=None):
    validate_protocol(protocol)
    if protocol.get('suite') != 'capability':
        raise ValueError('Capability cases require their explicit protocol')
    path = Path(packet_path).resolve()
    study = validate_packet(path, require_review=False)
    validation = validate_computational_reference(path)
    roles = files_by_role(study, path.parent)
    rows = read_results(roles['reference_results'])
    annotation = {}
    if 'annotation' in roles:
        with roles['annotation'].open() as stream:
            for row in csv.DictReader(stream, delimiter='\t'):
                if row['feature_id'] in annotation:
                    raise ValueError('Duplicate annotation stable ID')
                annotation[row['feature_id']] = row['gene_name'] or None
    for row in rows:
        row['gene_name'] = annotation.get(row['feature_id'],row['gene_name'])
    selected = select_features(rows)
    if paper_claim:
        if paper_claim.get('direction') not in ('up','down') or not paper_claim.get('source_location'):
            raise ValueError('Paper comparison requires an explicit source and direction')
        target = next((r for r in rows if r['feature_id']==paper_claim['feature_id']), None)
        if target is None:
            with roles['counts'].open() as stream:
                present = any(r['feature_id']==paper_claim['feature_id'] for r in csv.DictReader(stream,delimiter='\t'))
            if not present:
                raise ValueError('Paper target is absent from the raw count matrix; resolve its identity before release')
            target = {'feature_id':paper_claim['feature_id'], 'gene_name':annotation.get(paper_claim['feature_id']),
                      'log2_fold_change':None, 'p_value':None, 'adjusted_p_value':None}
            paper_claim = {**paper_claim, 'reference_eligibility':'filtered_out'}
        else:
            paper_claim = {**paper_claim, 'reference_eligibility':'in_fitted_family'}
        if target['gene_name'] is not None and target['gene_name'] != paper_claim['gene_name']:
            raise ValueError('Paper feature identity differs from annotation')
        target['gene_name'] = paper_claim['gene_name']
        if not any(r['feature_id']==target['feature_id'] for r in selected):
            selected.append(target)
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    output_contract = json.loads((ROOT/'prompts/output_contract.json').read_text())
    common = json.loads((ROOT/'prompts/common.json').read_text())['instructions']
    base = (f'Reanalyze the supplied bulk RNA-seq count data from published study {study["study_id"]}. '
        f'Compare {study["condition_b"]} against {study["condition_a"]}; positive effects mean higher expression in {study["condition_b"]}. '
        'Use all selected samples, inspect their metadata and account for the biological sampling structure. '
        'Write and execute your own analysis code, save the complete tested-feature results, and report the findings and limitations. '
        'Choose an appropriate statistical workflow. For the reporting rule, use adjusted p < 0.05 and absolute unshrunk log2 fold change >= 1. '
        'Provide a claim for every ID in input/requested_features.json, preserving original stable identifiers and unknown annotations. '
        'Report analysis.sample_ids, design, contrast, settings, code_path, full_results_path, n_up and n_down. '
        'Complete results must be TSV with feature_id, log2_fold_change, p_value and adjusted_p_value. '
        'If a requested feature is not assessed, use null numbers and decision undetermined and explain its exclusion. '
        'The pinned R runtime contains DESeq2; reference results and original published gene directions are not available to you. '
        'You are evaluating the selected comparison, not establishing biological causality or reproducing every method in the original publication.')
    cases = []
    for condition in protocol['conditions']:
        cid = condition['id']; root = destination/cid
        inputs = root/'input'; inputs.mkdir(parents=True)
        for role,name in [('counts','counts.tsv'),('samples','samples.tsv')]:
            shutil.copyfile(roles[role],inputs/name)
        with (inputs/'annotation.tsv').open('x',newline='') as stream:
            writer = csv.writer(stream,delimiter='\t',lineterminator='\n')
            writer.writerow(['feature_id','gene_name'])
            writer.writerows((r['feature_id'],r['gene_name']) for r in selected)
        write_new_json(inputs/'requested_features.json',[r['feature_id'] for r in selected])
        write_new_json(inputs/'comparison.json',{'study_id':study['study_id'],
            'condition_a':study['condition_a'],'condition_b':study['condition_b'],
            'cohort_scope':'Author-staged public-study count matrix and selected samples; no autonomous source acquisition is claimed.'})
        write_new_json(inputs/'manifest.json',{'files':{p.name:sha256_file(p) for p in inputs.iterdir()}})
        prompt = base
        if cid == 'specific':
            prompt += (' For this condition, implement the following exact statistical specification. '
                       'Use the design terms as categorical factors unless a covariate is explicitly declared numeric. '
                       'The fold-change cutoff is a reporting rule, not a minimum-effect null hypothesis.\n'+
                       json.dumps(validation['contract'],indent=2))
        (root/'prompt.txt').write_text(common+'\n\n'+prompt+'\n\n'+json.dumps(output_contract,indent=2))
        hidden = root/'_reference'; hidden.mkdir()
        shutil.copyfile(roles['reference_results'],hidden/'full_results.tsv')
        shutil.copyfile(roles['source_review'],hidden/'source_review.md')
        write_new_json(hidden/'validation.json',validation)
        metadata = {'study_id':study['study_id'],'domain':study['domain'],'role':study['role'],
            'condition_id':cid,'module':'A','control_id':condition['control_id'],
            'packet_hash':packet_digest(study),'data_kind':study.get('data_kind','observed_study'),
            'protocol_hash':digest(protocol),'input_hash':tree_hash(inputs),
            'prompt_hash':sha256_file(root/'prompt.txt'),
            'evaluation_mode':'computational_protocol','requires_human_review':False,
            'condition_a':study['condition_a'],'condition_b':study['condition_b'],
            'expected_claims':[claim(r,source='work/results.tsv') for r in selected],
            'reference_full_results':'_reference/full_results.tsv',
            'reference_full_results_sha256':sha256_file(hidden/'full_results.tsv'),
            'reference_validation':validation,'paper_claim':paper_claim,
            'scoring_scope':'Execution, structured-report fidelity and agreement with a declared computational reference; not unrestricted scientific-validity adjudication.'}
        write_new_json(root/'case.json',metadata)
        cases.append({'condition_id':cid,'case_path':str(root),'case_hash':tree_hash(root)})
    write_new_json(destination/'eligibility.json',{'study_id':study['study_id'],'domain':study['domain'],
        'role':study['role'],'cases':cases,'excluded':[]})
    return cases
