#!/usr/bin/env python3
"""Audit saved agent analyses; never invokes a model or overwrites frozen scores."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'src')]
from analysis.capability_audit import audit_run,cumulative_time
from ai4de.artifacts import sha256_file,utc_now,write_new_json
from ai4de.capability_release import load_release
from ai4de.scenarios import read_results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results/capability/audit-003')
    args=parser.parse_args();out=args.output
    if out.exists():raise ValueError('Audit output must be new; preserve earlier audits')
    release=load_release(ROOT/'data/capability/release-001')
    read=lambda p:json.loads(Path(p).read_text())
    strict=read(ROOT/'results/capability/complete-001/selection.json')
    assisted=read(ROOT/'results/capability/format-recovery-001/selection.json')
    scores=read(ROOT/'results/capability/format-recovery-001/assisted/scores.json')
    strict={r['episode_id']:r for r in strict['episodes']};assisted={r['episode_id']:r for r in assisted['episodes']};scores={r['episode_id']:r for r in scores}
    expected={e['episode_id'] for e in release['schedule']}
    if set(strict)!=expected or set(assisted)!=expected or set(scores)!=expected or len(expected)!=780:raise ValueError('Incomplete or duplicated schedule/selection')
    references={};audits=[];out.mkdir(parents=True)
    for i,e in enumerate(release['schedule'],1):
        selected=assisted[e['episode_id']];run=Path(selected['path'])
        if sha256_file(run/'result.json')!=selected['result_sha256']:raise ValueError('Selected result changed')
        if e['study_id'] not in references:
            case=Path(e['case_path']);m=read(case/'case.json');references[e['study_id']]=read_results(case/m['reference_full_results'])
        audit=audit_run(e,run,scores[e['episode_id']],references[e['study_id']])
        paths=[a['path'] for a in strict[e['episode_id']]['attempts']+selected['attempts']]
        audit['timing']=cumulative_time(paths);audit['format_rounds']=selected['rounds_used']
        write_new_json(out/'runs'/f"{e['episode_id']}.json",audit);audits.append(audit)
        if i%60==0:print(f'Audited {i}/780 saved analyses',flush=True)
    summary={'created_at':utc_now(),'n_scheduled':780,'n_audited':len(audits),'model_calls':0,
             'interpretation':'Post-run evidence audit; original scientific endpoint scores remain unchanged.',
             'direct_execution':sum(a['artifact_evidence']['direct_execution'] for a in audits),
             'driver_execution':sum(a['artifact_evidence']['driver_execution'] for a in audits),
             'report_categories':dict(Counter(category for a in audits for category in {x['category'] for x in a['report_discrepancies']})),
             'missing_complete_timing':sum(a['timing']['total_seconds'] is None for a in audits),
             'source_hashes':{str(p.relative_to(ROOT)):sha256_file(p) for p in [ROOT/'results/capability/format-recovery-001/selection.json',ROOT/'results/capability/format-recovery-001/assisted/scores.json',ROOT/'data/capability/release-001/manifest.json',ROOT/'analysis/capability_audit.py',Path(__file__)]}}
    write_new_json(out/'summary.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':main()
