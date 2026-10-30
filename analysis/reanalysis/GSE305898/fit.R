#!/usr/bin/env Rscript
# Reconstructed settings, not author code. Alternative cohorts/designs answer distinct questions.
suppressPackageStartupMessages(library(DESeq2));stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
root<-'/work';dat<-file.path(root,'data/manuscript_reanalysis/GSE305898');out<-file.path(root,'results/manuscript_reanalysis/GSE305898')
meta<-read.delim(file.path(dat,'samples.tsv'),check.names=FALSE);rownames(meta)<-meta$sample_id
cts<-as.matrix(read.delim(file.path(dat,'all_counts.tsv'),row.names=1,check.names=FALSE));mp<-read.delim(file.path(dat,'published_earlylate_unique_id_mapping.tsv'),check.names=FALSE)
ref<-read.delim(file.path(root,'data/capability/release-001/cases/GSE305898/specific/_reference/full_results.tsv'))$feature_id
write_t<-function(x,p)write.table(x,p,sep='\t',quote=FALSE,row.names=FALSE,na='NA')
runfit<-function(id,s,design,filter='count10',contrast=c('condition','early_dox','early'),family=NULL){
 target<-file.path(out,id);dir.create(target,recursive=TRUE,showWarnings=FALSE);if(file.exists(file.path(target,'sessionInfo.txt')))return(invisible(NULL));s$condition<-factor(s$condition);s$pair<-factor(s$pair);s$group<-factor(s$group);m<-cts[,rownames(s),drop=FALSE]
 keep<-switch(filter,expanded=rownames(m)%in%na.omit(read.delim(file.path(dat,'published_earlylate_expanded_id_mapping.tsv'))$feature_id),none=rep(TRUE,nrow(m)),sum10=rowSums(m)>=10,count10=rowSums(m>=10)>=min(table(droplevels(s$condition))),all=rowSums(m)>0,published=rownames(m)%in%na.omit(mp$feature_id),reference=rownames(m)%in%ref)
 design<-as.formula(design);stopifnot(qr(model.matrix(design,s))$rank==ncol(model.matrix(design,s)))
 d<-DESeqDataSetFromMatrix(m[keep,,drop=FALSE],s,design);d<-DESeq(d,quiet=TRUE,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7,parallel=FALSE)
 emit<-function(res,name){r<-data.frame(feature_id=rownames(res),base_mean=res$baseMean,log2_fold_change=res$log2FoldChange,lfc_se=res$lfcSE,statistic=res$stat,p_value=res$pvalue,adjusted_p_value=res$padj);write_t(r,file.path(target,name))}
 res<-results(d,contrast=contrast,alpha=.05,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH');emit(res,'results.tsv');emit(results(d,contrast=contrast,alpha=.1),'results_alpha10.tsv');emit(results(d,contrast=contrast,independentFiltering=FALSE,cooksCutoff=FALSE),'results_no_cooks_no_independent_filtering.tsv')
 write_t(data.frame(s,size_factor=sizeFactors(d),check.names=FALSE),file.path(target,'samples_and_size_factors.tsv'));write_t(data.frame(feature_id=rownames(m),retained=keep),file.path(target,'filter.tsv'));write_t(data.frame(feature_id=rownames(d),counts(d,normalized=TRUE),check.names=FALSE),file.path(target,'normalized_counts.tsv'))
 capture.output(list(id=id,design=deparse(design),filter=filter,fitType=attr(dispersionFunction(d),'fitType'),independent_filter_threshold=metadata(res)$filterThreshold,n=nrow(d),contrast=contrast),file=file.path(target,'parameters.txt'));capture.output(sessionInfo(),file=file.path(target,'sessionInfo.txt'))
 saveRDS(d,file.path(target,'dds.rds'));cat('FINISHED',id,nrow(d),'\n')
}
h<-meta[meta$cell_type=='HUVEC',];d3<-h[h$condition%in%c('early','early_dox')&h$pair%in%paste0('replicate_',1:3),];d5<-h[h$condition%in%c('early','early_dox'),];el<-h[h$condition%in%c('early','late'),]
runfit('dox_3pairs_reference',d3,'~pair+condition','reference')
runfit('dox_3pairs_unpaired_fixedfamily',d3,'~condition','reference')
runfit('dox_5controls_unpaired_fixedfamily',d5,'~condition','reference')
runfit('dox_5controls_batch_fixedfamily',d5,'~pair+condition','reference')
runfit('dox_3pairs_allnonzero',d3,'~pair+condition','all')
runfit('earlylate_5pairs_count10',el,'~pair+condition','count10',c('condition','early','late'))
runfit('earlylate_5pairs_allnonzero',el,'~pair+condition','all',c('condition','early','late'))
runfit('earlylate_5unpaired_count10',el,'~condition','count10',c('condition','early','late'))
runfit('earlylate_5pairs_publishedfamily',el,'~pair+condition','published',c('condition','early','late'))
runfit('earlylate_5unpaired_publishedfamily',el,'~condition','published',c('condition','early','late'))
runfit('HUVEC15_joint_unpaired',h,'~condition','all',c('condition','early','late'))
runfit('HUVEC15_joint_batch',h,'~pair+condition','all',c('condition','early','late'))
runfit('all25_joint_groups',meta,'~group','all',c('group','HUVEC_early','HUVEC_late'))
runfit('all25_joint_groups_batch',meta,'~pair+group','all',c('group','HUVEC_early','HUVEC_late'))

runfit('dox_3pairs_noprefilter',d3,'~pair+condition','none')
runfit('dox_3pairs_sum10',d3,'~pair+condition','sum10')
runfit('HUVEC15_joint_unpaired_publishedfamily',h,'~condition','published',c('condition','early','late'))

runfit('HUVEC15_joint_unpaired_expandedfamily',h,'~condition','expanded',c('condition','early','late'))
