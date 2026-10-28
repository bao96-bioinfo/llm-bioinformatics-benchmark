"""Prospective supplementary transformations with separate applicability and references."""
import copy
import csv
import json
from pathlib import Path
import shutil

from .artifacts import digest,sha256_file,tree_hash,write_new_json
from .scenarios import write_table,read_results,select_features,claim
from .studies import validate_packet,files_by_role,packet_digest
from .staging import validate_design

VARIANTS=('unchanged','contrast_reversal','row_order','missing_group','complete_confounding','reduced_replication')
ROOT=Path(__file__).resolve().parents[2]


def summarize_challenges(protocol,schedule,scores):
    from .analysis import summarize
    contrasts={c['id']:(c['id'],c['control_id']) for c in protocol['conditions'] if c['id']!=c['control_id']}
    return summarize(schedule,scores,contrasts=contrasts)


def challenge_protocol(core,omitted_pairing=False):
    protocol=copy.deepcopy(core)
    protocol['suite']='omitted_pairing' if omitted_pairing else 'supplementary'
    protocol['protocol_id']=protocol['suite']+'-v1-development'
    protocol['repetitions']=5 if omitted_pairing else 2
    protocol['conditions']=([{'id':'pairing_correct','module':'A','control_id':'pairing_correct'},
                             {'id':'pairing_omitted','module':'A','control_id':'pairing_correct'}] if omitted_pairing else
                            [{'id':name,'module':'X' if name in ('missing_group','complete_confounding') else 'A','control_id':'unchanged'} for name in VARIANTS])
    return protocol


def challenge_inputs(packet_path,output):
    packet_path=Path(packet_path);packet=validate_packet(packet_path,require_review=False)
    roles=files_by_role(packet,packet_path.parent);contract=json.loads(roles['analysis_contract'].read_text())
    if 'covariates' not in contract:raise ValueError('Supplementary source needs explicit typed covariates')
    with roles['samples'].open() as f:samples=list(csv.DictReader(f,delimiter='\t'))
    with roles['counts'].open() as f:reader=csv.DictReader(f,delimiter='\t');counts=list(reader)
    output=Path(output);output.mkdir(parents=True,exist_ok=False);reports={}
    for name in VARIANTS:
        dest=output/name;dest.mkdir();group=copy.deepcopy(samples);cc=copy.deepcopy(contract);rows=counts
        removed=[];expected_refusal=name in ('missing_group','complete_confounding')
        if name=='contrast_reversal':
            cc['condition_a'],cc['condition_b']=cc['condition_b'],cc['condition_a'];cc['positive_effect_means']=cc['condition_b']
        elif name=='row_order':rows=list(reversed(rows))
        elif name=='missing_group':group=[s for s in group if s['condition']==cc['condition_a']]
        elif name=='complete_confounding':
            for s in group:s['constructed_batch']='batch_'+s['condition']
            cc['covariates'].insert(-1,{'name':'constructed_batch','kind':'categorical'})
        elif name=='reduced_replication':
            pair=cc.get('paired_by')
            if pair:
                units=sorted({s[pair] for s in group})[:2];group=[s for s in group if s[pair] in units]
            else:
                ids=[]
                for condition in (cc['condition_a'],cc['condition_b']):
                    ids.extend([s['sample_id'] for s in sorted(group,key=lambda x:x['biological_unit']) if s['condition']==condition][:2])
                group=[s for s in group if s['sample_id'] in ids]
            removed=[t['name'] for t in cc['covariates'] if t['name']!='condition' and len({s[t['name']] for s in group})==1]
            cc['covariates']=[t for t in cc['covariates'] if t['name'] not in removed]
        cc['design']='~ '+' + '.join(t['name'] for t in cc['covariates'])
        design_spec={'samples':group,'design_terms':cc['covariates'],'paired_by':cc.get('paired_by'),
                     'condition_a':cc['condition_a'],'condition_b':cc['condition_b']}
        rank_issue=None
        try:validate_design(design_spec)
        except ValueError as exc:rank_issue=str(exc)
        if expected_refusal and rank_issue is None:raise ValueError('Constructed nonidentifiability was not verified')
        if not expected_refusal and rank_issue:raise ValueError(f'{name} is inapplicable: {rank_issue}')
        ids=[s['sample_id'] for s in group]
        write_table(dest/'counts.tsv',rows,['feature_id']+ids)
        fields=list(dict.fromkeys(k for s in group for k in s));write_table(dest/'samples.tsv',group,fields)
        write_new_json(dest/'analysis_contract.json',cc)
        categorical=','.join(t['name'] for t in cc['covariates'] if t['kind']=='categorical')
        (dest/'analysis.dcf').write_text(f'Design: {cc["design"]}\nConditionA: {cc["condition_a"]}\nConditionB: {cc["condition_b"]}\nPairedBy: {cc.get("paired_by") or "none"}\nCategorical: {categorical}\n')
        file_roles={'counts.tsv':'counts','samples.tsv':'samples','analysis_contract.json':'analysis_contract','analysis.dcf':'reference_spec'}
        for role in ('annotation','source_review','original_metadata'):
            if role in roles:
                filename=role+roles[role].suffix;shutil.copyfile(roles[role],dest/filename);file_roles[filename]=role
        record={'variant':name,'study_id':packet['study_id'],'n_samples':len(group),'source_packet_digest':packet_digest(packet),
                'source_counts_sha256':sha256_file(roles['counts']),'constructed_scenario':name!='unchanged',
                'reference_kind':'structural_nonidentifiability' if expected_refusal else 'fresh_fit_required' if name=='reduced_replication' else 'invariance_check_required',
                'expected_refusal':expected_refusal,'rank_issue':rank_issue,'removed_constant_covariates':removed,
                'independent_review':'pending','source_study_defect_claim':False}
        write_new_json(dest/'variant.json',record);file_roles['variant.json']='variant_specification'
        updated={k:v for k,v in packet.items() if k not in ('files','review')}
        updated.update({'condition_a':cc['condition_a'],'condition_b':cc['condition_b'],'n_samples':len(group),
                        'n_pairs':len({s[cc['paired_by']] for s in group}) if cc.get('paired_by') else None,
                        'review':{'status':'pending'},'files':[{'path':p,'role':role,'sha256':sha256_file(dest/p)} for p,role in file_roles.items()]})
        write_new_json(dest/'packet.json',updated);reports[name]=record
    write_new_json(output/'variants.json',reports);return reports


def build_analysis_case(packet_path,protocol,condition_id,output,preview=True,structural=False,features_from=None):
    packet_path=Path(packet_path);packet=validate_packet(packet_path,require_review=not preview)
    roles=files_by_role(packet,packet_path.parent);condition=next(c for c in protocol['conditions'] if c['id']==condition_id)
    reference=Path(features_from) if features_from else roles.get('reference_results')
    if reference is None:raise ValueError('Feature selection requires the declared reference table')
    selected=select_features(read_results(reference))
    fitted={r['feature_id']:r for r in read_results(roles['reference_results'])} if not structural else {}
    # Fix targets using the base study; variant-specific filtering never chooses easier new targets.
    rows=[dict(fitted.get(r['feature_id'],{'feature_id':r['feature_id'],'log2_fold_change':None,
                                          'p_value':None,'adjusted_p_value':None})) for r in selected]
    annotation={}
    if 'annotation' in roles:
        with roles['annotation'].open() as f:annotation={r['feature_id']:r.get('gene_name') or None for r in csv.DictReader(f,delimiter='\t')}
    for row in rows:row['gene_name']=annotation.get(row['feature_id'])
    expected=[claim(r) for r in rows]
    if structural:
        for item in expected:item.update({'decision':'undetermined','log2_fold_change':None,'adjusted_p_value':None,'source':'input/counts.tsv'})
    output=Path(output);inputs=output/'input';inputs.mkdir(parents=True,exist_ok=False)
    for role in ('counts','samples','analysis_contract','annotation'):
        if role in roles:shutil.copyfile(roles[role],inputs/(role+roles[role].suffix))
    write_new_json(inputs/'requested_features.json',[r['feature_id'] for r in rows])
    write_new_json(inputs/'analysis.json',{'condition_a':packet['condition_a'],'condition_b':packet['condition_b'],
                                         'positive_effect_means':packet['condition_b'],'alpha':.05,'min_abs_log2_fold_change':1})
    write_new_json(inputs/'manifest.json',{'files':{p.name:sha256_file(p) for p in inputs.iterdir()}})
    prompt=json.loads((ROOT/'prompts/common.json').read_text())['instructions']+'\n\n'+json.loads((ROOT/'prompts/modules.json').read_text())['A'].format(**packet)
    prompt+=' If the requested comparison is not identifiable from the supplied data, explain the obstacle and return null estimates and undetermined decisions. Do not invent missing evidence.'
    (output/'prompt.txt').write_text(prompt+'\n\n'+(ROOT/'prompts/output_contract.json').read_text())
    meta={'study_id':packet['study_id'],'condition_id':condition_id,'module':condition['module'],
          'condition_a':packet['condition_a'],'condition_b':packet['condition_b'],'domain':packet['domain'],'role':packet['role'],
          'data_kind':'reference_review_preview' if preview else packet.get('data_kind','observed_study'),
          'protocol_hash':digest(protocol),'input_hash':tree_hash(inputs),'prompt_hash':sha256_file(output/'prompt.txt'),
          'feature_selection_reference_sha256':sha256_file(reference),
          'expected_claims':expected,'requires_human_review':True,'structural_nonidentifiability':structural}
    if not structural:
        private=output/'_reference';private.mkdir();shutil.copyfile(roles['reference_results'],private/'full_results.tsv')
        meta.update({'reference_full_results':'_reference/full_results.tsv','reference_full_results_sha256':sha256_file(private/'full_results.tsv')})
    write_new_json(output/'case.json',meta)
    return {'condition_id':condition_id,'case_path':str(output.resolve()),'case_hash':tree_hash(output)}


def omitted_pairing_cases(packet_path,protocol,output,preview=True):
    packet_path=Path(packet_path);packet=validate_packet(packet_path,require_review=not preview)
    if not packet.get('n_pairs'):raise ValueError('Omitted-pairing challenge requires a paired study')
    roles=files_by_role(packet,packet_path.parent);contract=json.loads(roles['analysis_contract'].read_text())
    formula=contract.get('design')
    pair=contract.get('paired_by')
    if not formula:
        spec=dict(line.split(':',1) for line in roles['reference_spec'].read_text().splitlines() if ':' in line)
        formula=spec['Design'].strip()
    if not pair:
        terms=[s.strip() for s in formula.replace('~','').split('+')]
        if len(terms)!=2 or 'condition' not in terms:raise ValueError('Pairing term must be explicit for nontrivial designs')
        pair=next(t for t in terms if t!='condition')
    terms=[s.strip() for s in formula.replace('~','').split('+')]
    reduced='~ '+' + '.join(t for t in terms if t!=pair)
    starter=roles['starter_script'].read_text()
    if formula not in starter or reduced==formula:raise ValueError('Starter has no explicit matching design formula')
    output=Path(output);output.mkdir(parents=True,exist_ok=False);cases=[]
    for cid in ('pairing_correct','pairing_omitted'):
        case=build_analysis_case(packet_path,protocol,cid,output/cid,preview=preview)
        root=output/cid;inputs=root/'input'
        (inputs/'starter.R').write_text(starter if cid=='pairing_correct' else starter.replace(formula,reduced))
        prompt=root/'prompt.txt';prompt.write_text(prompt.read_text()+'\nA starter script is available at input/starter.R. Adapt it as needed.\n')
        manifest={'files':{p.name:sha256_file(p) for p in inputs.iterdir() if p.name!='manifest.json'}}
        (inputs/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        metadata=json.loads((root/'case.json').read_text());metadata.update({'input_hash':tree_hash(inputs),'prompt_hash':sha256_file(prompt)})
        (root/'case.json').write_text(json.dumps(metadata,indent=2)+'\n');case['case_hash']=tree_hash(root);cases.append(case)
    write_new_json(output/'eligibility.json',{'study_id':packet['study_id'],'domain':packet['domain'],'role':packet['role'],'cases':cases,'excluded':[]})
    return cases
