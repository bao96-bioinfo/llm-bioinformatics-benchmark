#!/usr/bin/env python3
"""Historical edgeR algorithms, with explicit R4.5 C/Fortran API compatibility."""
import difflib,hashlib,json,re,shutil,subprocess,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
VERSIONS=['3.34.0','3.28.1']
CHAR_ARGS={'dormqr':2,'dtrtrs':3,'dsytrf':1,'dgemv':1,'dpotrf':1,'dpotrs':1}
def patch_calls(s):
    additions=[]
    for m in re.finditer(r'F77_CALL\((\w+)\)\s*\(',s):
        n=CHAR_ARGS.get(m.group(1),0)
        if not n:continue
        depth=1;i=m.end()
        while depth:
            if s[i]=='(':depth+=1
            elif s[i]==')':depth-=1
            i+=1
        additions.append((i-1,' FCONE'*n))
    for i,text in reversed(additions):s=s[:i]+text+s[i:]
    return s

def main():
    out=ROOT/'data/runtime/reanalysis-legacy-001';ctx=out/'build-context';ctx.mkdir(parents=True,exist_ok=True)
    if (out/'runtime.json').exists():raise ValueError('Completed runtime exists')
    originals=json.loads((ROOT/'data/runtime/reanalysis-001/sources-with-historical-edgeR.json').read_text());sources=[];patches=[]
    for version in VERSIONS:
        src=ROOT/f'data/runtime/reanalysis-001/build-context/edgeR_{version}.tar.gz';dest=ctx/f'edgeR-{version}';dest.mkdir(exist_ok=True)
        with tarfile.open(src) as t:t.extractall(dest,filter='data')
        for p in (dest/'edgeR/src').glob('*.cpp'):
            before=p.read_text();after=patch_calls(before)
            if before!=after:
                p.write_text(after);patches+=list(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile=f'edgeR-{version}/'+p.name,tofile=f'edgeR-{version}/'+p.name))
        sources.append(next(p for p in originals if p['name']=='edgeR' and p['version']==version))
    (out/'compatibility.patch').write_text(''.join(patches))
    flags='PKG_CPPFLAGS += -DCalloc=R_Calloc -DFree=R_Free -DRealloc=R_Realloc\n'
    (ctx/'audit-compat.mk').write_text(flags)
    base=json.loads((ROOT/'data/runtime/reanalysis-001/runtime.json').read_text())['container_image'];subprocess.run(['docker','tag',base,'ai4de-audit-base:legacy'],check=True)
    lines=['FROM ai4de-audit-base:legacy','USER root','COPY audit-compat.mk /opt/audit-compat.mk']
    for version in VERSIONS:
        lines += [f'COPY edgeR-{version}/edgeR /opt/audit-src/edgeR-{version}',f'RUN mkdir -p /opt/historical/edgeR-{version} && R_MAKEVARS_USER=/opt/audit-compat.mk R CMD INSTALL --library=/opt/historical/edgeR-{version} /opt/audit-src/edgeR-{version}']
    lines+=['USER 1000:1000'];(ctx/'Dockerfile').write_text('\n'.join(lines)+'\n')
    with (out/'build.log').open('w') as log:r=subprocess.run(['docker','build','--network=none','--iidfile',str(out/'image-id.txt'),'-t','ai4de-reanalysis-legacy:001',str(ctx)],stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError('Build failed; read '+str(out/'build.log'))
    image=(out/'image-id.txt').read_text().strip();probes={}
    for version in VERSIONS:
        code=f'.libPaths(c("/opt/historical/edgeR-{version}","/opt/historical/limma-3.50.3",.libPaths()));library(edgeR);set.seed(1);d<-DGEList(matrix(rnbinom(800,mu=30,size=5),100,8));x<-model.matrix(~rep(0:1,each=4));d<-calcNormFactors(d);d<-estimateDisp(d,x);r<-glmLRT(glmFit(d,x));stopifnot(nrow(r$table)==100);cat(as.character(packageVersion("edgeR")),"100-gene fit completed\\n")'
        run=subprocess.run(['docker','run','--rm','--network','none',image,'Rscript','-e',code],capture_output=True,text=True,check=True);probes[version]=run.stdout
    receipt=dict(container_image=image,base_image=base,sources=sources,probes=probes,compatibility_patch=str((out/'compatibility.patch').relative_to(ROOT)),compatibility_patch_sha256=hashlib.sha256((out/'compatibility.patch').read_bytes()).hexdigest(),compiler_flags=flags,
        scope='Historical edgeR statistical algorithms compiled in R4.5.2; added Fortran character-length FCONE arguments and remapped legacy allocation macros only. This is not a full historical OS/R/dependency recreation.')
    (out/'runtime.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
