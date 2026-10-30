suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
s<-read.delim('/input/samples.tsv',check.names=FALSE);rownames(s)<-s$sample_id
x<-read.delim('/input/counts.tsv',check.names=FALSE);mat<-as.matrix(x[,s$sample_id]);rownames(mat)<-x$feature_id;storage.mode(mat)<-'integer'
s$condition<-factor(s$condition,levels=c('EtOH','EPA100'));s$donor<-factor(s$donor);s$batch<-factor(s$batch)
coding<-rownames(mat) %in% read.delim('/input/protein_coding.tsv')$feature_id
benchmark<-rowSums(mat>=10)>=8
both<-function(t)rowSums(mat[,s$condition=='EtOH']>=t)>=4 & rowSums(mat[,s$condition=='EPA100']>=t)>=4
fit_one<-function(id,keep,design=~donor+batch+condition,sel=rep(TRUE,ncol(mat))) {
  d<-DESeqDataSetFromMatrix(mat[keep,sel,drop=FALSE],droplevels(s[sel,,drop=FALSE]),design)
  d<-DESeq(d,fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7,quiet=TRUE)
  r<-results(d,contrast=c('condition','EPA100','EtOH'),alpha=.05)
  r1<-results(d,contrast=c('condition','EPA100','EtOH'),alpha=.1)
  r0<-results(d,contrast=c('condition','EPA100','EtOH'),alpha=.05,independentFiltering=FALSE)
  out<-data.frame(feature_id=rownames(r),baseMean=r$baseMean,log2_fold_change=r$log2FoldChange,lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj,padj_alpha01=r1$padj,padj_without_independent_filter=r0$padj,dispersion=dispersions(d))
  write.table(out,paste0('/output/',id,'.tsv'),sep='\t',row.names=FALSE,quote=FALSE,na='NA')
  write.table(data.frame(sample_id=colnames(d),size_factor=sizeFactors(d)),paste0('/output/',id,'_size_factors.tsv'),sep='\t',row.names=FALSE,quote=FALSE)
  cat(id,ncol(d),nrow(d),'CPT1A',out$log2_fold_change[out$feature_id=='ENSG00000110090'],out$adjusted_p_value[out$feature_id=='ENSG00000110090'],'\n')
}
fit_one('benchmark_as_staged',benchmark)
fit_one('benchmark_genes',benchmark & !grepl('^__',rownames(mat)))
fit_one('coding_benchmark_filter',coding & benchmark)
fit_one('coding_count1_pooled',coding & rowSums(mat>=1)>=8)
fit_one('coding_count1_both',coding & both(1))
fit_one('coding_count2_both',coding & both(2))
fit_one('coding_count2_both_donor_only',coding & both(2),~donor+condition)
fit_one('coding_count2_both_without_donor52',coding & both(2),~donor+condition,s$donor!='Donor 52')
capture.output(sessionInfo(),file='/output/session-info.txt')
