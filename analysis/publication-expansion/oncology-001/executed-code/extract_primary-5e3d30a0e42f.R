# Reviewer-only extraction controls; the saved primary fit is never refit or changed.
suppressPackageStartupMessages(library(DESeq2))
s<-jsonlite::fromJSON('/input/spec.json');obj<-readRDS('/input/primary_fit.rds');dds<-obj$dds
export<-function(r,n)write.table(data.frame(feature_id=rownames(r),baseMean=r$baseMean,
 log2_fold_change=r$log2FoldChange,lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj),
 paste0('/work/',n,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
contrast<-c('condition',s$condition_b,s$condition_a)
export(results(dds,contrast=contrast,alpha=.05,cooksCutoff=FALSE,independentFiltering=TRUE,pAdjustMethod='BH'),
       'primary_no_cooks_alpha0.05')
export(results(dds,contrast=contrast,alpha=.05,cooksCutoff=TRUE,independentFiltering=FALSE,pAdjustMethod='BH'),
       'primary_no_independent_filter_alpha0.05')
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
