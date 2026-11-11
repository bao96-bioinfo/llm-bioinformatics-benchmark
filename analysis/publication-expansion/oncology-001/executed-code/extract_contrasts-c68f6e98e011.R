# Reviewer-only extraction test for target-zero rows in a preserved controlled fit.
suppressPackageStartupMessages(library(DESeq2))
dds <- readRDS('/input/control_dds.rds')
cn <- resultsNames(dds)
stopifnot(all(c('conditionCTRL','conditionIFNg') %in% cn))
print(cn)
export <- function(r,n) write.table(data.frame(feature_id=rownames(r),baseMean=r$baseMean,
  log2_fold_change=r$log2FoldChange,lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj),
  paste0('/work/',n,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
list_r <- results(dds,contrast=list('conditionCTRL','conditionIFNg'),alpha=.1,
                  independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
v <- rep(0,length(cn));v[cn=='conditionCTRL']<-1;v[cn=='conditionIFNg']<--1
num_r <- results(dds,contrast=v,alpha=.1,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
export(list_r,'cohort20_full_prior_list_alpha0.1')
export(num_r,'cohort20_full_prior_numeric_alpha0.1')
capture.output(DESeq2::results,file='/work/results_function.R.txt')
capture.output(getFromNamespace('cleanContrast','DESeq2'),file='/work/cleanContrast_function.R.txt')
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
