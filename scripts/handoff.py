#!/usr/bin/env python3
"""Coordinator commands for portable assignments and verified human returns."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import write_new_json,sha256_file
from ai4de.analyst_export import export_toolkit,export_task
from ai4de.review_io import reference_task,assessment_task,conventional_task,read_return,approve_reference,apply_assessment
from ai4de.review_workflow import validate_exposures,validate_roster,authorize_assignment
from ai4de.supervision import checkpoint_task
from ai4de.scoring import run_snapshot_hash


def read(path):return json.loads(Path(path).read_text())


def main():
    p=argparse.ArgumentParser(description=__doc__);commands=p.add_subparsers(dest='command',required=True)
    q=commands.add_parser('export');q.add_argument('--packet',nargs='*',type=Path,default=[]);q.add_argument('--readiness',required=True,type=Path);q.add_argument('--output',required=True,type=Path)
    for name in ('reference-task','assessment-task','supervision-task','conventional-task'):
        q=commands.add_parser(name);q.add_argument('--source',type=Path,required=True);q.add_argument('--person',nargs='+',required=True);q.add_argument('--output',type=Path,required=True)
        q.add_argument('--roster',type=Path,required=True);q.add_argument('--exposures',type=Path,required=True)
        if name=='reference-task':q.add_argument('--previews',type=Path)
        if name=='conventional-task':q.add_argument('--case',type=Path,required=True)
        if name=='supervision-task':q.add_argument('--checkpoint',choices=['design','draft'],required=True)
    q=commands.add_parser('check-roster');q.add_argument('--roster',type=Path,required=True);q.add_argument('--exposures',type=Path,required=True);q.add_argument('--registry',type=Path,default=ROOT/'registry/pilot_studies.json')
    q=commands.add_parser('import-returns');q.add_argument('--task',type=Path,required=True);q.add_argument('--roster',type=Path,required=True);q.add_argument('--exposures',type=Path,required=True);q.add_argument('--return-zip',type=Path,nargs='+',required=True);q.add_argument('--output',type=Path,required=True)
    for name in ('approve-reference','apply-assessment'):
        q=commands.add_parser(name);q.add_argument('--source',type=Path,required=True);q.add_argument('--task',type=Path,required=True);q.add_argument('--reviews',type=Path,required=True);q.add_argument('--roster',type=Path,required=True);q.add_argument('--exposures',type=Path,required=True)
        if name=='approve-reference':q.add_argument('--output',type=Path,required=True)
        if name=='apply-assessment':q.add_argument('--supersede',action='store_true')
    args=p.parse_args()
    try:
        if args.command.endswith('-task'):
            if args.command in ('reference-task','conventional-task'):sid=read(args.source)['study_id']
            elif args.command=='assessment-task':sid=read(args.source/'episode.json')['study_id']
            else:sid=checkpoint_task(args.source,'expert',args.checkpoint)['study_id']
            authorize_assignment({'study_id':sid,'kind':args.command.removesuffix('-task'),'assigned_reviewers':args.person},read(args.roster),read(args.exposures))
        if args.command=='export':result=str(export_toolkit(args.packet,args.output,read(args.readiness)))
        elif args.command=='reference-task':result=str(reference_task(args.source,args.person,args.output,args.previews))
        elif args.command=='conventional-task':result=str(conventional_task(args.source,args.person,args.output,args.case))
        elif args.command=='assessment-task':result=str(assessment_task(args.source,args.person,args.output))
        elif args.command=='supervision-task':
            task=checkpoint_task(args.source,'expert',args.checkpoint);task['assigned_reviewers']=args.person
            stage=args.source/'shared' if args.checkpoint=='design' else args.source/'arms/expert/draft'
            files={n:stage/'report.json' if n=='checkpoint/report.json' else stage/'task'/n for n in task['files']}
            result=str(export_task(task,files,args.output))
        elif args.command=='check-roster':
            registry=read(args.registry);roster=read(args.roster);validate_exposures(roster,read(args.exposures))
            validate_roster(roster,[s['study_id'] for s in registry['studies']],registry['proposed_conventional_subset'])
            result={'status':'roles_valid','unfilled_source_slots':registry['missing_slots']}
        elif args.command=='import-returns':
            task=read(args.task);roster=read(args.roster);validate_exposures(roster,read(args.exposures))
            returns=[read_return(path,task,roster) for path in args.return_zip]
            write_new_json(args.output,{'task_package_hash':task['package_hash'],'returns':returns,'reviews':[r['review'] for r in returns]})
            result={'status':'returns_validated','output':str(args.output),'n':len(returns)}
        else:
            task=read(args.task);roster=read(args.roster);reviews=read(args.reviews)['reviews'];exposures=read(args.exposures)
            validate_exposures(roster,exposures)
            if args.command=='approve-reference':result=str(approve_reference(args.source,task,reviews,roster,args.output,exposures))
            else:
                result=apply_assessment(args.source,task,reviews,roster,args.supersede)
        print(json.dumps(result,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError) as exc:print(json.dumps({'error':str(exc)}));return 2

if __name__=='__main__':raise SystemExit(main())
