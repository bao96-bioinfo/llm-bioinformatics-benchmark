#!/usr/bin/env python3
"""Build pinned DESeq 1.25.0 for post hoc diagnostics, preserving evaluation images."""
from pathlib import Path
import hashlib
import json
import subprocess
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE = 'sha256:f70202dc51fa515ef0576e0e5fb3bc073c3ac663cb57f4f78ccd73e5f52b5806'
COMMIT = '73d04942a1b96c95313e188ffa9692830afdfacb'
SOURCE_SHA256 = '7dd58da842f0f8d7627589aecd5f3dd13328c6c57be4fca06235d6ab3f9a8728'
ORDER = ['bit', 'bit64', 'blob', 'DBI', 'RSQLite', 'XML', 'httr', 'png',
         'Biostrings', 'KEGGREST', 'AnnotationDbi', 'annotate', 'genefilter', 'geneplotter']


def cached_image(receipt, run=subprocess.run):
    image = receipt['container_image']
    checked = run(['docker','image','inspect',image],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return image if checked.returncode == 0 else None


def main():
    out = ROOT / 'data/runtime/reanalysis-deseq1-001'
    ctx = out / 'build-context'
    ctx.mkdir(parents=True, exist_ok=True)
    previous = None
    if (out / 'runtime.json').exists():
        previous = json.loads((out / 'runtime.json').read_text())
        available = cached_image(previous)
        if available is not None:
            print(available)
            return
    manifest = ROOT / 'registry/reanalysis-environments/deseq1-dependency-sources.json'
    dependencies = json.loads(manifest.read_text())
    sources = []
    for row in dependencies:
        path = ctx / row['filename']
        url = row['repository'] + '/' + row['filename']
        if not path.exists():
            with urllib.request.urlopen(url, timeout=90) as response:
                path.write_bytes(response.read())
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == row['sha256'], row['filename']
        sources.append(dict(package=row['package'], version=row['version'], url=url,
                            sha256=digest, path=str(path.relative_to(ROOT))))
    archive = ctx / 'DESeq_1.25.0.tar.gz'
    if not archive.exists():
        repository = ROOT / 'data/manuscript_reanalysis/GSE96566/DESeq-source'
        if not repository.exists():
            subprocess.run(['git', 'clone', 'https://git.bioconductor.org/packages/DESeq', str(repository)], check=True)
        subprocess.run(['git', '-C', str(repository), 'archive', '--format=tar.gz', '--prefix=DESeq/',
                        '--output=' + str(archive), COMMIT], check=True)
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == SOURCE_SHA256
    sources.append(dict(package='DESeq', version='1.25.0',
                        url='https://git.bioconductor.org/packages/DESeq', commit=COMMIT,
                        sha256=hashlib.sha256(archive.read_bytes()).hexdigest(), path=str(archive.relative_to(ROOT))))
    subprocess.run(['docker', 'tag', BASE, 'ai4de-audit-base:deseq1'], check=True)
    lines = ['FROM ai4de-audit-base:deseq1', 'USER root', 'COPY *.tar.gz /opt/deseq1-sources/']
    for package in ORDER:
        filename = next(x['filename'] for x in dependencies if x['package'] == package)
        lines.append(f'RUN R CMD INSTALL /opt/deseq1-sources/{filename}')
    lines += ['RUN mkdir -p /opt/historical/DESeq-1.25.0 && R CMD INSTALL --library=/opt/historical/DESeq-1.25.0 /opt/deseq1-sources/DESeq_1.25.0.tar.gz',
              'USER 1000:1000']
    (ctx / 'Dockerfile').write_text('\n'.join(lines) + '\n')
    with (out / 'build.log').open('w') as log:
        result = subprocess.run(['docker', 'build', '--network=none', '--iidfile', str(out / 'image-id.txt'),
                                 '-t', 'ai4de-reanalysis-deseq1:001', str(ctx)], stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError('DESeq diagnostic image build failed; inspect ' + str(out / 'build.log'))
    image = (out / 'image-id.txt').read_text().strip()
    probe = '''.libPaths(c("/opt/historical/DESeq-1.25.0", .libPaths())); library(DESeq)
set.seed(42); x<-matrix(rnbinom(1200,mu=100,size=10),200,6)
d<-newCountDataSet(x,rep(c("a","b"),each=3));d<-estimateSizeFactors(d);d<-estimateDispersions(d)
r<-nbinomTest(d,"a","b");stopifnot(nrow(r)==200,all(r$padj>=0&r$padj<=1))
cat("DESeq",as.character(packageVersion("DESeq")),"200-gene negative-binomial test passed\\n")
cat(capture.output(sessionInfo()),sep="\\n")'''
    checked = subprocess.run(['docker', 'run', '--rm', '--network', 'none', image, 'Rscript', '-e', probe],
                             capture_output=True, text=True, check=True)
    receipt = dict(container_image=image, base_image=BASE, sources=sources, probe=checked.stdout,
                   scope='Unmodified DESeq 1.25.0 statistical source and compiled C in R4.5.2 with recorded modern dependencies. This is not the full historical R/OS environment or the authors\' downstream script.',
                   source_patches=[], dockerfile_sha256=hashlib.sha256((ctx / 'Dockerfile').read_bytes()).hexdigest())
    if previous is not None:
        history = out / ('previous-runtime-' + hashlib.sha256((out/'runtime.json').read_bytes()).hexdigest()[:16] + '.json')
        history.write_bytes((out/'runtime.json').read_bytes())
        receipt['previous_runtime_receipt'] = str(history.relative_to(ROOT))
    (out / 'runtime.json').write_text(json.dumps(receipt, indent=2) + '\n')
    (ROOT / 'registry/reanalysis-environments/reanalysis-deseq1-001.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(image)


if __name__ == '__main__':
    main()
