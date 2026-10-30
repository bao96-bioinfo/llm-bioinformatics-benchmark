#!/usr/bin/env python3
"""Pinned ashr diagnostic extension; separate from frozen evaluation runtime."""
import concurrent.futures, hashlib, io, json, subprocess, tarfile, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PACKAGES=[('truncnorm','1.0-9'),('SQUAREM','2026.1'),('etrunct','0.1'),('invgamma','1.2'),('irlba','2.3.5.1'),('mixsqp','0.3-54'),('ashr','2.2-63')]
def main():
    out=ROOT/'data/runtime/reanalysis-shrinkage-001'; ctx=out/'build-context';ctx.mkdir(parents=True,exist_ok=True)
    if (out/'runtime.json').exists():raise ValueError('Completed runtime exists')
    def get(pair):
        name,version=pair; filename=f'{name}_{version}.tar.gz'; failures=[]
        for base in ['https://cloud.r-project.org/src/contrib/','https://cloud.r-project.org/src/contrib/Archive/'+name+'/']:
            url=base+filename
            try:
                data=urllib.request.urlopen(url,timeout=50).read()
                with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as t: desc=t.extractfile(name+'/DESCRIPTION').read().decode()
                assert '\nVersion: '+version+'\n' in '\n'+desc
                (ctx/filename).write_bytes(data)
                return dict(name=name,version=version,url=url,sha256=hashlib.sha256(data).hexdigest(),failed_urls=failures)
            except Exception as e:failures.append(dict(url=url,error=str(e)))
        raise RuntimeError(f'{pair}: {failures}')
    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool: sources=list(pool.map(get,PACKAGES))
    (out/'sources.json').write_text(json.dumps(sources,indent=2)+'\n')
    base=json.loads((ROOT/'data/runtime/reanalysis-001/runtime.json').read_text())['container_image']
    subprocess.run(['docker','tag',base,'ai4de-audit-base:shrinkage'],check=True)
    lines=['FROM ai4de-audit-base:shrinkage','USER root','COPY *.tar.gz /opt/shrinkage-sources/']
    for name,version in PACKAGES:lines.append(f'RUN R CMD INSTALL /opt/shrinkage-sources/{name}_{version}.tar.gz')
    lines+=['USER 1000:1000']
    (ctx/'Dockerfile').write_text('\n'.join(lines)+'\n')
    with (out/'build.log').open('w') as log: r=subprocess.run(['docker','build','--network=none','--iidfile',str(out/'image-id.txt'),'-t','ai4de-reanalysis-shrinkage:001',str(ctx)],stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError('Build failed; inspect '+str(out/'build.log'))
    image=(out/'image-id.txt').read_text().strip()
    probe=subprocess.run(['docker','run','--rm','--network','none',image,'Rscript','-e','library(ashr);cat(as.character(packageVersion("ashr")))'],capture_output=True,text=True,check=True)
    receipt=dict(container_image=image,base_image=base,packages=sources,probe=probe.stdout,purpose='Post hoc diagnostic shrinkage hypothesis; no change to model runtime')
    (out/'runtime.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
