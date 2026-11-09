# Investigator-only extraction from unchanged fitted objects. No model refit.
suppressPackageStartupMessages({library(DESeq2);library(jsonlite)})
find_dds<-function(x){if(inherits(x,'DESeqDataSet'))return(x);if(is.list(x))for(y in x){z<-find_dds(y);if(!is.null(z))return(z)};NULL}
dds<-find_dds(readRDS('/cases/A085/work/primary_fit.rds'))
stopifnot(nrow(dds)==40840,ncol(dds)==24)
factor_result<-results(dds,contrast=c('condition','Hypoxia_TAC','Normoxia_TAC'),alpha=.05)
name_result<-results(dds,name='condition_Hypoxia_TAC_vs_Normoxia_TAC',alpha=.05)
list_result<-results(dds,contrast=list('condition_Hypoxia_TAC_vs_Normoxia_TAC'),alpha=.05)
for(kind in c('factor','name','list')){
  res<-get(paste0(kind,'_result'))
  tab<-data.frame(feature_id=rownames(res),log2_fold_change=res$log2FoldChange,p_value=res$pvalue,adjusted_p_value=res$padj)
  write.table(tab,file.path('/output',paste0(kind,'-results.tsv')),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
}
zero_TAC<-rowSums(counts(dds)[,dds$condition%in%c('Hypoxia_TAC','Normoxia_TAC'),drop=FALSE])==0
nonzero_elsewhere<-rowSums(counts(dds))>0
idx<-zero_TAC&nonzero_elsewhere
check<-function(x,y){ok<-is.finite(x)&is.finite(y);list(n=sum(ok),exact_matches=sum(x[ok]==y[ok]),missingness_mismatches=sum(is.na(x)!=is.na(y)),max_absolute_error=if(any(ok))max(abs(x[ok]-y[ok])) else NULL)}
contrast_check<-function(a,b,mask=rep(TRUE,nrow(dds)))setNames(lapply(c('log2FoldChange','pvalue','padj'),function(f)check(a[[f]][mask],b[[f]][mask])),c('log2FoldChange','pvalue','padj'))
write_json(list(role='Investigator-only same-fit result extraction; no refit and no primary output changed',source_case='A085',n_zero_TAC=sum(zero_TAC),n_zero_TAC_nonzero_elsewhere=sum(idx),factor_zero_effect_count=sum(factor_result$log2FoldChange[idx]==0),factor_p_one_count=sum(factor_result$pvalue[idx]==1),factor_vs_name=contrast_check(factor_result,name_result),factor_vs_name_outside_zero_TAC=contrast_check(factor_result,name_result,!zero_TAC),factor_vs_list=contrast_check(factor_result,list_result),name_vs_list=contrast_check(name_result,list_result),VmHWM=grep('^VmHWM:',readLines('/proc/self/status'),value=TRUE)),'/output/summary.json',auto_unbox=TRUE,pretty=TRUE,digits=17)
writeLines(deparse(DESeq2:::cleanContrast),'/output/DESeq2-cleanContrast.R')
writeLines(deparse(DESeq2::results),'/output/DESeq2-results.R')
writeLines(capture.output(sessionInfo()),'/output/session-info.txt')
