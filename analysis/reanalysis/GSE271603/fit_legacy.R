# Reconstructed limma-trend on the same six matched mouse pairs.
if(dir.exists('/opt/historical/edgeR-3.34.0')) .libPaths(c('/opt/historical/edgeR-3.34.0','/opt/historical/limma-3.50.3',.libPaths()))
suppressPackageStartupMessages(library(edgeR));suppressPackageStartupMessages(library(limma))
s<-read.delim('/input/samples.tsv',check.names=FALSE);rownames(s)<-s$sample_id
x<-read.delim('/input/counts.tsv',check.names=FALSE);m<-as.matrix(x[,s$sample_id]);rownames(m)<-x$feature_id;storage.mode(m)<-'integer'
s$condition<-factor(s$condition,levels=c('LYVE-1-positive','LYVE-1-negative'));s$pair<-factor(s$pair)
genes<-!grepl('^__',rownames(m));benchmark<-rowSums(m>=10)>=6 & genes
# Filter precedes TMM in the paper's written methods. Remove assignment counters first.
gene_dge<-DGEList(m[genes,,drop=FALSE]);keep_ids<-rownames(gene_dge)[rowSums(cpm(gene_dge)>=1)>=1]
paper<-rownames(m) %in% keep_ids
fit_one<-function(id,k,paired=TRUE,prior=1){
 d<-calcNormFactors(DGEList(m[k,,drop=FALSE]),method='TMM')
 logcpm<-cpm(d,log=TRUE,prior.count=prior)
 design<-model.matrix(if(paired)~pair+condition else ~condition,s)
 fit<-eBayes(lmFit(logcpm,design),trend=TRUE)
 r<-topTable(fit,coef=ncol(design),n=Inf,sort.by='none',adjust.method='BH')
 o<-data.frame(feature_id=rownames(r),log2_fold_change=r$logFC,p_value=r$P.Value,adjusted_p_value=r$adj.P.Val,AveExpr=r$AveExpr,t=r$t)
 write.table(o,paste0('/output/legacy_',id,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
 write.table(data.frame(sample_id=colnames(d),library_size=d$samples$lib.size,normalization_factor=d$samples$norm.factors),paste0('/output/legacy_',id,'_normalization.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
 cat(id,nrow(o),'Ccl5',o$log2_fold_change[o$feature_id=='ENSMUSG00000035042'],o$adjusted_p_value[o$feature_id=='ENSMUSG00000035042'],'\n')
}
fit_one('paired_limma_paper_filter',paper)
fit_one('paired_limma_benchmark_filter',benchmark)
fit_one('unpaired_limma_paper_filter',paper,FALSE)
fit_one('paired_limma_paper_filter_prior2',paper,TRUE,2)
capture.output(sessionInfo(),file='/output/session-info-legacy.txt')
