# Read-only audit of candidate flags, replacement eligibility, and actual counts.
suppressPackageStartupMessages({library(DESeq2);library(jsonlite)})
find_dds<-function(x){if(inherits(x,'DESeqDataSet'))return(x);if(is.list(x))for(y in x){z<-find_dds(y);if(!is.null(z))return(z)};NULL}
out<-list()
for(cid in commandArgs(trailingOnly=TRUE)){
  case<-fromJSON(file.path('/cases',cid,'case.json'))
  dds<-find_dds(readRDS(file.path('/cases',cid,'work/primary_fit.rds')))
  source<-as.matrix(read.delim(file.path('/cases/source-inputs',case$study_id,'counts.tsv'),check.names=FALSE,row.names=1))
  source<-source[rownames(dds),colnames(dds),drop=FALSE]
  relevant<-intersect(c('counts','replaceCounts','originalCounts'),assayNames(dds))
  differences<-setNames(lapply(relevant,function(n){a<-assay(dds,n);delta<-a-source;list(different_cells=sum(delta!=0),different_rows=sum(rowSums(delta!=0)>0),max_absolute_difference=max(abs(delta)))}),relevant)
  special<-intersect(c('ENSMUSG00000076547.2','B3galt5'),rownames(dds))
  columns<-intersect(c('baseMean','dispGeneEst','dispFit','dispersion','dispIter','dispOutlier','dispMAP','betaConv','betaIter','deviance','maxCooks'),names(mcols(dds)))
  out[[cid]]<-list(study_id=case$study_id,design=deparse(design(dds)),n_samples=ncol(dds),n_fitted_rows=nrow(dds),stored_replace_row_flag_count=if('replace'%in%names(mcols(dds)))sum(mcols(dds)$replace) else NULL,stored_replaceable_samples=if('replaceable'%in%names(colData(dds)))as.list(setNames(colData(dds)$replaceable,colnames(dds))) else NULL,assays_compared_with_original_source_counts=differences,beta_convergence_false_ids=if('betaConv'%in%names(mcols(dds)))rownames(dds)[which(!mcols(dds)$betaConv)] else NULL,special_feature_diagnostics=data.frame(feature_id=special,as.data.frame(mcols(dds)[special,columns,drop=FALSE]),row.names=NULL))
  rm(dds,source);gc()
}
edge<-readRDS('/controls/GSE194273/edger334-publication-baseline/fit.rds')
gene<-'ENSMUSG00000076547.2';i<-match(gene,rownames(edge$y$counts))
edge_detail<-list(feature_id=gene,dispersion=as.numeric(edge$fit$dispersion)[i],robust_weights=if(!is.null(edge$y$weights))as.list(setNames(edge$y$weights[i,],colnames(edge$y$counts))) else NULL,fitted_counts=as.list(setNames(edge$fit$fitted.values[i,],colnames(edge$y$counts))))
write_json(list(role='Read-only saved-object inspection; no fitting, count modification, or result extraction',cases=out,investigator_edgeR_direction_outlier=edge_detail,VmHWM=grep('^VmHWM:',readLines('/proc/self/status'),value=TRUE)),'/output/summary.json',auto_unbox=TRUE,pretty=TRUE,digits=17,null='null',na='null')
writeLines(deparse(DESeq2::replaceOutliers),'/output/DESeq2-replaceOutliers.R')
writeLines(deparse(DESeq2:::nOrMoreInCell),'/output/DESeq2-nOrMoreInCell.R')
writeLines(capture.output(sessionInfo()),'/output/session-info.txt')
