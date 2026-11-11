# Reviewer extraction control on the already fitted full-count normal-prior model.
suppressPackageStartupMessages(library(DESeq2))
dds<-readRDS('/input/control_dds.rds')
for(a in c(.05,.1)) {
  r<-results(dds,contrast=c('condition','CASTAT5','Empty_Vector'),alpha=a,
              cooksCutoff=FALSE,independentFiltering=TRUE,pAdjustMethod='BH')
  write.table(data.frame(feature_id=rownames(r),baseMean=r$baseMean,log2_fold_change=r$log2FoldChange,
    lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj),
    paste0('/work/full_prior_no_cooks_alpha',a,'.tsv'),sep='\t',row.names=FALSE,quote=FALSE,na='NA')
}
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
