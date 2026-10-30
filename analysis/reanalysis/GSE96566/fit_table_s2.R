# Post hoc statistical controls on deposited chr8 counts, never on workbook means.
.libPaths(c('/opt/historical/DESeq-1.25.0', .libPaths()))
suppressPackageStartupMessages(library(DESeq))
suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq')) == '1.25.0')
out <- '/output/table_s2'
dir.create(out, showWarnings=FALSE)
counts9 <- as.matrix(read.delim('/input/counts_nine.tsv', row.names=1, check.names=FALSE))
meta <- read.delim('/input/samples_nine.tsv', stringsAsFactors=FALSE)
rownames(meta) <- meta$sample
meta$condition <- factor(meta$condition, levels=c('sham_veh','TAC_veh','TAC_JQ1'))
sf <- read.delim('/input/inferred_publication_size_factors.tsv')
paperSF <- setNames(sf$inferred_size_factor, sf$sample)
families <- list(nonzero=rownames(counts9),
                 published=read.delim('/input/published_chr8_family.tsv')$feature_id,
                 benchmark=read.delim('/input/benchmark_family.tsv')$feature_id)
records <- list()
writefit <- function(tab,name,record) {
  write.table(tab,file.path(out,paste0(name,'.tsv')),sep='\t',row.names=FALSE,quote=FALSE,na='NA')
  records[[name]] <<- record
  cat(name,nrow(tab),sum(tab$adjusted_p_value<.05,na.rm=TRUE),'q<.05\n');flush.console()
}
legacy <- function(n,family,sizes='estimated',sharing='maximum',method='pooled') {
  cols <- if(n==6) which(meta$condition!='sham_veh') else seq_len(nrow(meta))
  x <- counts9[families[[family]],cols,drop=FALSE]
  m <- droplevels(meta[cols,,drop=FALSE])
  d <- DESeq::newCountDataSet(x,m$condition)
  if(sizes=='estimated') d <- DESeq::estimateSizeFactors(d) else DESeq::sizeFactors(d) <- unname(paperSF[colnames(x)])
  d <- DESeq::estimateDispersions(d,method=method,sharingMode=sharing,fitType='parametric')
  r <- DESeq::nbinomTest(d,'TAC_veh','TAC_JQ1')
  tab <- data.frame(feature_id=r$id,baseMean=r$baseMean,mean_vehicle=r$baseMeanA,mean_jq1=r$baseMeanB,
                    log2_fold_change=r$log2FoldChange,p_value=r$pval,adjusted_p_value=r$padj,
                    dispersion_vehicle=Biobase::fData(d)[,paste0('disp_',DESeq::dispTable(d)['TAC_veh'])],
                    dispersion_jq1=Biobase::fData(d)[,paste0('disp_',DESeq::dispTable(d)['TAC_JQ1'])])
  name <- paste('DESeq1',n,family,sizes,sharing,method,sep='_')
  writefit(tab,name,list(engine='DESeq1',version='1.25.0',n_samples=n,family=family,n_genes=nrow(x),
                         size_factors=as.list(setNames(DESeq::sizeFactors(d),colnames(x))),sharing=sharing,
                         method=method,dispersion_coefficients=lapply(ls(d@fitInfo),function(k) attr(d@fitInfo[[k]]$dispFunc,'coefficients'))))
}
modern <- function(n,family,sizes='estimated') {
  cols <- if(n==6) which(meta$condition!='sham_veh') else seq_len(nrow(meta))
  x <- counts9[families[[family]],cols,drop=FALSE]
  m <- droplevels(meta[cols,,drop=FALSE]);m$condition<-relevel(m$condition,'TAC_veh')
  d <- DESeq2::DESeqDataSetFromMatrix(x,m,~condition)
  if(sizes!='estimated') DESeq2::sizeFactors(d) <- unname(paperSF[colnames(x)])
  d <- DESeq2::DESeq(d,quiet=TRUE)
  r <- DESeq2::results(d,contrast=c('condition','TAC_JQ1','TAC_veh'),alpha=.05)
  r0 <- DESeq2::results(d,contrast=c('condition','TAC_JQ1','TAC_veh'),alpha=.05,independentFiltering=FALSE,cooksCutoff=FALSE)
  tab <- data.frame(feature_id=rownames(r),baseMean=r$baseMean,lfcSE=r$lfcSE,
                    log2_fold_change=r$log2FoldChange,p_value=r$pvalue,adjusted_p_value=r$padj,
                    q_no_independent_filter=r0$padj,dispersion=DESeq2::dispersions(d))
  name <- paste('DESeq2',n,family,sizes,sep='_')
  writefit(tab,name,list(engine='DESeq2',version=as.character(packageVersion('DESeq2')),n_samples=n,
                         family=family,n_genes=nrow(x),size_factors=as.list(setNames(DESeq2::sizeFactors(d),colnames(x)))))
}
# Changes are explicit: engine, fitting samples, feature family, sample scaling,
# and the historical dispersion sharing rule. The publication SF is inferred.
legacy(6,'benchmark')
legacy(6,'nonzero')
legacy(9,'nonzero')
legacy(9,'nonzero','publication')
legacy(6,'nonzero','publication')
legacy(9,'published','publication')
legacy(9,'nonzero','publication','fit-only')
legacy(9,'nonzero','publication','maximum','per-condition')
legacy(9,'nonzero','publication','fit-only','per-condition')
modern(6,'benchmark')
modern(6,'nonzero','publication')
modern(9,'nonzero','publication')
jsonlite::write_json(records,file.path(out,'fit_records.json'),pretty=TRUE,auto_unbox=TRUE)
writeLines(capture.output(sessionInfo()),file.path(out,'sessionInfo.txt'))
