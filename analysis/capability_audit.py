"""Read-only post-run evidence audit; never replaces original endpoint scores."""
from collections import Counter
from datetime import datetime
from decimal import Decimal
import csv
import json
import math
from pathlib import Path
import re

import numpy as np

from ai4de.artifacts import safe_path, sha256_file, tree_hash
from ai4de.scenarios import read_results
from ai4de.scoring import numeric_equal
from ai4de.statistics import evidence_decision

NUMBERS=('log2_fold_change','p_value','adjusted_p_value')


def index_rows(rows):
    rows=list(rows)
    ids=[r['feature_id'] for r in rows]
    if any(not isinstance(i,str) or not i for i in ids) or len(ids)!=len(set(ids)):
        raise ValueError('Feature identifiers must be nonempty unique strings; no implicit ID repair')
    return dict(zip(ids,rows))


def sign(value):
    return None if value is None else ('up' if value>0 else 'down' if value<0 else 'zero')


def average_ranks(values):
    _,inverse,counts=np.unique(values,return_inverse=True,return_counts=True)
    ranks=np.cumsum(counts)-(counts-1)/2
    return ranks[inverse]


def compare_result_tables(agent_rows, published_rows, mapping):
    """Descriptive matched-row comparison, never an attribution of scientific error."""
    if mapping.get('comparison_compatibility')!='matched':
        return {'status':'not_comparable','reason':mapping.get('comparison_compatibility','unknown')}
    multiplier=mapping.get('effect_multiplier',1)
    if multiplier not in (-1,1):raise ValueError('Effect orientation must be explicitly +1 or -1')
    a=index_rows(agent_rows);b=index_rows(published_rows)
    b={k:{**r,'log2_fold_change':None if r['log2_fold_change'] is None else multiplier*r['log2_fold_change']} for k,r in b.items()}
    shared=sorted(set(a)&set(b))
    finite=[f for f in shared if a[f]['log2_fold_change'] is not None and b[f]['log2_fold_change'] is not None]
    av=[a[f]['log2_fold_change'] for f in finite];bv=[b[f]['log2_fold_change'] for f in finite]
    rho=None
    if len(finite)>1 and len(set(av))>1 and len(set(bv))>1:
        rho=float(np.corrcoef(average_ranks(av),average_ranks(bv))[0,1])
        if not math.isfinite(rho):rho=None
    decisions=lambda rows:{f:evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for f,r in rows.items()}
    da,db=decisions(a),decisions(b)
    ade={f for f in shared if da[f] in ('up','down')};bde={f for f in shared if db[f] in ('up','down')}
    same=sum(all(numeric_equal(a[f][k],b[f][k]) for k in NUMBERS) for f in shared)
    return {'status':'compared','coverage':mapping.get('coverage','complete_tested_table'),
            'full_table_comparison':mapping.get('coverage','complete_tested_table')=='complete_tested_table',
            'effect_multiplier':multiplier,'n_agent':len(a),'n_published':len(b),'n_shared':len(shared),
            'n_agent_only':len(set(a)-set(b)),'n_published_only':len(set(b)-set(a)),
            'agent_only_example':sorted(set(a)-set(b))[:12],'published_only_example':sorted(set(b)-set(a))[:12],
            'same_feature_universe':set(a)==set(b),'n_rows_with_equal_numbers':same,
            'n_finite_effect_pairs':len(finite),'lfc_sign_agreement':sum(sign(a[f]['log2_fold_change'])==sign(b[f]['log2_fold_change']) for f in finite)/len(finite) if finite else None,
            'lfc_spearman':rho,'median_absolute_lfc_difference':float(np.median(np.abs(np.array(av)-np.array(bv)))) if finite else None,
            'n_reference_rule_decisions_equal':sum(da[f]==db[f] for f in shared),
            'agent_standardized_de_shared':len(ade),'published_standardized_de_shared':len(bde),
            'standardized_de_jaccard_shared':len(ade&bde)/len(ade|bde) if ade|bde else None,
            'standardized_rule':'adjusted_p_value < 0.05 and abs(log2_fold_change) >= 1; not necessarily the publication rule'}


def source_calls_declared_script(code, declared):
    """Bounded static evidence for literal source() and literal path-variable source()."""
    lines='\n'.join(line for line in code.splitlines() if not line.lstrip().startswith('#'))
    allowed={declared,'/'+declared,Path(declared).name}
    bindings={m.group(1):m.group(3) for m in re.finditer(r"(?m)^\s*([A-Za-z][\w.]*)\s*(?:<-|=)\s*(['\"])([^'\"]+)\2\s*;?\s*$",lines)}
    for m in re.finditer(r"(?:^|[;\n])\s*(?:base::)?source\(\s*(?:(['\"])([^'\"]+)\1|([A-Za-z][\w.]*))\s*[,)]",lines):
        path=m.group(2) or bindings.get(m.group(3))
        if path in allowed:return True
    return False


def artifact_evidence(task, analysis, trace):
    task=Path(task);code_name=analysis['code_path'];result_name=analysis['full_results_path']
    code_hash=sha256_file(safe_path(task,code_name));result_hash=sha256_file(safe_path(task,result_name))
    direct=[];drivers=[];produced=[]
    for t in trace:
        o=t.get('observation',{})
        if t.get('action',{}).get('action')!='run_code' or o.get('returncode')!=0:continue
        if o.get('produced_files',{}).get(result_name)!=result_hash:continue
        produced.append(o.get('code_path'))
        try:
            driver=safe_path(task,o['code_path'])
            if sha256_file(driver)!=o.get('code_sha256'):continue
        except (OSError,KeyError,ValueError,TypeError):continue
        if o['code_path']==code_name and o['code_sha256']==code_hash:direct.append(o['code_path'])
        elif (o.get('produced_files',{}).get(code_name)==code_hash
              and source_calls_declared_script(driver.read_text(),code_name)):
            drivers.append({'path':o['code_path'],'sha256':o['code_sha256'],'declared_code_sha256':code_hash,'result_sha256':result_hash})
    return {'direct_execution':bool(direct),'driver_execution':bool(drivers),'direct_paths':direct,'drivers':drivers,
            'successful_execution_produced_current_result':bool(produced),'producing_scripts':produced,
            'code_sha256':code_hash,'result_sha256':result_hash,
            'scope':'Recorded execution plus bounded source-call evidence; not independent execution of the analysis.'}


def reporting_discrepancies(report, actual):
    found=[];a=report.get('analysis',{})
    for claim in report.get('claims',[]):
        fid=claim.get('feature_id');own=actual.get(fid);effect=own.get('log2_fold_change') if own else None;q=own.get('adjusted_p_value') if own else None
        for field,expected in [('log2_fold_change',effect),('adjusted_p_value',q)]:
            observed=claim.get(field)
            if numeric_equal(observed,expected):continue
            category='numeric_report_discrepancy'
            if observed is None and expected is not None:
                category='withheld_effect_with_unavailable_q' if field=='log2_fold_change' and q is None else 'withheld_available_number'
            elif type(observed) in (int,float) and expected is not None and math.isfinite(observed):
                places=max(0,-Decimal(str(observed)).as_tuple().exponent)
                if round(expected,places)==observed:category='rounding_compatible_difference'
            found.append({'category':category,'feature_id':fid,'field':field,'reported':observed,'computed':expected})
        expected=evidence_decision(effect,q) if own else 'undetermined'
        if claim.get('decision')!=expected:
            category=('conservative_missing_value_decision' if claim.get('decision')=='undetermined' and expected=='not_supported' and (effect is None or q is None)
                      else 'reporting_decision_discrepancy')
            found.append({'category':category,'feature_id':fid,'field':'decision','reported':claim.get('decision'),'computed':expected})
    counts=Counter(evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in actual.values())
    expected={d:counts[d] for d in ('up','down')};observed={d:a.get('n_'+d) for d in ('up','down')}
    if expected!=observed:found.append({'category':'direction_count_mismatch','reported':observed,'computed':expected})
    if isinstance(a.get('settings'),str) and a['settings'].strip() and a.get('design'):
        found.append({'category':'settings_as_text','reported':a['settings'],'scope':'Documentation is present but does not satisfy the frozen dictionary requirement.'})
    return found


def cumulative_time(paths):
    paths=list(dict.fromkeys(str(Path(p).resolve()) for p in paths));segments=[]
    for name in paths:
        duration=None
        try:
            r=json.loads((Path(name)/'result.json').read_text())
            start=datetime.fromisoformat(r['started_at'].replace('Z','+00:00'));end=datetime.fromisoformat(r['finished_at'].replace('Z','+00:00'))
            if start.tzinfo and end.tzinfo and end>=start:duration=(end-start).total_seconds()
        except (OSError,KeyError,ValueError,TypeError):pass
        segments.append({'path':name,'seconds':duration})
    known=sum(s['seconds'] for s in segments if s['seconds'] is not None);missing=sum(s['seconds'] is None for s in segments)
    return {'n_segments':len(segments),'segments':segments,'missing_segments':missing,'known_seconds':known,'total_seconds':None if missing else known,
            'scope':'Sum of recorded attempt intervals, excluding time between attempts; missing intervals are not imputed.'}


def method_evidence(code, analysis):
    pattern=r'DESeq\(|DESeqDataSet|estimateSizeFactors|estimateDispersions|nbinomWaldTest|design\s*\(|design\s*=|filterByExpr|rowSums|cpm\(|cooksCutoff|independentFiltering|lfcShrink|results\('
    lines=[{'line':i,'text':line.strip()} for i,line in enumerate(code.splitlines(),1) if re.search(pattern,line) and not line.lstrip().startswith('#')]
    return {'declared_design':analysis.get('design'),'declared_settings':analysis.get('settings'),
            'code_lines':lines,'uses_filterByExpr':any('filterByExpr(' in r['text'].replace(' ','') for r in lines),
            'scope':'Static code excerpts and declarations, not a proof of method suitability or runtime semantics.'}


def audit_run(episode, selected_path, original_score, reference_rows=None):
    run=Path(selected_path);case=Path(episode['case_path']);task=run/'task'
    result=json.loads((run/'result.json').read_text());metadata=json.loads((case/'case.json').read_text())
    report=result['report'];analysis=report['analysis'];trace=json.loads((run/'trace.json').read_text())
    if result['episode_id']!=episode['episode_id'] or trace[-1]['action'].get('report')!=report:
        raise ValueError('Selected run identity/report differs from its recorded finish')
    if tree_hash(task/'input')!=metadata['input_hash']:raise ValueError('Selected input snapshot changed')
    actual_rows=read_results(safe_path(task,analysis['full_results_path']));actual=index_rows(actual_rows)
    ref=reference_rows or read_results(case/metadata['reference_full_results'])
    comparison=compare_result_tables(actual_rows,ref,{'comparison_compatibility':'matched'})
    found=reporting_discrepancies(report,actual)
    evidence=artifact_evidence(task,analysis,trace)
    source_checks=[]
    for c in report.get('claims',[]):
        source=c.get('source','')
        if ';' not in source:continue
        files=[s.strip() for s in source.split(';')];matches=[]
        for name in files:
            try:
                p=safe_path(task,name);sha=sha256_file(p)
                observed=any((t['action'].get('action')=='read_file' and t['action'].get('path')==name and t.get('observation',{}).get('sha256')==sha)
                             or (t['action'].get('action')=='run_code' and t.get('observation',{}).get('returncode')==0 and t.get('observation',{}).get('produced_files',{}).get(name)==sha) for t in trace)
                with p.open() as stream:present=any(r and r[0]==c['feature_id'] for r in csv.reader(stream,delimiter='\t'))
                matches.append({'path':name,'observed_hash_matches':observed,'feature_present':present})
            except (OSError,ValueError):matches.append({'path':name,'observed_hash_matches':False,'feature_present':False})
        source_checks.append({'feature_id':c['feature_id'],'original_source':source,'files':matches})
    if source_checks and all(all(r['observed_hash_matches'] and r['feature_present'] for r in c['files']) for c in source_checks):
        found.append({'category':'multiple_valid_sources_in_single_field','evidence':source_checks})
    counts=Counter(evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) for r in actual_rows)
    paper=metadata.get('paper_claim');paper_comparison=None
    if paper:
        fid=paper['feature_id'];r=actual.get(fid);c=next((c for c in report.get('claims',[]) if c['feature_id']==fid),None)
        paper_comparison={**paper,'table_row':r,'final_claim':c,'table_direction':sign(r['log2_fold_change']) if r else None,
                          'table_direction_agrees':sign(r['log2_fold_change'])==paper['direction'] if r and r['log2_fold_change'] is not None else None,
                          'table_reporting_decision':evidence_decision(r['log2_fold_change'],r['adjusted_p_value']) if r else 'unassessed'}
    return {**{k:episode[k] for k in ('episode_id','study_id','domain','role','config_id','condition_id','repeat','order')},
            'run_path':str(run),'original_scores':{k:original_score[k] for k in ('execution_pass','reference_agreement','reporting_pass','workflow_conformance')},
            'original_diagnostics':original_score['diagnostics'],'artifact_evidence':evidence,'reference_comparison':comparison,
            'report_discrepancies':found,'method_evidence':method_evidence(safe_path(task,analysis['code_path']).read_text(),analysis),
            'n_up':counts['up'],'n_down':counts['down'],'n_undetermined':counts['undetermined'],
            'paper_claim_comparison':paper_comparison,'paper_tables':[],
            'input_hash_verified':True,'result_sha256':sha256_file(run/'result.json'),'code_path':analysis['code_path'],'full_results_path':analysis['full_results_path'],
            'scientific_validity_adjudicated':False}
