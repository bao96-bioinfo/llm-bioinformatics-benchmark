#!/usr/bin/env python3
"""Build and execute the two current notebooks from saved evidence only."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import nbformat
from nbclient import NotebookClient
from readable_notebooks.reliability import build as build_reliability
from readable_notebooks.papers import build as build_papers

ROOT=Path(__file__).resolve().parents[1]
READ=lambda p:json.loads(Path(p).read_text())
SHA=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()


def evidence():
    bundle=READ(ROOT/'registry/published-reanalysis-notebook-001.json')
    full=READ(ROOT/'registry/full-results-audit-003.json')
    example=next(p for p in bundle['studies'] if p['study_id']=='GSE218522')['example']
    record=next(r for r in full['runs'] if r['episode_id']==example['episode_id'])
    run=Path(READ(ROOT/record['local_audit_path'])['run_path'])
    prompts={}
    for p in bundle['studies']:
        sid=p['study_id']
        prompts[sid]={kind:(ROOT/'data/capability/release-001/cases'/sid/kind/'prompt.txt').read_text()
                      for kind in ('ordinary','specific')}
    source_paths=['registry/reliability-assessment-001.json','registry/published-reanalysis-notebook-001.json',
                  'registry/full-results-audit-003.json','registry/reliability-rds-001.json',
                  'results/capability/format-recovery-001/completion.json',
                  'runs/capability/format-recovery-001/policy.json','scripts/reference_deseq2.R']
    summaries={}
    for view in ('strict','assisted'):
        name=f'results/capability/format-recovery-001/{view}/summary.json'
        source_paths.append(name);summaries[view]=READ(ROOT/name)
    data=dict(schema_version=1,scope='Presentation of unchanged saved evidence; no model calls or refits.',
        summaries=summaries,prompts=prompts,reference_program=(ROOT/'scripts/reference_deseq2.R').read_text(),
        formatting_reminder=READ(ROOT/'runs/capability/format-recovery-001/policy.json')['format_message'],
        completion=READ(ROOT/'results/capability/format-recovery-001/completion.json'),
        example=dict(example,trace=READ(run/'trace.json')),
        timing=[{k:r[k] for k in ('episode_id','study_id','role','config_id','condition_id','total_attempt_seconds','known_attempt_seconds')} for r in full['runs']],
        batch_diagnostic=full['batch_diagnostic'],staging_sensitivity=full['staging_sensitivity'],
        object_checks=READ(ROOT/'registry/reliability-rds-001.json'),
        source_hashes={p:SHA(ROOT/p) for p in source_paths})
    target=ROOT/'registry/readable-notebooks-evidence-001.json'
    target.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--only',choices=['agents','papers'])
    args=ap.parse_args()
    evidence()
    for key,name,builder in [('agents','01_agent_analysis.ipynb',build_reliability),
                             ('papers','02_published_studies.ipynb',build_papers)]:
        if args.only and args.only!=key: continue
        target=ROOT/'notebooks'/name
        nb=builder(ROOT)
        if target.exists():
            previous=nbformat.read(target,as_version=4)
            if 'kernelspec' in previous.metadata:
                nb.metadata['kernelspec']=previous.metadata['kernelspec']
            display_settings={c.source:c.metadata.get('jupyter') for c in previous.cells if c.cell_type=='code'}
            for cell in nb.cells:
                if cell.cell_type=='code' and cell.source in display_settings:
                    if display_settings[cell.source] is None:
                        cell.metadata.pop('jupyter',None)
                    else:
                        cell.metadata['jupyter']=display_settings[cell.source]
        nbformat.validate(nb)
        NotebookClient(nb,timeout=600,kernel_name='python3',resources={'metadata':{'path':str(ROOT)}}).execute()
        nbformat.write(nb,target)
        print(f'{target.relative_to(ROOT)}: {len(nb.cells)} cells, executed successfully',flush=True)


if __name__=='__main__': main()
