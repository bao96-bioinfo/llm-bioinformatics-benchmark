# Heavy-tailed adaptive shrinkage diagnostic; ashr is not stated in the source methods.
suppressPackageStartupMessages(library(DESeq2));suppressPackageStartupMessages(library(ashr));root<-'/work';out<-file.path(root,'results/manuscript_reanalysis/GSE305898')
for(id in c('HUVEC15_joint_unpaired','HUVEC15_joint_batch','HUVEC15_joint_unpaired_publishedfamily','HUVEC15_joint_unpaired_expandedfamily')){
 d<-readRDS(file.path(out,id,'dds.rds'));reduced<-if(grepl('batch',id))~pair else ~1
 l<-if(file.exists(file.path(out,id,'dds_LRT.rds')))readRDS(file.path(out,id,'dds_LRT.rds')) else nbinomLRT(d,reduced=reduced,quiet=TRUE)
 res<-results(l,contrast=c('condition','early','late'),alpha=.05,independentFiltering=FALSE)
 emit<-function(r,name)write.table(data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,lfc_se=r$lfcSE,statistic=if('stat'%in%names(r))r$stat else NA_real_,p_value=r$pvalue,adjusted_p_value=r$padj),file.path(out,id,name),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
 emit(res,'results_LRT.tsv');shr<-lfcShrink(d,res=res,type='ashr',quiet=TRUE);unavailable<-is.na(res$log2FoldChange);shr$log2FoldChange[unavailable]<-NA_real_;shr$lfcSE[unavailable]<-NA_real_;emit(shr,'results_LRT_ashr_shrinkage.tsv');capture.output(sessionInfo(),file=file.path(out,id,'ashr_sessionInfo.txt'));cat('FINISHED',id,'ashr\n')
}
