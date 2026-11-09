# Investigator-only result extraction from an unchanged fitted object. No DESeq fit.
suppressPackageStartupMessages({library(DESeq2);library(jsonlite)})
find_dds<-function(x){if(inherits(x,'DESeqDataSet'))return(x);if(is.list(x))for(y in x){z<-find_dds(y);if(!is.null(z))return(z)};NULL}
dds<-find_dds(readRDS('/cases/A175/work/primary_fit.rds'))
stopifnot(nrow(dds)==24421,ncol(dds)==9)
without_zero<-dds[rowSums(counts(dds))>0,]
res<-results(without_zero,contrast=c('condition','30weeks','10weeks'),alpha=.05,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
tab<-data.frame(feature_id=rownames(res),log2_fold_change=res$log2FoldChange,p_value=res$pvalue,adjusted_p_value=res$padj)
write.table(tab,'/output/results.tsv',sep='\t',quote=FALSE,row.names=FALSE,na='NA')
target<-read.delim('/cases/A046/work/primary_results.tsv')
target<-target[match(tab$feature_id,target$feature_id),]
check<-function(x,y){ok<-is.finite(x)&is.finite(y);list(n=sum(ok),exact_matches=sum(x[ok]==y[ok]),missingness_mismatches=sum(is.na(x)!=is.na(y)),max_absolute_error=max(abs(x[ok]-y[ok])))}
checks<-setNames(lapply(names(tab)[-1],function(f)check(tab[[f]],target[[f]])),names(tab)[-1])
write_json(list(role='Investigator-only same-fit extraction; no refit and no blind output modified',source_case='A175',target_case='A046',n_source_rows=nrow(dds),n_after_excluding_all_zero=nrow(without_zero),alpha=metadata(res)$alpha,filterThreshold=metadata(res)$filterThreshold,filterTheta=metadata(res)$filterTheta,comparison_to_frozen_A046=checks,VmHWM=grep('^VmHWM:',readLines('/proc/self/status'),value=TRUE)),'/output/summary.json',auto_unbox=TRUE,pretty=TRUE,digits=17)
writeLines(capture.output(sessionInfo()),'/output/session-info.txt')
