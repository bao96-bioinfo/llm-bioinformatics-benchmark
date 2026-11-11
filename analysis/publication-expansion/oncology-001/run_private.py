"""Run one reviewer calculation in an isolated, logged, pinned runtime."""
import argparse
import shutil
from reviewlib import ROOT, ANALYSIS, paths, sha, rel, read_json, new_json, now
from ai4de.runtime import load_verified_runtime
from instruction_study.qualification import execute_once

parser=argparse.ArgumentParser()
parser.add_argument('study'); parser.add_argument('case'); parser.add_argument('script',type=__import__('pathlib').Path)
parser.add_argument('--extra',action='append',default=[])
args=parser.parse_args()
p=paths(args.study)
hyp=p['output']/'initial_hypotheses.json'
if not hyp.exists(): raise ValueError('Record initial hypotheses before controlled calculations')
folder=p['analysis']/args.case; inputs=folder/'input'; work=folder/'work'
inputs.mkdir(parents=True,exist_ok=True); work.mkdir(exist_ok=True)
sources={name:p['public']/name for name in ['counts.tsv','samples.tsv','annotation.tsv']}
sources.update({name:p['private']/name for name in ['publication.tsv','spec.json']})
fit=p['ep']/'task/work/primary_fit.rds'
if fit.exists(): sources['primary_fit.rds']=fit
for arg in args.extra:
    src,name=arg.rsplit(':',1)
    if '/' in name or name in sources: raise ValueError('Extra input basename collision')
    sources[name]=ROOT/src
bindings={}
for name,source in sources.items():
    target=inputs/name
    if not target.exists(): shutil.copyfile(source,target)
    if sha(target)!=sha(source): raise ValueError('Input copy differs')
    bindings[rel(source)]=sha(source)
spec=read_json(p['private']/'spec.json')
settings={k:spec[k] for k in ['study_id','condition_a','condition_b','baseline_design']}
settings['condition_id']='specific_covariate'
if not (inputs/'inspection_settings.json').exists(): new_json(inputs/'inspection_settings.json',settings)
script=(ROOT/args.script).resolve(); target=work/script.name
if not target.exists(): shutil.copyfile(script,target)
if sha(script)!=sha(target): raise ValueError('Executed script changed')
runtime_path=ROOT/'data/runtime/evaluation-001/runtime.json'
runtime=load_verified_runtime(runtime_path)
runtime['protocol']=read_json(ROOT/'data/publication-expansion/release-001/protocol.json')
binding=dict(created_utc=now(),role='Independent reviewer calculation, never a replacement for the evaluated output',
    initial_hypotheses_path=rel(hyp),initial_hypotheses_sha256=sha(hyp),input_source_hashes=bindings,
    code_path=rel(script),code_sha256=sha(script),runtime_path=rel(runtime_path),runtime_sha256=sha(runtime_path))
if not (folder/'binding.json').exists(): new_json(folder/'binding.json',binding)
obs=execute_once(inputs,work,runtime,dict(action='run_code',path='work/'+script.name,args=[]),folder/'execution.json')
print(obs['stdout'][-7000:])
print(obs['stderr'][-3000:])
print(rel(folder/'execution.json'))
