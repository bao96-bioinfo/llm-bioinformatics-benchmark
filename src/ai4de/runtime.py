"""Immutable analysis images and the shared unprivileged container boundary."""

import os
from pathlib import Path
import re
import json
import platform
import shutil
import subprocess
import uuid

from .artifacts import sha256_file, utc_now, write_new_json

ROOT=Path(__file__).resolve().parents[2]


def validate_image_reference(image):
    if not isinstance(image, str) or not re.fullmatch(r'(?:[A-Za-z0-9./_:-]+@)?sha256:[0-9a-f]{64}', image):
        raise ValueError('A full sha256 image digest or immutable local image ID is required')
    return image


def restricted_command(image, input_dir, work_dir, name, arguments):
    validate_image_reference(image)
    inputs, work = Path(input_dir).resolve(), Path(work_dir).resolve()
    if not inputs.is_dir() or not work.is_dir() or inputs == work or any(',' in str(p) for p in (inputs,work)):
        raise ValueError('Distinct existing input/work directories without commas are required')
    if not isinstance(arguments,list) or not arguments or any(not isinstance(a,str) for a in arguments):
        raise ValueError('Container arguments must be a nonempty list of strings')
    uid, gid = os.getuid(), os.getgid()
    if uid == 0:
        raise ValueError('Launch analysis as a non-root host user so bind-mounted outputs have safe ownership')
    return ['docker','run','--rm','--pull','never','--name',name,'--network','none','--read-only',
            '--user',f'{uid}:{gid}','--cap-drop','ALL','--security-opt','no-new-privileges',
            '--pids-limit','256','--memory','8g','--cpus','2','--tmpfs','/tmp:rw,nosuid,size=1g',
            '--env','R_USER=/tmp','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1',
            '--mount',f'type=bind,source={inputs},target=/input,readonly',
            '--mount',f'type=bind,source={work},target=/work','--workdir','/work',image,*arguments]


def validate_probe(probe):
    if (not isinstance(probe,dict) or not re.fullmatch(r'4\.5\.\d+',str(probe.get('R','')))
        or probe.get('DESeq2')!='1.50.2' or probe.get('Bioconductor')!='3.22'
        or type(probe.get('uid')) is not int or probe['uid']<=0
        or probe.get('up_network_interfaces')!=['lo'] or probe.get('nonloopback_routes')!=[]
        or not probe.get('installed_packages')
        or any(probe.get(k) is not True for k in ('functional_fit','input_write_denied','root_write_denied','work_write_succeeded'))
        or probe.get('hidden_reference_visible') is not False):
        raise ValueError('Analysis runtime version, functional fit or isolation probe failed')
    return probe


def validate_runtime(runtime):
    """Verify runtime evidence for both file-based and direct runner callers."""
    validate_image_reference(runtime.get('container_image'))
    record=runtime.get('runtime_probe',{})
    if record.get('status')!='passed': raise ValueError('A completed runtime probe is required')
    probe_path=Path(record['path'])
    if sha256_file(probe_path)!=record.get('sha256'): raise ValueError('Runtime probe hash changed')
    probe=json.loads(probe_path.read_text())
    if probe.get('container_image')!=runtime['container_image']: raise ValueError('Runtime image differs from the probed image')
    validate_probe(probe)
    return runtime


def load_verified_runtime(path):
    path=Path(path).resolve()
    runtime=json.loads(path.read_text())
    probe=Path(runtime.get('runtime_probe',{}).get('path',''))
    if not probe.is_absolute():
        from .artifacts import safe_path
        runtime['runtime_probe']['path']=str(safe_path(path.parent,probe))
    return validate_runtime(runtime)


def run_logged(command, directory, timeout):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=False)
    write_new_json(directory/'request.json',{'command':command,'created_at':utc_now(),'timeout_seconds':timeout})
    with (directory/'stdout.txt').open('x') as stdout, (directory/'stderr.txt').open('x') as stderr:
        try:
            process=subprocess.run(command,stdout=stdout,stderr=stderr,text=True,timeout=timeout)
            record={'returncode':process.returncode}
        except (OSError,subprocess.TimeoutExpired) as exc:
            stderr.write(str(exc)+'\n')
            record={'returncode':None,'error':type(exc).__name__}
    write_new_json(directory/'execution.json',{**record,'finished_at':utc_now()})
    if record['returncode']!=0:
        raise RuntimeError(f'Command failed; see {directory}')
    return (directory/'stdout.txt').read_text()


def prepare_runtime(output, execute=False, reuse_build=None):
    output=Path(output).resolve()
    versions=json.loads((ROOT/'runtime/versions.json').read_text())
    arch={'arm64':'arm64','aarch64':'arm64','x86_64':'amd64','AMD64':'amd64'}.get(platform.machine())
    if arch not in versions['base_images']: raise ValueError('Unsupported host architecture; select a verified image platform explicitly')
    base=versions['base_repository']+'@'+versions['base_images'][arch]
    report={'created_at':utc_now(),'purpose':'analysis_runtime_preparation_not_scientific_results',
            'platform':'linux/'+arch,'base_image':base,'versions':versions,
            'status':'dry_run','output':str(output)}
    if reuse_build is not None:
        reuse_build=Path(reuse_build).resolve()
        image=validate_image_reference((reuse_build/'image-id.txt').read_text().strip())
        previous=json.loads((reuse_build/'plan.json').read_text())
        report.update({'base_image':previous['base_image'],'reused_image':image,
                       'reused_build_path':str(reuse_build),'reused_plan_sha256':sha256_file(reuse_build/'plan.json')})
    if not execute: return report
    output.mkdir(parents=True,exist_ok=False)
    write_new_json(output/'plan.json',report)
    stage='docker_version'
    try:
        print(f'Checking Docker; logs: {output}/logs',flush=True)
        run_logged(['docker','version','--format','{{json .Server}}'],output/'logs'/stage,30)
        stage='build_context'
        context=output/'build-context'; context.mkdir()
        for name in ('Dockerfile','install.R','check_runtime.R','probe_runtime.py'):
            shutil.copyfile(ROOT/'runtime'/name,context/name)
        source=context/'DESeq2_1.50.2.tar.gz'
        cache=ROOT/'data/runtime/sources/DESeq2_1.50.2.tar.gz'
        if cache.exists():
            shutil.copyfile(cache,source)
        else:
            run_logged(['curl','--fail','--silent','--show-error','--location','--max-time','300',versions['source_url'],'-o',str(source)],output/'logs/source_download',330)
        if sha256_file(source)!=versions['source_sha256']: raise ValueError('DESeq2 source hash mismatch')
        write_new_json(output/'build_inputs.json',{p.name:sha256_file(p) for p in sorted(context.iterdir())})
        stage='build'
        if reuse_build is None:
            print(f'Building pinned {report["platform"]} image; this may take several minutes.',flush=True)
            run_logged(['docker','build','--platform',report['platform'],'--build-arg','BASE_IMAGE='+base,
                        '--iidfile',str(output/'image-id.txt'),'-f',str(context/'Dockerfile'),str(context)],output/'logs'/stage,7200)
        else:
            print('Reusing the existing immutable image; no package installation.',flush=True)
            (output/'image-id.txt').write_text(image+'\n')
        image=validate_image_reference((output/'image-id.txt').read_text().strip())
        stage='image_inspect'
        inspected=json.loads(run_logged(['docker','image','inspect',image],output/'logs'/stage,30))[0]
        if inspected['Id']!=image or inspected['Architecture']!=arch or inspected['Os']!='linux':
            raise ValueError('Built image identity/platform differs from requested image')
        stage='probe'
        probe_root=output/'probe'; inputs=probe_root/'input'; work=probe_root/'work'
        inputs.mkdir(parents=True); work.mkdir()
        for script in ('probe_runtime.py','check_runtime.R'):
            shutil.copyfile(ROOT/'runtime'/script,work/script)
        write_new_json(output/'probe_scripts.json',{p.name:sha256_file(p) for p in work.iterdir()})
        (inputs/'marker.txt').write_text('read-only runtime fixture')
        hidden=probe_root/'hidden-reference.txt'; hidden.write_text('software fixture; must remain outside the container')
        name='ai4de-probe-'+uuid.uuid4().hex
        command=restricted_command(image,inputs,work,name,['python3','/work/probe_runtime.py',str(hidden)])
        print('Checking R/DESeq2, Python, mounts, user and network isolation.',flush=True)
        try:
            probe=json.loads(run_logged(command,output/'logs'/stage,600))
        finally:
            subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=30)
        validate_probe(probe)
        probe.update({'container_image':image,'platform':report['platform']})
        write_new_json(output/'probe.json',probe)
        runtime={'container_image':image,'platform':report['platform'],'code_timeout_seconds':600,
                 'runtime_probe':{'status':'passed','path':str(output/'probe.json'),'sha256':sha256_file(output/'probe.json')},
                 'isolation_review':{'status':'pending','reviewer':None,
                     'notes':'Container software/isolation probe passed. GPT/Claude interface review remains separate; Gemini deferred.'}}
        write_new_json(output/'runtime.json',runtime)
        report.update({'status':'ready','container_image':image,'runtime_path':str(output/'runtime.json')})
    except (OSError,ValueError,KeyError,IndexError,RuntimeError,subprocess.SubprocessError) as exc:
        report.update({'status':'failed','failed_stage':stage,'error':str(exc)})
    write_new_json(output/'status.json',report)
    return report
