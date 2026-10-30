# Reconstructed reported QLF analysis. Time and filter alternatives are explicit.
if(dir.exists('/opt/historical/edgeR-3.28.1')) .libPaths(c('/opt/historical/edgeR-3.28.1','/opt/historical/limma-3.50.3',.libPaths()))
suppressPackageStartupMessages(library(edgeR))
suppressPackageStartupMessages(library(DESeq2))
s<-read.delim('/input/samples.tsv',check.names=FALSE);rownames(s)<-s$sample_id
x<-read.delim('/input/counts.tsv',check.names=FALSE);m<-as.matrix(x[,s$sample_id]);rownames(m)<-x$feature_id;storage.mode(m)<-'integer'
s$condition<-factor(s$condition,levels=c('naive','CIA'));s$zeitgeber_time<-factor(s$zeitgeber_time)
keep<-rowSums(m>=10)>=30
write_res<-function(id,r){write.table(r,paste0('/output/',id,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA');cat(id,nrow(r),'Cldn4',r$log2_fold_change[r$feature_id=='12740'],r$adjusted_p_value[r$feature_id=='12740'],'\n')}
edge_fit<-function(id,k,time=TRUE,robust=FALSE){
 design<-model.matrix(if(time)~zeitgeber_time+condition else ~condition,s)
 d<-DGEList(m[k,,drop=FALSE]);d<-calcNormFactors(d,method='TMM');d<-estimateDisp(d,design,robust=robust)
 qargs<-list(y=d,design=design,robust=robust)
 if(packageVersion('edgeR')>='4.0.0')qargs$legacy<-TRUE
 fit<-do.call(glmQLFit,qargs);r<-topTags(glmQLFTest(fit,coef=ncol(design)),n=Inf,sort.by='none')$table
 write_res(id,data.frame(feature_id=rownames(r),log2_fold_change=r$logFC,p_value=r$PValue,adjusted_p_value=r$FDR,logCPM=r$logCPM,F=r$F))
 write.table(data.frame(sample_id=colnames(d),library_size=d$samples$lib.size,normalization_factor=d$samples$norm.factors),paste0('/output/',id,'_normalization.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
}
edge_fit('edgeR_blocked_benchmark_family',keep)
edge_fit('edgeR_unblocked_benchmark_family',keep,FALSE)
pooled_filter<-filterByExpr(DGEList(m),group=s$condition)
edge_fit('edgeR_blocked_filterByExpr',pooled_filter)
edge_fit('edgeR_unblocked_filterByExpr',pooled_filter,FALSE)
edge_fit('edgeR_blocked_benchmark_robust',keep,TRUE,TRUE)
for(time in c(TRUE,FALSE)){
 d<-DESeqDataSetFromMatrix(m[keep,,drop=FALSE],s,if(time)~zeitgeber_time+condition else ~condition)
 d<-DESeq(d,fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7,quiet=TRUE)
 r<-results(d,contrast=c('condition','CIA','naive'),alpha=.05)
 write_res(if(time)'DESeq2_blocked_benchmark_family' else 'DESeq2_unblocked_benchmark_family',data.frame(feature_id=rownames(r),log2_fold_change=r$log2FoldChange,p_value=r$pvalue,adjusted_p_value=r$padj,baseMean=r$baseMean,lfcSE=r$lfcSE))
}
capture.output(sessionInfo(),file='/output/session-info.txt')
