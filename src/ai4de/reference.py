"""Source-backed annotation and computational checks, never human approval."""

import csv
import gzip
import math
from pathlib import Path
import re
import shutil

from .artifacts import sha256_file, utc_now, write_new_json
from .scenarios import read_results, write_table
from .studies import validate_packet, files_by_role


def read_gtf_genes(path):
    path=Path(path)
    opener=gzip.open if path.suffix=='.gz' else open
    genes={}
    with opener(path,'rt') as stream:
        for number,line in enumerate(stream,1):
            if line.startswith('#') or not line.strip(): continue
            fields=line.rstrip('\n').split('\t')
            if len(fields)!=9: raise ValueError(f'Invalid GTF row {number}')
            if fields[2]!='gene': continue
            attributes=dict(re.findall(r'(\w+)\s+"([^"]*)"',fields[8]))
            fid=attributes.get('gene_id')
            if not fid: raise ValueError(f'Missing stable gene ID at GTF row {number}')
            gene={'feature_id':fid,'gene_name':attributes.get('gene_name') or None,
                  'gene_biotype':attributes.get('gene_biotype') or attributes.get('gene_type') or None}
            if fid in genes and genes[fid]!=gene: raise ValueError(f'Conflicting annotation for stable ID {fid}')
            genes[fid]=gene
    if not genes: raise ValueError('Annotation contains no gene records')
    return genes


def prepare_annotation(counts, gtf, output):
    counts,gtf,output=Path(counts),Path(gtf),Path(output)
    if output.exists(): raise FileExistsError(output)
    genes=read_gtf_genes(gtf)
    with counts.open() as stream:
        reader=csv.DictReader(stream,delimiter='\t')
        if not reader.fieldnames or reader.fieldnames[0]!='feature_id': raise ValueError('Counts lack stable feature IDs')
        ids=[r['feature_id'] for r in reader]
    if not ids or any(not fid for fid in ids) or len(ids)!=len(set(ids)): raise ValueError('Count feature IDs must be unique and nonempty')
    rows=[]
    for fid in ids:
        record=genes.get(fid,{})
        status='unmatched' if not record else ('named_match' if record['gene_name'] else 'missing_name')
        rows.append({'feature_id':fid,'gene_name':record.get('gene_name'),
                     'gene_biotype':record.get('gene_biotype'),'mapping_status':status})
    output.mkdir(parents=True,exist_ok=False)
    write_table(output/'annotation.tsv',rows,['feature_id','gene_name','gene_biotype','mapping_status'])
    report={'created_at':utc_now(),'status':'candidate_pending_independent_review',
            'mapping_rule':'exact stable ID; no alias substitution or version stripping',
            'counts_sha256':sha256_file(counts),'gtf_sha256':sha256_file(gtf),
            'annotation_sha256':sha256_file(output/'annotation.tsv'),
            'n_annotation_genes':len(genes),'n_count_features':len(ids),
            'n_named_matches':sum(r['mapping_status']=='named_match' for r in rows),
            'n_missing_name':sum(r['mapping_status']=='missing_name' for r in rows),
            'n_unmatched':sum(r['mapping_status']=='unmatched' for r in rows)}
    write_new_json(output/'annotation_provenance.json',report)
    return report


def compare_reference_tables(reference, starter):
    expected={r['feature_id']:r for r in read_results(reference)}
    observed={r['feature_id']:r for r in read_results(starter)}
    missing=sorted(set(expected)-set(observed)); extra=sorted(set(observed)-set(expected))
    mismatches=[]
    for fid in sorted(set(expected)&set(observed)):
        fields=[]
        for field in ('log2_fold_change','p_value','adjusted_p_value'):
            a,b=expected[fid][field],observed[fid][field]
            equal=(a is None and b is None) or (a is not None and b is not None and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12))
            if not equal: fields.append(field)
        if fields: mismatches.append({'feature_id':fid,'fields':fields})
    return {'pass':not missing and not extra and not mismatches,'n_reference_rows':len(expected),
            'n_starter_rows':len(observed),'missing_ids':missing,'extra_ids':extra,'mismatches':mismatches,
            'reference_sha256':sha256_file(reference),'starter_sha256':sha256_file(starter),
            'interpretation':'Computational agreement only; independent scientific review remains required.'}


def assemble_candidate_packet(study_path, additional_files, destination):
    study_path, destination=Path(study_path),Path(destination)
    if destination.exists(): raise FileExistsError(destination)
    study=validate_packet(study_path,require_review=False)
    sources=files_by_role(study,study_path.parent)
    if set(sources)&set(additional_files): raise ValueError('New candidate files cannot overwrite existing input roles')
    sources.update({role:Path(path) for role,path in additional_files.items()})
    if any(not re.fullmatch('[a-z][a-z0-9_]*',role) for role in sources): raise ValueError('Invalid packet file role')
    if any(path.is_symlink() or not path.is_file() for path in sources.values()): raise ValueError('Candidate sources must be regular files')
    before={role:sha256_file(path) for role,path in sources.items()}
    destination.mkdir(parents=True,exist_ok=False)
    files=[]
    for role,path in sources.items():
        name=role+path.suffix
        copied=destination/name
        shutil.copyfile(path,copied)
        observed=sha256_file(copied)
        if observed!=before[role]: raise ValueError('Source changed during candidate assembly')
        files.append({'path':name,'role':role,'sha256':observed})
    packet={**study,'files':files,'review':{'status':'pending'},
            'candidate_prepared_at':utc_now(),'source_packet_sha256':sha256_file(study_path)}
    write_new_json(destination/'packet.json',packet)
    validate_packet(destination/'packet.json',require_review=False)
    return destination/'packet.json'
