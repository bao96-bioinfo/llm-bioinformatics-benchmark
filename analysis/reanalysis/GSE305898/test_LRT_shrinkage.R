# Test whether published p-values are an omnibus multi-condition test with a pairwise effect.
# This is a prespecified diagnostic after source Wald-identity failure; it is not assumed author code.
suppressPackageStartupMessages(library(DESeq2));root<-'/work';out<-file.path(root,'results/manuscript_reanalysis/GSE305898')
for(id in c('HUVEC15_joint_unpaired','HUVEC15_joint_batch')){
 d<-readRDS(file.path(out,id,'dds.rds'));reduced<-if(grepl('batch',id))~pair else ~1
 l<-nbinomLRT(d,reduced=reduced,quiet=TRUE);res<-results(l,contrast=c('condition','early','late'),alpha=.05,independentFiltering=FALSE)
 emit<-function(r,name)write.table(data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,lfc_se=r$lfcSE,statistic=if('stat'%in%names(r))r$stat else NA_real_,p_value=r$pvalue,adjusted_p_value=r$padj),file.path(out,id,name),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
 emit(res,'results_LRT.tsv')
 for(type in c('normal')){shr<-lfcShrink(d,contrast=c('condition','early','late'),res=res,type=type,quiet=TRUE);emit(shr,paste0('results_LRT_',type,'_shrinkage.tsv'))}
 saveRDS(l,file.path(out,id,'dds_LRT.rds'));cat('FINISHED',id,'LRT\n')
}
