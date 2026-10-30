#!/usr/bin/env Rscript
# Diagnostic reconstructions: no original author DE script was available.
suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
root<-'/work'; dat<-file.path(root,'data/manuscript_reanalysis/GSE240483');out<-file.path(root,'results/manuscript_reanalysis/GSE240483')
meta<-read.delim(file.path(dat,'samples.tsv'),check.names=FALSE);rownames(meta)<-meta$sample_id
raw<-as.matrix(read.delim(file.path(dat,'declared_raw_counts.tsv'),row.names=1,check.names=FALSE));nor<-as.matrix(read.delim(file.path(dat,'declared_norm_counts.tsv'),row.names=1,check.names=FALSE))
write_t<-function(x,p)write.table(x,p,sep='\t',quote=FALSE,row.names=FALSE,na='NA')
for(label in c('raw','norm')){m<-if(label=='raw')raw else nor;d<-DESeqDataSetFromMatrix(m,meta,~1);d<-estimateSizeFactors(d);write_t(data.frame(sample_id=colnames(m),size_factor=sizeFactors(d),library_sum=colSums(m)),file.path(out,paste0(label,'_all18_size_factors.tsv')));write_t(data.frame(feature_id=rownames(m),counts(d,normalized=TRUE),check.names=FALSE),file.path(out,paste0(label,'_all18_deseq_normalized.tsv')))}
runfit<-function(id,m,s,design,filter='mean5',contrast=c('condition','NR','MQ'),fitType='parametric'){
 target<-file.path(out,id);dir.create(target,recursive=TRUE,showWarnings=FALSE)
 if(file.exists(file.path(target,'sessionInfo.txt')))return(invisible(NULL))
 s$condition<-factor(s$condition,levels=c('MQ','NR'));s$time<-factor(s$time,levels=c('ZT10','ZT22')); m<-m[,rownames(s),drop=FALSE]
 keep<-switch(filter,none=rep(TRUE,nrow(m)),sum10=rowSums(m)>=10,fixedreference=rownames(m)%in%read.delim(file.path(root,'data/capability/release-001/cases/GSE240483/specific/_reference/full_results.tsv'))$feature_id,reference=rowSums(m>=10)>=3,mean5=rowMeans(m)>5,all=rowSums(m)>0)
 design<-as.formula(design);stopifnot(qr(model.matrix(design,s))$rank==ncol(model.matrix(design,s)))
 d<-DESeqDataSetFromMatrix(m[keep,,drop=FALSE],s,design);d<-DESeq(d,quiet=TRUE,test='Wald',fitType=fitType,sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7,parallel=FALSE)
 emit<-function(res,name){r<-data.frame(feature_id=rownames(res),base_mean=res$baseMean,log2_fold_change=res$log2FoldChange,lfc_se=res$lfcSE,statistic=res$stat,p_value=res$pvalue,adjusted_p_value=res$padj);write_t(r,file.path(target,name))}
 res<-results(d,contrast=contrast,alpha=.05,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH');emit(res,'results.tsv')
 emit(results(d,contrast=contrast,alpha=.05,independentFiltering=FALSE,cooksCutoff=FALSE,pAdjustMethod='BH'),'results_no_cooks_no_independent_filtering.tsv')
 if(grepl(':',deparse(design),fixed=TRUE)){
 print(resultsNames(d));emit(results(d,name='conditionNR.timeZT22',alpha=.05),'interaction.tsv');emit(results(d,contrast=list(c('condition_NR_vs_MQ','conditionNR.timeZT22')),alpha=.05),'ZT22_treatment.tsv')
 }
 write_t(data.frame(sample_id=rownames(s),s,size_factor=sizeFactors(d),check.names=FALSE),file.path(target,'samples_and_size_factors.tsv'))
 write_t(data.frame(feature_id=rownames(m),retained=keep),file.path(target,'filter.tsv'));write_t(data.frame(feature_id=rownames(d),counts(d,normalized=TRUE),check.names=FALSE),file.path(target,'normalized_counts.tsv'))
 capture.output(list(id=id,design=deparse(design),filter=filter,fitType=attr(dispersionFunction(d),'fitType'),dispersion_fit=attr(dispersionFunction(d),'coefficients'),independent_filter_threshold=metadata(res)$filterThreshold,n=nrow(d),contrast=contrast,resultsNames=resultsNames(d)),file=file.path(target,'parameters.txt'));capture.output(sessionInfo(),file=file.path(target,'sessionInfo.txt'))
 cat('FINISHED',id,nrow(d),'\n')
}
old<-meta[meta$age=='1y',];zt10<-old[old$time=='ZT10',];zt22<-old[old$time=='ZT22',]
runfit('declared_raw_ZT10_reference',raw,zt10,'~condition','reference')
runfit('declared_raw_ZT10_mean5',raw,zt10,'~condition')
runfit('declared_raw_ZT10_allnonzero',raw,zt10,'~condition','all')
runfit('declared_raw_ZT22_mean5',raw,zt22,'~condition')
runfit('declared_raw_both_additive_mean5',raw,old,'~time+condition')
runfit('declared_raw_both_interaction_mean5',raw,old,'~condition+time+condition:time')
runfit('declared_norm_ZT10_mean5_diagnostic',nor,zt10,'~condition')

runfit('declared_norm_ZT10_fixed_reference_family',nor,zt10,'~condition','fixedreference')
runfit('declared_norm_both_additive_fixed_reference_family',nor,old,'~time+condition','fixedreference')
runfit('declared_norm_both_interaction_fixed_reference_family',nor,old,'~condition+time+condition:time','fixedreference')

runfit('declared_norm_ZT10_noprefilter',nor,zt10,'~condition','none')
runfit('declared_norm_ZT10_sum10',nor,zt10,'~condition','sum10')
runfit('declared_norm_ZT10_reference_rule',nor,zt10,'~condition','reference')
