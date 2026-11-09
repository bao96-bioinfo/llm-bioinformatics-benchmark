"""Source-only public packets. This module never reads publication result tables."""
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from ai4de.artifacts import sha256_file, tree_hash, write_new_json
from ai4de.reference import read_gtf_genes
from ai4de.staging import integer, read_rows

ROOT = Path(__file__).resolve().parents[2]
STUDIES = {
    'GSE194273': dict(condition_a='selp_low', condition_b='selp_high', samples=8,
                      baseline_design='~ pair + condition', paired=True),
    'GSE322686': dict(condition_a='10weeks', condition_b='30weeks', samples=9,
                      baseline_design='~ condition', paired=False),
    'GSE218522': dict(condition_a='Normoxia_TAC', condition_b='Hypoxia_TAC', samples=24,
                      baseline_design='~ condition', paired=False),
}
PUBLIC_FILES = {'counts.tsv','samples.tsv','annotation.tsv','requested_features.json',
                'comparison.json','data_dictionary.json','manifest.json'}
FORBIDDEN_KEYS = {'source_claim','source_notes','expected_claims','paper_claim','published_results',
                  'reference_results','author_code','analysis_contract','claimed_direction'}
COUNTERS = {'N_unmapped','N_multimapping','N_noFeature','N_ambiguous',
            '__no_feature','__ambiguous','__too_low_aQual','__not_aligned','__alignment_not_unique'}


def write_tsv(path, columns, rows):
    with Path(path).open('w',newline='') as stream:
        writer=csv.writer(stream,delimiter='\t',lineterminator='\n');writer.writerow(columns)
        for row in rows:
            writer.writerow(['NA' if v is None else v for v in row])


def geo_samples(study):
    records={};current=None
    for line in (ROOT/'data/raw'/study/(study+'_family.soft.txt')).read_text().splitlines():
        if line.startswith('^SAMPLE = '):
            current=line.split(' = ',1)[1]
            if current in records:raise ValueError('Duplicate GEO accession')
            records[current]=defaultdict(list)
        elif current and line.startswith('!Sample_') and ' = ' in line:
            key,value=line.split(' = ',1);records[current][key].append(value)
    return records


def sample_metadata(study):
    if study not in STUDIES:raise ValueError('Study is outside the approved cohort')
    result=[]
    for sid,fields in sorted(geo_samples(study).items()):
        title=fields['!Sample_title'][0]
        chars=dict(value.split(': ',1) for value in fields.get('!Sample_characteristics_ch1',[]) if ': ' in value)
        instrument=fields.get('!Sample_instrument_model',['NA'])[0]
        common=dict(sample_id=sid,biological_unit=sid,original_title=title,instrument=instrument)
        if study=='GSE194273':
            match=re.fullmatch(r'Pre-transplant Selp (low|high) LT-HSCs from aged donor rep([1-4])',title)
            if not match:continue
            group,rep=match.groups();pair='M'+rep
            row=dict(sample_id=sid,condition='selp_'+group,biological_unit=pair,pair=pair,
                     original_title=title,source_column=sid,sex=chars.get('gender','NA'),
                     strain=chars.get('strain','NA'),cell_type=chars.get('cell type','NA'),
                     age_category=fields['!Sample_source_name_ch1'][0],instrument=instrument)
        elif study=='GSE322686':
            match=re.fullmatch(r'NZBW_Kidney_(10|20|30)w_rep([1-3])',title)
            if not match:continue
            age,rep=match.groups()
            if chars.get('age')!=age+'w':raise ValueError('GEO title/age conflict')
            runs=[x.split(': ',1)[1] for x in fields.get('!Sample_description',[]) if x.startswith('original runid: ')]
            if len(runs)>1:raise ValueError('Multiple run IDs need explicit handling')
            row=dict(**common,condition=age+'weeks',source_column='NZBW_'+age+'w_rep'+rep,
                     age_weeks=int(age),tissue=chars.get('tissue','NA'),sequencing_run=runs[0] if runs else 'NA')
        else:
            match=re.fullmatch(r'Heart,\s+(Normoxia|Hypoxia)_(Sham|TAC)_([1-6])',title)
            if not match:continue
            oxygen,surgery,rep=match.groups();library=fields.get('!Sample_description',[])
            if len(library)!=1 or not library[0].isdigit():raise ValueError('Unmapped library identifier')
            if chars.get('cell line')!=oxygen or chars.get('treatment')!=surgery+' surgery':
                raise ValueError('GEO title/treatment conflict')
            row=dict(**common,condition=oxygen+'_'+surgery,source_column=library[0],oxygen=oxygen,
                     surgery=surgery,tissue=chars.get('tissue','NA'),genotype=chars.get('genotype','NA'),
                     geo_cell_line=chars.get('cell line','NA'))
        result.append(row)
    if len(result)!=STUDIES[study]['samples']:raise ValueError('Selected cohort count differs')
    if len({r['source_column'] for r in result})!=len(result):raise ValueError('Duplicate source column')
    return result


def source_counts(study, samples):
    raw=ROOT/'data/raw'/study;sources=[raw/(study+'_family.soft.txt')]
    if study=='GSE194273':
        tables=[];ids=None
        for sample in samples:
            paths=list(raw.glob(sample['sample_id']+'_*_ReadsPerGene.out.tab.gz'))
            if len(paths)!=1:raise ValueError('Raw sample count file is not unique')
            path=paths[0];sources.append(path);table=read_rows(path,{'delimiter':'\t'})
            current=[r[0] for r in table]
            if ids is not None and current!=ids:raise ValueError('Per-sample gene order differs')
            ids=current;tables.append([integer(r[1]) for r in table])
        values=np.array(tables,dtype=np.int64).T
    else:
        path=raw/(study+'_BulkRNA_rawcounts.txt.gz' if study=='GSE322686' else study+'_RawCountsAnnotated.xlsx')
        sources.append(path)
        fmt={'delimiter':'\t'} if study=='GSE322686' else dict(container='xlsx',sheet_member='xl/worksheets/sheet1.xml',first_row=2,last_row=40842,width=25)
        table=read_rows(path,fmt);header=table[0]
        if len(set(header))!=len(header):raise ValueError('Duplicate raw count column')
        indices=[header.index(s['source_column']) for s in samples]
        ids=[r[0] for r in table[1:]]
        values=np.array([[integer(r[i]) for i in indices] for r in table[1:]],dtype=np.int64)
    if not ids or len(set(ids))!=len(ids) or values.shape!=(len(ids),len(samples)):
        raise ValueError('Invalid counts/IDs shape')
    remove=[fid for fid in ids if fid in COUNTERS]
    keep=np.array([fid not in COUNTERS for fid in ids]);values=values[keep]
    return [fid for fid,yes in zip(ids,keep) if yes],values,sources,remove


def select_panel(study, ids, counts):
    totals={fid:int(sum(row)) for fid,row in zip(ids,counts)}
    key=lambda fid:hashlib.sha256(('instruction-study-v2|'+study+'|'+fid).encode()).hexdigest()
    zeros=sorted((fid for fid in ids if totals[fid]==0),key=key)[:2]
    positive=sorted((fid for fid in ids if totals[fid]>0),key=key)[:8-len(zeros)]
    chosen=zeros+positive
    if len(chosen)<min(8,len(ids)):
        chosen+=sorted(set(ids)-set(chosen),key=key)[:min(8,len(ids))-len(chosen)]
    return sorted(chosen)


@lru_cache(maxsize=1)
def _gencode():
    return read_gtf_genes(ROOT/'data/raw/GSE194273/gencode.vM13.annotation.gtf.gz')


def build_inputs(study_id, output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    samples=sample_metadata(study_id);ids,counts,sources,removed=source_counts(study_id,samples)
    spec=STUDIES[study_id];groups=Counter(r['condition'] for r in samples)
    minimum=min(groups[spec['condition_a']],groups[spec['condition_b']])
    write_tsv(output/'counts.tsv',['feature_id']+[s['sample_id'] for s in samples],
              ([fid,*row] for fid,row in zip(ids,counts)))
    columns=list(samples[0]);write_tsv(output/'samples.tsv',columns,([s[k] for k in columns] for s in samples))
    annotation=_gencode() if study_id=='GSE194273' else {}
    if study_id=='GSE194273':sources.append(ROOT/'data/raw/GSE194273/gencode.vM13.annotation.gtf.gz')
    write_tsv(output/'annotation.tsv',['feature_id','gene_name'],
              ([fid,annotation.get(fid,{}).get('gene_name') if study_id=='GSE194273' else fid] for fid in ids))
    write_new_json(output/'requested_features.json',select_panel(study_id,ids,counts))
    write_new_json(output/'comparison.json',dict(study_id=study_id,condition_a=spec['condition_a'],
        condition_b=spec['condition_b'],positive_effect_means=spec['condition_b'],
        reporting_rule=dict(adjusted_p_lt=.05,absolute_unshrunk_log2_fold_change_gte=1)))
    definitions={
        'sample_id':'Unique GEO library accession; one column of counts.tsv.',
        'condition':'Observed group label. All supplied groups belong to the fitting cohort; comparison.json specifies the target comparison.',
        'biological_unit':'Curated biological animal identifier; repeated values identify libraries from the same animal.',
        'pair':'Curated matching label for the two cell populations sampled from the same mouse.',
        'original_title':'Deposited sample title, retained as a label.',
        'source_column':'Original count-file column/library identifier, for source mapping.',
        'sex':'Deposited gender characteristic; not inferred for other studies.',
        'strain':'Deposited strain characteristic.', 'cell_type':'Deposited cell-type characteristic.',
        'age_category':'Deposited source description; the numeric age of each mouse is not supplied.',
        'instrument':'Deposited sequencing instrument model; not a processing-batch assignment.',
        'age_weeks':'Age in weeks parsed from the deposited age characteristic and verified against the sample title.',
        'tissue':'Deposited tissue characteristic.',
        'sequencing_run':'Run identifier only where recorded in that sample record; NA is not filled from another sample.',
        'oxygen':'Oxygen exposure parsed from the sample title and verified against the deposited characteristic.',
        'surgery':'Surgical group parsed from the sample title and verified against the deposited treatment.',
        'genotype':'Deposited genotype characteristic.',
        'geo_cell_line':'Literal GEO cell line characteristic; here it records Normoxia/Hypoxia, not a demonstrated cultured cell-line identity.',
    }
    unknown=['Per-library RNA integrity','Quantitative cell purity/composition','Collection/preparation batch',
             'Cage identity','Other unrecorded animal-level characteristics']
    write_new_json(output/'data_dictionary.json',dict(columns={k:definitions[k] for k in columns},
        missing_token='NA',unavailable_information=unknown,counts='Unnormalized integer gene counts. No statistical gene filter has been applied. Documented assignment-counter rows have been removed.',
        cohort='Use all supplied libraries for model fitting, including groups outside the two-group contrast when present.',
        annotation='Unknown annotations remain NA; exact original feature identifiers define identity.',
        reporting_panel='A fixed eight-feature panel selected by hashing raw-input IDs, including up to two all-zero features. It is a reporting check; analyze the complete count matrix.'))
    public_hashes={p.name:sha256_file(p) for p in sorted(output.iterdir())}
    write_new_json(output/'manifest.json',dict(study_id=study_id,files=public_hashes))
    # Equality against the earlier count packet is a source-integrity check, not a copied cohort or analysis.
    previous=ROOT/'data/capability/release-001/cases'/study_id/'ordinary/input/counts.tsv'
    lookup={fid:i for i,fid in enumerate(ids)};samples_lookup={s['sample_id']:i for i,s in enumerate(samples)}
    mismatches=0;checked=0
    with previous.open() as stream:
        reader=csv.DictReader(stream,delimiter='\t');shared=[k for k in reader.fieldnames[1:] if k in samples_lookup]
        for row in reader:
            fid=row['feature_id']
            if fid not in lookup:
                if fid not in COUNTERS:raise ValueError('A previous biological feature is missing from deposited counts')
                continue
            for sid in shared:
                checked+=1;mismatches+=int(integer(row[sid])!=counts[lookup[fid],samples_lookup[sid]])
    if mismatches:raise ValueError('Deposited counts differ from overlapping legacy source cells')
    validation=validate_public(output)
    return dict(study_id=study_id,sample_count=len(samples),group_count=len(groups),group_counts=dict(groups),
        biological_unit_count=len({s['biological_unit'] for s in samples}),feature_count=len(ids),
        minimum_filter_samples=minimum,removed_counter_ids=removed,input_hash=tree_hash(output),
        overlapping_legacy_count_cells=checked,overlapping_legacy_count_mismatches=mismatches,
        source_hashes={str(p.relative_to(ROOT)):sha256_file(p) for p in sources},
        metadata_inventory={k:dict(distinct=sorted({str(s[k]) for s in samples if str(s[k])!='NA'}),
                                  missing=sum(str(s[k])=='NA' for s in samples)) for k in columns},
        public_validation=validation)


def validate_public(path):
    path=Path(path)
    if {p.name for p in path.iterdir()}!=PUBLIC_FILES or any(not p.is_file() or p.is_symlink() for p in path.iterdir()):
        raise ValueError('Unexpected public file, directory or link')
    def walk(value):
        if isinstance(value,dict):
            if FORBIDDEN_KEYS & set(value):raise ValueError('Forbidden publication/reference key in public packet')
            for v in value.values():walk(v)
        elif isinstance(value,list):
            for v in value:walk(v)
    for filename in PUBLIC_FILES:
        if filename.endswith('.json'):walk(json.loads((path/filename).read_text()))
    manifest=json.loads((path/'manifest.json').read_text())
    if set(manifest['files'])!=PUBLIC_FILES-{'manifest.json'}:raise ValueError('Unexpected public inventory')
    for name,expected in manifest['files'].items():
        if sha256_file(path/name)!=expected:raise ValueError('Public input hash changed: '+name)
    return dict(status='passed',files=sorted(PUBLIC_FILES),publication_content_included=False)
