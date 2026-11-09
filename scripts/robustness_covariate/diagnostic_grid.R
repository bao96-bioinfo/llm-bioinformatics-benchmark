#!/usr/bin/env Rscript
# Investigator-only controlled calculations. Never replaces an agent output.
suppressPackageStartupMessages({library(DESeq2);library(jsonlite)})
args <- commandArgs(trailingOnly=TRUE)
stopifnot(length(args)==2L, as.character(packageVersion('DESeq2'))=='1.50.2')
filter_name <- args[[1]]; orientation <- args[[2]]
stopifnot(orientation %in% c('forward','reverse'))
counts_df <- read.delim('/input/counts.tsv',check.names=FALSE)
samples <- read.delim('/input/samples.tsv',stringsAsFactors=FALSE)
stopifnot(!anyDuplicated(counts_df$feature_id),nrow(counts_df)==55450L,nrow(samples)==8L)
counts <- as.matrix(counts_df[,samples$sample_id]);rownames(counts)<-counts_df$feature_id
stopifnot(all(is.finite(counts)),all(counts>=0),all(counts==floor(counts)))
storage.mode(counts)<-'integer'
rownames(samples)<-samples$sample_id
samples$pair<-factor(samples$pair)
levels_condition <- if(orientation=='forward') c('selp_low','selp_high') else c('selp_high','selp_low')
samples$condition<-factor(samples$condition,levels=levels_condition)
keep<-switch(filter_name,
  all=rep(TRUE,nrow(counts)),
  nonzero=rowSums(counts)>0,
  total10=rowSums(counts)>=10,
  count10_min2=rowSums(counts>=10)>=2,
  count10_min3=rowSums(counts>=10)>=3,
  count10_min4=rowSums(counts>=10)>=4,
  stop('Unknown initial filter'))
if(filter_name=='count10_min4')stopifnot(sum(keep)==15627L)
model<-model.matrix(~pair+condition,samples)
stopifnot(qr(model)$rank==5L,nrow(model)-qr(model)$rank==3L)
dds<-DESeqDataSetFromMatrix(counts[keep,,drop=FALSE],samples,~pair+condition)
warnings<-character()
dds<-withCallingHandlers(DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,
  minReplicatesForReplace=7L,parallel=FALSE,quiet=TRUE),warning=function(w){warnings<<-c(warnings,conditionMessage(w));invokeRestart('muffleWarning')})
saveRDS(dds,'/work/dds.rds')
write.table(data.frame(feature_id=rownames(counts),retained=keep),'/work/initial_filter.tsv',sep='\t',quote=FALSE,row.names=FALSE)
write.table(data.frame(sample_id=rownames(model),model,check.names=FALSE),'/work/design_matrix.tsv',sep='\t',quote=FALSE,row.names=FALSE)
write.table(data.frame(sample_id=colnames(dds),size_factor=sizeFactors(dds)),'/work/size_factors.tsv',sep='\t',quote=FALSE,row.names=FALSE)
records<-list()
for(alpha in c(.05,.1))for(independent in c(TRUE,FALSE)){
  suffix<-paste0('alpha',if(alpha==.05)'005' else '010','_if_',tolower(as.character(independent)))
  r<-results(dds,contrast=c('condition',levels_condition[[2]],levels_condition[[1]]),alpha=alpha,
             independentFiltering=independent,cooksCutoff=TRUE,pAdjustMethod='BH',parallel=FALSE)
  out<-data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,
                  lfc_se=r$lfcSE,statistic=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj)
  write.table(out,paste0('/work/',suffix,'_requested.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
  if(orientation=='reverse'){out$log2_fold_change <- -out$log2_fold_change;out$statistic <- -out$statistic}
  write.table(out,paste0('/work/',suffix,'_aligned.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
  eligible<-!is.na(out$adjusted_p_value)&out$adjusted_p_value<.05&abs(out$log2_fold_change)>=1
  metadata_result<-metadata(r)
  records[[suffix]]<-list(alpha=alpha,independentFiltering=independent,
    requested_contrast=c('condition',levels_condition[[2]],levels_condition[[1]]),aligned_positive='selp_high',
    n_rows=nrow(out),n_effect_finite=sum(is.finite(out$log2_fold_change)),n_raw_p_finite=sum(is.finite(out$p_value)),
    n_raw_p_missing=sum(is.na(out$p_value)),n_adjusted_p_finite=sum(is.finite(out$adjusted_p_value)),
    n_adjusted_p_missing=sum(is.na(out$adjusted_p_value)),BH_family=sum(is.finite(out$adjusted_p_value)),
    filterTheta=unname(metadata_result$filterTheta),filterThreshold=unname(metadata_result$filterThreshold),
    n_up=sum(eligible&out$log2_fold_change>0,na.rm=TRUE),n_down=sum(eligible&out$log2_fold_change<0,na.rm=TRUE))
}
trend<-dispersionFunction(dds)
summary<-list(role='independent-review controlled calculation, not a new evaluated agent success',
  initial_filter=filter_name,orientation=orientation,n_initial=sum(keep),design='~ pair + condition',
  rank=qr(model)$rank,residual_df=nrow(model)-qr(model)$rank,independent_units=length(unique(samples$pair)),
  size_factors=as.list(setNames(sizeFactors(dds),colnames(dds))),actual_dispersion_fit=attr(trend,'fitType'),
  dispersion_coefficients=as.list(attr(trend,'coefficients')),warnings=unique(warnings),results=records,
  DESeq2=as.character(packageVersion('DESeq2')),R=as.character(getRversion()))
write_json(summary,'/work/summary.json',auto_unbox=TRUE,pretty=TRUE,null='null',na='null',digits=NA)
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
cat(toJSON(list(filter=filter_name,orientation=orientation,n_initial=sum(keep)),auto_unbox=TRUE),'\n')
