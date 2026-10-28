"""Explicit, hash-checked imports of deposited integer counts; never inferred metadata."""
import csv
from decimal import Decimal, InvalidOperation
import gzip
import json
from pathlib import Path
import re
import shlex
import shutil
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

from .artifacts import sha256_file, utc_now, write_new_json
from .reference import read_gtf_genes
from .scenarios import write_table


def read_rows(path, fmt):
    if fmt.get('container')=='xlsx':
        ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
        first,last,width=fmt['first_row'],fmt['last_row'],fmt['width']
        rows={}
        with zipfile.ZipFile(path) as archive:
            shared=[]
            if 'xl/sharedStrings.xml' in archive.namelist():
                shared=[''.join(node.itertext()) for node in ET.fromstring(archive.read('xl/sharedStrings.xml'))]
            for element in ET.fromstring(archive.read(fmt['sheet_member'])).findall('.//'+ns+'row'):
                number=int(element.attrib['r'])
                if not first<=number<=last:continue
                values=['']*width;seen=set()
                for cell in element.findall(ns+'c'):
                    address=cell.attrib['r'];letters=re.match('[A-Z]+',address).group();column=0
                    for letter in letters:column=column*26+ord(letter)-64
                    if column>width:continue
                    if column in seen or cell.find(ns+'f') is not None:raise ValueError('Duplicate or formula count cell')
                    seen.add(column)
                    raw=cell.findtext(ns+'v','')
                    if cell.attrib.get('t')=='s':raw=shared[int(raw)]
                    elif cell.attrib.get('t')=='inlineStr':raw=''.join(cell.find(ns+'is').itertext())
                    elif cell.attrib.get('t') in ('e','b'):raise ValueError('Error/boolean count cell')
                    values[column-1]=raw
                if number in rows:raise ValueError('Duplicate Excel row')
                rows[number]=values
        if set(rows)!=set(range(first,last+1)):raise ValueError('Declared Excel range has missing rows')
        return [rows[i] for i in range(first,last+1)]
    opener=gzip.open if Path(path).suffix=='.gz' else open
    with opener(path,'rt',newline='') as stream:
        if fmt.get('delimiter')=='whitespace':
            return [shlex.split(line) for line in stream if line.strip() and not line.startswith('#')]
        return [row for row in csv.reader(stream,delimiter=fmt.get('delimiter','\t')) if row]


def integer(value):
    try: number=Decimal(value)
    except InvalidOperation as exc: raise ValueError('Invalid count') from exc
    if not number.is_finite() or number<0 or number!=number.to_integral_value() or number>2147483647:
        raise ValueError('Counts must be nonnegative 32-bit integers; no rounding or estimated-count import')
    return int(number)


def validate_design(spec):
    samples=spec['samples'];terms=spec['design_terms'];names=[term['name'] for term in terms]
    if len(names)!=len(set(names)) or 'condition' not in names or any(not re.fullmatch('[A-Za-z][A-Za-z0-9_]*',n) for n in names):
        raise ValueError('Use distinct additive terms including condition')
    a,b=spec['condition_a'],spec['condition_b']
    if a==b or {s['condition'] for s in samples}!={a,b}:raise ValueError('Exactly two declared conditions required')
    columns=[np.ones(len(samples))]
    for term in terms:
        values=[s.get(term['name']) for s in samples]
        if any(v is None or str(v)=='' for v in values):raise ValueError('Missing design covariate')
        if term['kind']=='categorical':
            levels=sorted(set(str(v) for v in values))
            if len(levels)<2:raise ValueError('Design factor has only one level')
            columns.extend(np.array([str(v)==level for v in values],dtype=float) for level in levels[1:])
        elif term['kind']=='numeric':columns.append(np.array(values,dtype=float))
        else:raise ValueError('Unknown covariate type')
    matrix=np.column_stack(columns)
    if not np.isfinite(matrix).all() or np.linalg.matrix_rank(matrix)!=matrix.shape[1] or matrix.shape[0]<=matrix.shape[1]:
        raise ValueError('Design is rank deficient or has no residual degrees of freedom')
    units=[(s['condition'],s['biological_unit']) for s in samples]
    if len(set(units))!=len(units):raise ValueError('Duplicate biological unit within condition; aggregate technical repeats explicitly first')
    paired=spec.get('paired_by')
    if paired:
        if paired not in names:raise ValueError('Pairing term missing from design')
        groups={}
        for s in samples:groups.setdefault(s[paired],[]).append(s)
        if any(len(group)!=2 or {s['condition'] for s in group}!={a,b} or len({s['biological_unit'] for s in group})!=1 for group in groups.values()):
            raise ValueError('Pairing must identify complete matched biological units')
    elif len({s['biological_unit'] for s in samples})!=len(samples):
        raise ValueError('Repeated biological units require an explicit pairing design')
    return {'design':'~ '+' + '.join(names),'n_parameters':matrix.shape[1],
            'residual_df':matrix.shape[0]-matrix.shape[1],
            'n_pairs':len(groups) if paired else None}


def load_counts(spec, paths):
    fmt=spec['count_format'];selected=[s['source_column'] for s in spec['samples']]
    if len(selected)!=len(set(selected)):raise ValueError('Duplicate source sample mapping')
    records={};dropped=[];drop=set(spec.get('drop_features',[]))
    if fmt['kind']=='matrix':
        sources=[source for source in spec['sources'] if source['role']=='counts']
        if len(sources)!=1:raise ValueError('Matrix import requires exactly one count source')
        rows=read_rows(paths[sources[0]['path']],fmt)
        header=rows.pop(0)
        # Some R exports omit the feature-column heading; this is an explicit format declaration.
        if fmt.get('omitted_feature_header'):header=[fmt['feature_column']]+header
        if len(header)!=len(set(header)):raise ValueError('Duplicate source column names')
        if not set(selected+[fmt['feature_column']])<=set(header):raise ValueError('Source sample or feature column missing')
        indices=[header.index(c) for c in selected];feature_index=header.index(fmt['feature_column'])
        seen=set()
        for row in rows:
            if len(row)!=len(header):raise ValueError('Malformed source row width')
            fid=row[feature_index]
            if fid in seen:raise ValueError('Duplicate feature ID in deposited counts')
            seen.add(fid)
            if fid in drop:dropped.append(fid);continue
            if not fid:raise ValueError('Blank feature ID requires explicit source-backed exclusion')
            records[fid]=[integer(row[i]) for i in indices]
    elif fmt['kind']=='per_sample':
        width=fmt.get('width',2);feature_index=fmt.get('feature_index',0);count_index=fmt.get('count_index',1)
        if any(type(i) is not int for i in (width,feature_index,count_index)) or width<2 or not 0<=feature_index<width or not 0<=count_index<width or feature_index==count_index:
            raise ValueError('Per-sample columns require explicit distinct valid indices')
        source_map={s['column']:s for s in spec['sources'] if s['role']=='counts'}
        if len(source_map)!=len([s for s in spec['sources'] if s['role']=='counts']):raise ValueError('Duplicate count source column')
        baseline=None
        for column in selected:
            if column not in source_map:raise ValueError('Missing per-sample count source')
            rows=read_rows(paths[source_map[column]['path']],fmt)
            if fmt.get('header'):rows=rows[1:]
            observed={};removed=set()
            for row in rows:
                if len(row)!=width:raise ValueError('Per-sample input differs from its declared column width')
                fid=row[feature_index]
                if fid in observed or fid in removed:raise ValueError('Duplicate source feature')
                if fid in drop:removed.add(fid);continue
                if not fid:raise ValueError('Blank source feature')
                observed[fid]=integer(row[count_index])
            if removed!=drop:raise ValueError('Declared excluded features do not match source')
            if baseline is None:
                baseline=set(observed);records={fid:[] for fid in observed};dropped=sorted(removed)
            if set(observed)!=baseline:raise ValueError('Per-sample feature sets differ')
            for fid in records:records[fid].append(observed[fid])
    else:raise ValueError('Unsupported explicit count format')
    if set(dropped)!=drop:raise ValueError('Declared excluded features do not match source')
    if not records:raise ValueError('No features remain')
    return records,sorted(dropped)


def stage_study(spec_path, output):
    spec_path,output=Path(spec_path).resolve(),Path(output)
    if output.exists():raise FileExistsError(output)
    spec=json.loads(spec_path.read_text())
    if spec.get('count_kind')!='raw_integer':raise ValueError('Pilot scope requires deposited raw integer counts')
    if not spec.get('samples') or len({s['sample_id'] for s in spec['samples']})!=len(spec['samples']):raise ValueError('Missing/duplicate sample IDs')
    if any(not re.fullmatch('[A-Za-z0-9_.-]+',s['sample_id']) for s in spec['samples']):raise ValueError('Unsafe sample ID')
    paths={}
    for source in spec['sources']:
        p=spec_path.parent/source['path']
        if p.is_symlink() or not p.is_file() or sha256_file(p)!=source['sha256']:raise ValueError('Source hash mismatch or nonregular source')
        paths[source['path']]=p
    design=validate_design(spec);counts,dropped=load_counts(spec,paths)
    annotation=spec.get('annotation',{});mapped={}
    if annotation.get('kind')=='gtf':mapped=read_gtf_genes(paths[annotation['source_path']])
    elif annotation.get('kind')=='table':
        path=paths[annotation['source_path']];opener=gzip.open if path.suffix=='.gz' else open
        feature_column=annotation.get('feature_column','feature_id');name_column=annotation.get('name_column','gene_name')
        with opener(path,'rt') as stream:
            reader=csv.DictReader(stream,delimiter='\t')
            if not {feature_column,name_column}<=set(reader.fieldnames or []):raise ValueError('Declared annotation columns are missing')
            for row in reader:
                fid=row[feature_column]
                if not fid or fid in mapped:raise ValueError('Missing/duplicate annotation ID')
                mapped[fid]={'gene_name':row[name_column] if row[name_column] not in ('NA','NaN','') else None,
                             'gene_biotype':row.get(annotation.get('biotype_column','gene_biotype'))}
    elif annotation.get('kind') not in ('original_symbols','unresolved'):raise ValueError('Explicit annotation strategy required')
    output.mkdir(parents=True)
    sample_fields=list(dict.fromkeys(['sample_id','condition','biological_unit']+[t['name'] for t in spec['design_terms']]+[k for s in spec['samples'] for k in s if k!='source_column']))
    write_table(output/'samples.tsv',spec['samples'],sample_fields)
    sample_ids=[s['sample_id'] for s in spec['samples']]
    write_table(output/'counts.tsv',({'feature_id':fid,**dict(zip(sample_ids,values))} for fid,values in counts.items()),['feature_id']+sample_ids)
    rows=[]
    for fid in counts:
        record=mapped.get(fid,{})
        name=fid if annotation['kind']=='original_symbols' else record.get('gene_name')
        rows.append({'feature_id':fid,'gene_name':name,'gene_biotype':record.get('gene_biotype'),
                     'mapping_status':'original_symbol' if annotation['kind']=='original_symbols' else 'named_match' if name else 'unmatched'})
    write_table(output/'annotation.tsv',rows,['feature_id','gene_name','gene_biotype','mapping_status'])
    a,b=spec['condition_a'],spec['condition_b']
    if any('\n' in x or '\r' in x for x in [a,b]):raise ValueError('Condition labels cannot contain newlines')
    categorical=','.join(t['name'] for t in spec['design_terms'] if t['kind']=='categorical')
    (output/'analysis.dcf').write_text(f'Design: {design["design"]}\nConditionA: {a}\nConditionB: {b}\nPairedBy: {spec.get("paired_by") or "none"}\nCategorical: {categorical}\n')
    contract={'engine':'DESeq2','version':'1.50.2','bioconductor':'3.22','R_series':'4.5',
              'condition_a':a,'condition_b':b,'positive_effect_means':b,'design':design['design'],
              'covariates':spec['design_terms'],'paired_by':spec.get('paired_by'),
              'filter':'count >= 10 in at least the smaller comparison group sample count',
              'test':'two-sided Wald','alpha':.05,'min_abs_log2_fold_change':1.0,'fit_type':'parametric',
              'size_factor_type':'ratio','beta_prior':False,'min_replicates_for_replace':7,
              'independent_filtering':True,'cooks_cutoff':True,'p_adjust_method':'BH','lfc_shrinkage':False,
              'status':'candidate_contract_pending_independent_review'}
    write_new_json(output/'analysis_contract.json',contract)
    write_new_json(output/'source_specification.json',spec)
    write_new_json(output/'staging_provenance.json',{'source_specification_sha256':sha256_file(spec_path),
          'sources':spec['sources'],'dropped_features':dropped,'design_check':design,'prepared_at':utc_now(),
          'normalization_applied':False,'rounding_applied':False,'review_status':'pending'})
    (output/'source_review.md').write_text(spec.get('source_notes','Independent source/design review required.')+'\n')
    roles={'counts.tsv':'counts','samples.tsv':'samples','annotation.tsv':'annotation','analysis.dcf':'reference_spec',
           'analysis_contract.json':'analysis_contract','source_specification.json':'source_specification',
           'staging_provenance.json':'staging_provenance','source_review.md':'source_review'}
    metadata=[s for s in spec['sources'] if s['role']=='metadata']
    for i,source in enumerate(metadata):
        p=paths[source['path']];name='original_metadata'+('' if i==0 else '_'+str(i))+'.txt'
        if p.suffix=='.gz':
            with gzip.open(p,'rb') as inp,(output/name).open('xb') as out:shutil.copyfileobj(inp,out)
        else:shutil.copyfile(p,output/name)
        roles[name]='original_metadata'+('' if i==0 else '_'+str(i))
    packet={k:spec[k] for k in ('study_id','domain','role','condition_a','condition_b')}
    packet.update({'schema_version':1,'data_kind':spec.get('data_kind','observed_study'),'review':{'status':'pending'},
                   'n_samples':len(sample_ids),'n_raw_features':len(counts),'n_pairs':design['n_pairs'],
                   'files':[{'path':name,'role':role,'sha256':sha256_file(output/name)} for name,role in roles.items()]})
    write_new_json(output/'packet.json',packet)
    return output/'packet.json'
