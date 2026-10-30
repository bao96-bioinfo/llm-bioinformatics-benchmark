#!/usr/bin/env python3
"""Build a separate, pinned R diagnostic image without changing evaluation runtime."""
import concurrent.futures
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
BASE='sha256:ee253eae41b098542cb2974856a562e78a1ab93cd9a3aaaf908a797d03546cdc'
PACKAGES=[('statmod','1.5.0','cran'),('limma','3.66.0','3.22'),('edgeR','4.8.2','3.22'),
          ('limma','3.50.3','3.14')]


def retrieve(package):
    name,version,release=package
    filename=f'{name}_{version}.tar.gz'
    destination=ROOT/'data/runtime/reanalysis-001/build-context'/filename
    if release=='cran':
        urls=[f'https://cran.r-project.org/src/contrib/Archive/{name}/{filename}',
              f'https://cloud.r-project.org/src/contrib/Archive/{name}/{filename}']
    else:
        urls=[f'{host}/packages/{release}/bioc/src/contrib/{suffix}{filename}'
              for suffix in ('',f'Archive/{name}/')
              for host in ('https://bioconductor.posit.co','https://ftp.gwdg.de/pub/misc/bioconductor','https://bioconductor.org')]
    failures=[]
    for url in urls:
        try:
            with urllib.request.urlopen(url,timeout=35) as response:data=response.read()
            with tarfile.open(fileobj=io.BytesIO(data),mode='r:gz') as archive:
                description=archive.extractfile(f'{name}/DESCRIPTION').read().decode()
            assert f'\nVersion: {version}\n' in '\n'+description
            destination.write_bytes(data)
            return {'name':name,'version':version,'release':release,'url':url,
                    'path':str(destination.relative_to(ROOT)),'sha256':hashlib.sha256(data).hexdigest(),
                    'failed_urls':failures}
        except Exception as exc:failures.append({'url':url,'error':str(exc)})
    return {'name':name,'version':version,'release':release,'status':'unavailable','failed_urls':failures}


def main():
    out=ROOT/'data/runtime/reanalysis-001';context=out/'build-context'
    context.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        packages=list(pool.map(retrieve,PACKAGES))
    (out/'sources.json').write_text(json.dumps(packages,indent=2)+'\n')
    unavailable=[p for p in packages if p.get('status')=='unavailable']
    for p in packages:print(p['name'],p['version'],p.get('status','downloaded'),flush=True)
    if unavailable:raise RuntimeError('Sources unavailable; inspect sources.json before adapting the build')
    base_tag='ai4de-evaluation-base:ee253eae41b0'
    subprocess.run(['docker','tag',BASE,base_tag],check=True)
    (context/'audit-compat.mk').write_text('PKG_CPPFLAGS += -DCalloc=R_Calloc -DFree=R_Free -DRealloc=R_Realloc\n')
    lines=[f'FROM {base_tag}','USER root','COPY *.tar.gz /opt/audit-sources/','COPY audit-compat.mk /opt/audit-compat.mk']
    for name,version,_ in PACKAGES:
        path='/usr/local/lib/R/site-library' if (name,version) in [('statmod','1.5.0'),('limma','3.66.0'),('edgeR','4.8.2')] else f'/opt/historical/{name}-{version}'
        compatibility='R_MAKEVARS_USER=/opt/audit-compat.mk ' if path.startswith('/opt/historical') else ''
        lines.append(f'RUN mkdir -p {path} && {compatibility}R CMD INSTALL --library={path} /opt/audit-sources/{name}_{version}.tar.gz')
    lines+=['USER 1000:1000','ENV R_LIBS_USER=/tmp/R-library']
    dockerfile=context/'Dockerfile';dockerfile.write_text('\n'.join(lines)+'\n')
    with (out/'build.log').open('w') as log:
        result=subprocess.run(['docker','build','--network=none','--iidfile',str(out/'image-id.txt'),'-t','ai4de-reanalysis:001',str(context)],stdout=log,stderr=subprocess.STDOUT)
    if result.returncode:raise RuntimeError(f'Build failed; read {out}/build.log')
    image=(out/'image-id.txt').read_text().strip()
    probe='cat(as.character(getRversion()),"\\n"); for(p in c("DESeq2","edgeR","limma","statmod")) cat(p,as.character(packageVersion(p)),"\\n")'
    checked=subprocess.run(['docker','run','--rm','--network','none','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=64m',image,'Rscript','-e',probe],capture_output=True,text=True,check=True)
    runtime={'container_image':image,'base_image':BASE,'purpose':'Separate post hoc reconstructions; not the model evaluation image',
             'packages':packages,'probe':checked.stdout,'historical_libraries':['/opt/historical/limma-3.50.3'],
             'historical_scope':'Historical unmodified package sources compiled under R4.5 with legacy allocation macros mapped to R_Calloc/R_Free/R_Realloc; not a recreation of every historical dependency.',
             'compiler_compatibility':'PKG_CPPFLAGS += -DCalloc=R_Calloc -DFree=R_Free -DRealloc=R_Realloc'}
    (out/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
    print(json.dumps(runtime,indent=2))


if __name__=='__main__':main()
