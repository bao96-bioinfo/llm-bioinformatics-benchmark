#!/usr/bin/env python3
"""Append frozen outcomes to a model-label-blinded independent-review packet."""
import json
from pathlib import Path
import random
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file,tree_hash,write_new_json,utc_now
from instruction_study.release import load_release,read_json
from instruction_study.supervisor import needs_finalization
from robustness.execution import bind,atomic_json,exclusive_lock


def prepare():
    release=load_release(ROOT/'data/instruction-study/release-002')
    run=ROOT/'runs/instruction-study/primary-001';output=ROOT/'results/instruction-study/independent-review-inputs-001'
    rows=list(release['schedule']);random.Random(20261109).shuffle(rows)
    configs=list(release['protocol']['configurations']);random.Random(20261110).shuffle(configs)
    setting={c['id']:f'setting-{i:02d}' for i,c in enumerate(configs,1)}
    mapping={f'A{i:03d}':dict(episode_id=r['episode_id'],config_id=r['config_id'],setting=setting[r['config_id']]) for i,r in enumerate(rows,1)}
    with exclusive_lock(output/'prepare.lock'):
        bind(ROOT/'build/instruction-study-independent-review-map.json',mapping)
        cases=[]
        for label,row in zip(mapping,rows):
            episode=run/'episodes'/row['episode_id']
            if needs_finalization(episode):continue
            result=read_json(episode/'result.json');strict=read_json(episode/'strict.json')
            if any(result.get(k)!=row[k] for k in ('episode_id','case_hash','protocol_hash')):raise ValueError('Episode identity changed')
            folder=output/label
            files={}
            for name in ('transcript.json','trace.json'):
                files[name]=episode/name
            for p in sorted((episode/'task/work').rglob('*')):
                if p.is_symlink():raise ValueError('Symlink in reviewed artifacts')
                if p.is_file() and p.suffix.lower() in ('.r','.py','.rds','.tsv','.csv','.json','.txt'):
                    files['work/'+p.relative_to(episode/'task/work').as_posix()]=p
            hashes={name:sha256_file(p) for name,p in files.items()}
            meta=dict(review_id=label,study_id=row['study_id'],instruction=row['condition_id'],
                setting=setting[row['config_id']],repeat=row['repeat'],status=result['status'],
                strict_status=strict['status'],format_rounds=result['format_rounds'],
                final_report=result.get('report'),source_result_sha256=sha256_file(episode/'result.json'),
                artifact_hashes=hashes,source_case_hash=row['case_hash'])
            if folder.exists():
                if read_json(folder/'case.json')!=meta:raise ValueError('Frozen review case changed')
                for name,h in hashes.items():
                    if sha256_file(folder/name)!=h:raise ValueError('Review artifact changed')
            else:
                folder.mkdir(parents=True)
                for name,p in files.items():
                    target=folder/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
                write_new_json(folder/'case.json',meta)
            cases.append({k:meta[k] for k in ('review_id','study_id','instruction','setting','repeat','status','strict_status')})
        inputs=output/'source-inputs'
        if not inputs.exists():
            for study in ('GSE194273','GSE322686','GSE218522'):
                shutil.copytree(release['root']/'cases'/study/'general/input',inputs/study)
        for study in ('GSE194273','GSE322686','GSE218522'):
            if tree_hash(inputs/study)!=tree_hash(release['root']/'cases'/study/'general/input'):raise ValueError('Review source inputs changed')
        coverage=dict(created_at=utc_now(),scheduled=270,available=len(cases),cases=cases,
            note='Model and effort labels replaced by stable anonymous setting IDs. Instruction is disclosed. Code or prose can reveal context, so reviewer blinding is not claimed complete.')
        atomic_json(output/'coverage.json',coverage)
        return dict(available=len(cases),scheduled=270,output=str(output.relative_to(ROOT)))


if __name__=='__main__':print(json.dumps(prepare(),indent=2))
