# Post hoc reconstruction, not author code. Explicit contrast and factorial cohorts.
suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
samples <- read.delim('/input/samples_all.tsv',check.names=FALSE)
x <- read.delim('/input/counts_all.tsv',check.names=FALSE)
rownames(samples)<-samples$sample_id
mat<-as.matrix(x[,samples$sample_id]);rownames(mat)<-x$feature_id;storage.mode(mat)<-'integer'
samples$condition<-factor(samples$condition)
ep<-samples$condition %in% c('Normoxia_TAC','Hypoxia_TAC')
benchmark<-rowSums(mat[,ep]>=10)>=6
published<-rownames(mat) %in% read.delim('/input/published_family.tsv')$feature_id
stopifnot(all(published==(rowSums(mat)>20)),sum(published)==19864)
fit_one<-function(id,sel,keep,sf=NULL) {
  s<-droplevels(samples[sel,,drop=FALSE]);d<-DESeqDataSetFromMatrix(mat[keep,sel,drop=FALSE],s,~condition)
  if(!is.null(sf))sizeFactors(d)<-sf[colnames(d)]
  d<-DESeq(d,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7,quiet=TRUE)
  r<-results(d,contrast=c('condition','Hypoxia_TAC','Normoxia_TAC'),alpha=.05)
  r1<-results(d,contrast=c('condition','Hypoxia_TAC','Normoxia_TAC'),alpha=.1)
  r0<-results(d,contrast=c('condition','Hypoxia_TAC','Normoxia_TAC'),alpha=.05,independentFiltering=FALSE)
  out<-data.frame(feature_id=rownames(r),baseMean=r$baseMean,log2_fold_change=r$log2FoldChange,lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj,padj_alpha01=r1$padj,padj_without_independent_filter=r0$padj,dispersion=dispersions(d))
  write.table(out,paste0('/output/',id,'.tsv'),sep='\t',row.names=FALSE,quote=FALSE,na='NA')
  write.table(data.frame(sample_id=colnames(d),size_factor=sizeFactors(d)),paste0('/output/',id,'_size_factors.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
  cat(id,ncol(d),nrow(d),'Myh6',out$log2_fold_change[out$feature_id=='Myh6'],out$adjusted_p_value[out$feature_id=='Myh6'],'\n')
  d
}
d<-fit_one('twelve_benchmark_family',ep,benchmark)
d<-fit_one('twentyfour_benchmark_family',rep(TRUE,ncol(mat)),benchmark)
d<-fit_one('twelve_published_family',ep,published)
dall<-fit_one('twentyfour_published_family',rep(TRUE,ncol(mat)),published)
d<-fit_one('twelve_published_family_full_sizefactors',ep,published,sizeFactors(dall))
capture.output(sessionInfo(),file='/output/session-info.txt')
