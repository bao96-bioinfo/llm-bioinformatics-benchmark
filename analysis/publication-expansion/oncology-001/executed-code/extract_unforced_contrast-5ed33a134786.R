# Reviewer diagnostic only: isolate the pinned results() target-zero override.
suppressPackageStartupMessages(library(DESeq2))
dds<-readRDS('/input/control_dds.rds');cn<-resultsNames(dds)
v<-rep(0,length(cn));v[cn=='conditionCTRL']<-1;v[cn=='conditionIFNg']<--1
rr<-results(dds,contrast=v,alpha=.1,cooksCutoff=TRUE,independentFiltering=TRUE,pAdjustMethod='BH')
raw<-getFromNamespace('getContrast','DESeq2')(dds,contrast=v,useT=FALSE,minmu=.5)
target<-colData(dds)$condition %in% c('CTRL','IFNg')
changed<-rowSums(counts(dds)[,target,drop=FALSE])==0 & rowSums(counts(dds))>0
stopifnot(all(rr$log2FoldChange[changed]==0),all(rr$pvalue[changed]==1))
# Keep the same fit, same nonzero target rows, same Cook decisions and BH-family IDs.
rr$log2FoldChange[changed]<-raw$log2FoldChange[changed]
rr$lfcSE[changed]<-raw$lfcSE[changed]
rr$stat[changed]<-raw$stat[changed]
rr$pvalue[changed]<-raw$pvalue[changed]
family<-!is.na(rr$padj);rr$padj[family]<-p.adjust(rr$pvalue[family],method='BH')
write.table(data.frame(feature_id=rownames(rr),baseMean=rr$baseMean,log2_fold_change=rr$log2FoldChange,
 lfcSE=rr$lfcSE,stat=rr$stat,p_value=rr$pvalue,adjusted_p_value=rr$padj),
 '/work/cohort20_full_prior_unforced_alpha0.1.tsv',sep='\t',row.names=FALSE,quote=FALSE,na='NA')
write.table(data.frame(feature_id=rownames(dds),target_all_zero=changed),'/work/target_zero_flags.tsv',
 sep='\t',row.names=FALSE,quote=FALSE)
capture.output(getFromNamespace('getContrast','DESeq2'),file='/work/getContrast_function.R.txt')
jsonlite::write_json(list(changed_rows=sum(changed),changed_rows_in_BH_family=sum(changed&family),
                        scope='Reviewer-only reconstruction of pre-override Wald contrast; not a valid replacement for blind primary'),
 '/work/extraction_summary.json',auto_unbox=TRUE,pretty=TRUE)
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
