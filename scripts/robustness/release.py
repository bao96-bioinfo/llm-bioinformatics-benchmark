"""Prepare immutable public cases; private maps never enter agent workspaces."""
from collections import defaultdict
import csv
import gzip
import json
from pathlib import Path
import re
import shutil

from ai4de.artifacts import digest, sha256_file, tree_hash, utc_now, write_new_json
from ai4de.capability_release import software_hashes as historical_software_hashes
from .design import CONDITIONS, transform_inputs, decode_inputs, public_files, build_prompt, schedule_block

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'data/capability/release-001/cases/GSE194273/specific'
GTF=ROOT/'data/raw/GSE194273/gencode.vM13.annotation.gtf.gz'


def read_json(path):return json.loads(Path(path).read_text())


def load_source():
    with (SOURCE/'input/counts.tsv').open() as stream:
        reader=csv.reader(stream,delimiter='\t');header=next(reader);rows=list(reader)
    with (SOURCE/'input/samples.tsv').open() as stream:samples=list(csv.DictReader(stream,delimiter='\t'))
    if header[1:]!=[s['sample_id'] for s in samples]:raise ValueError('Source sample order mismatch')
    ids=[r[0] for r in rows];needed=set(ids);names=defaultdict(set)
    with gzip.open(GTF,'rt') as stream:
        for line in stream:
            if line.startswith('#'):continue
            fields=line.rstrip().split('\t')
            if fields[2]!='gene':continue
            attributes=dict(re.findall(r'(\w+) "([^"]*)";',fields[8]))
            key=attributes.get('gene_id')
            if key in needed and attributes.get('gene_name'):names[key].add(attributes['gene_name'])
    annotation={key:next(iter(names[key])) if len(names[key])==1 else None for key in ids}
    metadata=read_json(SOURCE/'case.json')
    source=dict(ids=ids,counts=[r[1:] for r in rows],samples=samples,names=annotation,
        requested=read_json(SOURCE/'input/requested_features.json'),
        condition_a=metadata['condition_a'],condition_b=metadata['condition_b'],
        contract=metadata['reference_validation']['contract'])
    if (len(ids),len(samples),sum(v is not None for v in annotation.values()))!=(55450,8,45737):
        raise ValueError('Source dimensions or exact-version annotation coverage changed')
    return source


def software_hashes():
    paths=[*ROOT.glob('scripts/robustness/*.py'),ROOT/'scripts/run_robustness_evaluation.py',
           ROOT/'configs/robustness.json',ROOT/'prompts/robustness/templates.json',
           ROOT/'analysis/reliability.py',ROOT/'analysis/capability_audit.py',ROOT/'scripts/reference_deseq2.R',
           ROOT/'scripts/complete_capability_evaluation.py']
    return {**historical_software_hashes(),**{str(p.relative_to(ROOT)):sha256_file(p) for p in sorted(paths) if p.is_file()}}


def inventory(root):
    return {str(p.relative_to(root)):sha256_file(p) for p in sorted(Path(root).rglob('*'))
            if p.is_file() and p.name!='manifest.json'}


def prepare_release(output, source=None):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    real=source is None
    source=load_source() if source is None else source
    protocol=read_json(ROOT/'configs/robustness.json')
    templates=read_json(ROOT/'prompts/robustness/templates.json')
    action_contract=read_json(ROOT/'prompts/output_contract.json')
    common=read_json(ROOT/'prompts/common.json')['instructions']
    write_new_json(output/'protocol.json',protocol);write_new_json(output/'templates.json',templates)
    cases=[];checks=[]
    for condition,label in CONDITIONS:
        data,maps=transform_inputs(source,condition,protocol['seed'])
        restored=decode_inputs(data,maps)
        if any(restored[k]!=source[k] for k in ('counts','samples','requested')):
            raise ValueError('Transformation changes original measurements')
        write_new_json(output/'private'/f'{condition}.json',maps)
        files=public_files(data)
        for style in ('ordinary','specific'):
            case=output/'cases'/condition/style;(case/'input').mkdir(parents=True)
            for name,text in files.items():(case/'input'/name).write_text(text)
            prompt=build_prompt(data,condition,style,templates,action_contract,common)
            (case/'prompt.txt').write_text(prompt+'\n')
            public='\n'.join([prompt,*files.values()])
            if condition in ('C08','C18') and set(re.findall(r'ENSMUSG\d+(?:\.\d+)?',public)) & set(source['ids']):
                raise ValueError('Original gene ID leaked into masked case')
            if condition in ('C06','C07','C18') and 'GSE194273' in public:raise ValueError('Study context leaked')
            if condition in ('C07','C18'):
                forbidden=[s['sample_id'] for s in source['samples']]+[source['condition_a'],source['condition_b']]
                # Exact strings, avoiding substring collisions in tiny engineering fixtures.
                if real and any(value in public for value in forbidden):raise ValueError('Neutral metadata leaked')
            cases.append(dict(condition_id=condition,style=style,label=label,path=str(case.relative_to(output)),
                              case_hash=tree_hash(case),input_hash=tree_hash(case/'input')))
        checks.append(dict(condition_id=condition,measurements_restored=True,n_rows=len(source['ids']),
                           n_samples=len(source['samples']),n_requested=len(source['requested'])))
    if real:
        (output/'private/reference').mkdir()
        shutil.copy2(SOURCE/'_reference/full_results.tsv',output/'private/reference/full_results.tsv')
        write_new_json(output/'private/reference/contract.json',source['contract'])
    source_paths=[SOURCE/'input/counts.tsv',SOURCE/'input/samples.tsv',SOURCE/'input/requested_features.json',
                  SOURCE/'_reference/full_results.tsv',GTF] if real else []
    write_new_json(output/'validation.json',dict(checks=checks,n_known=sum(v is not None for v in source['names'].values()),
        n_unknown=sum(v is None for v in source['names'].values()),data_kind='observed_study' if real else 'engineering_fixture'))
    manifest=dict(schema_version=1,created_at=utc_now(),protocol_hash=digest(protocol),cases=cases,
                  data_kind='observed_study' if real else 'engineering_fixture',
                  source_hashes={str(p.relative_to(ROOT)):sha256_file(p) for p in source_paths},files=inventory(output))
    write_new_json(output/'manifest.json',manifest)
    return manifest


def load_release(root):
    root=Path(root).resolve();manifest=read_json(root/'manifest.json')
    if inventory(root)!=manifest['files']:raise ValueError('Release files changed')
    protocol=read_json(root/'protocol.json')
    if digest(protocol)!=manifest['protocol_hash']:raise ValueError('Protocol changed')
    return dict(root=root,manifest=manifest,protocol=protocol)


def append_schedule(root, repeat, output):
    release=load_release(root)
    cases={(c['condition_id'],c['style']):c for c in release['manifest']['cases']}
    rows=[]
    for row in schedule_block(release['protocol'],repeat):
        case=cases[row['condition_id'],row['style']]
        rows.append(dict(row,case_path=case['path'],case_hash=case['case_hash']))
    block=dict(repeat=repeat,release_manifest_sha256=sha256_file(Path(root)/'manifest.json'),episodes=rows)
    write_new_json(output,block);return block


def load_schedule(root,path):
    release=load_release(root);block=read_json(path)
    if block['release_manifest_sha256']!=sha256_file(Path(root)/'manifest.json'):raise ValueError('Schedule release changed')
    expected=schedule_block(release['protocol'],block['repeat'])
    cases={(c['condition_id'],c['style']):c for c in release['manifest']['cases']}
    for row in expected:
        case=cases[row['condition_id'],row['style']];row.update(case_path=case['path'],case_hash=case['case_hash'])
    if block['episodes']!=expected:raise ValueError('Schedule changed')
    return release,block
