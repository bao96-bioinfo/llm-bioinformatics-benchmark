# Investigator-only controls. This script never changes evaluated agent artifacts.
suppressPackageStartupMessages({library(DESeq2); library(jsonlite)})
args <- commandArgs(trailingOnly=TRUE)
study <- args[1]
family <- args[2]
model <- args[3]
stopifnot(as.character(packageVersion('DESeq2')) == '1.50.2')
s <- read.delim('/input/samples.tsv', check.names=FALSE, na.strings='NA')
x <- read.delim('/input/counts.tsv', check.names=FALSE, row.names=1)
cmp <- fromJSON('/input/comparison.json')
m <- as.matrix(x[,s$sample_id,drop=FALSE]); storage.mode(m) <- 'integer'
rownames(s) <- s$sample_id
s$condition <- factor(s$condition)
if(model!='baseline_alphabetic')s$condition <- relevel(s$condition, cmp$condition_a)
if ('pair' %in% names(s)) s$pair <- factor(s$pair)
minimum <- min(table(as.character(s$condition)[s$condition %in% c(cmp$condition_a,cmp$condition_b)]))
keep <- switch(family,
  recipe=rowSums(m >= 10) >= minimum,
  sum20=rowSums(m)>20,
  nonzero=rowSums(m)>0,
  none=rep(TRUE,nrow(m)),
  publication=rownames(m) %in% read.delim('/publication.tsv')$feature_id,
  stop('Unknown feature family'))
formula <- switch(model,
  baseline=if(study=='GSE194273') ~pair+condition else ~condition,
  baseline_alphabetic=if(study=='GSE194273') ~pair+condition else ~condition,
  unpaired=~condition,
  interaction=~oxygen*surgery,
  additive=~oxygen+surgery,
  stop('Unknown model'))
if(model %in% c('interaction','additive')) {
  s$oxygen <- relevel(factor(s$oxygen),'Normoxia')
  s$surgery <- relevel(factor(s$surgery),'Sham')
}
X <- model.matrix(formula,s)
stopifnot(qr(X)$rank == ncol(X), nrow(X)>ncol(X), all(colnames(m)==rownames(s)))
dds <- DESeqDataSetFromMatrix(m[keep,,drop=FALSE],s,formula)
dds <- DESeq(dds,sfType='ratio',fitType='parametric',test='Wald',betaPrior=FALSE,minReplicatesForReplace=7,parallel=FALSE)
contrast <- c('condition',cmp$condition_b,cmp$condition_a)
if(model=='interaction') contrast <- list(c('oxygen_Hypoxia_vs_Normoxia','oxygenHypoxia.surgeryTAC'))
if(model=='additive') contrast <- c('oxygen','Hypoxia','Normoxia')
r <- results(dds,contrast=contrast,alpha=.05,independentFiltering=TRUE,pAdjustMethod='BH')
r1 <- results(dds,contrast=contrast,alpha=.1,independentFiltering=TRUE,pAdjustMethod='BH')
rt <- results(dds,contrast=contrast,alpha=.05,independentFiltering=TRUE,pAdjustMethod='BH',cooksCutoff=TRUE)
rf <- results(dds,contrast=contrast,alpha=.05,independentFiltering=TRUE,pAdjustMethod='BH',cooksCutoff=FALSE)
rn <- results(dds,contrast=contrast,alpha=.05,independentFiltering=FALSE,pAdjustMethod='BH')
tab <- data.frame(feature_id=rownames(r),baseMean=r$baseMean,log2_fold_change=r$log2FoldChange,lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj,dispersion=dispersions(dds),p_value_cooks_true=rt$pvalue,padj_cooks_true=rt$padj,p_value_cooks_false=rf$pvalue,padj_cooks_false=rf$padj,padj_alpha01=r1$padj,padj_no_independent_filter=rn$padj)
write.table(tab,'/output/results.tsv',sep='\t',quote=FALSE,row.names=FALSE,na='NA')
write.table(data.frame(sample_id=rownames(s),X,check.names=FALSE),'/output/design.tsv',sep='\t',quote=FALSE,row.names=FALSE)
write.table(data.frame(sample_id=colnames(dds),size_factor=sizeFactors(dds)),'/output/size-factors.tsv',sep='\t',quote=FALSE,row.names=FALSE)
saveRDS(list(dds=dds,result=r),'/output/fit.rds')
writeLines(capture.output(sessionInfo()),'/output/session-info.txt')
writeLines(deparse(DESeq2::results),'/output/results-function.R')
summary <- list(study=study,family=family,model=model,design=deparse(formula),contrast=contrast,condition_reference=levels(s$condition)[1],n_input=nrow(m),n_fitted=nrow(dds),n_samples=ncol(dds),rank=qr(X)$rank,residual_df=nrow(X)-qr(X)$rank,default_cooks_cutoff=qf(.99,ncol(X),nrow(X)-ncol(X)),n_p=sum(!is.na(r$pvalue)),n_q=sum(!is.na(r$padj)),n_q_alpha01=sum(!is.na(r1$padj)),n_p_cooks_true=sum(!is.na(rt$pvalue)),n_p_cooks_false=sum(!is.na(rf$pvalue)),filter_threshold=metadata(r)$filterThreshold,filter_theta=metadata(r)$filterTheta,filter_threshold_alpha01=metadata(r1)$filterThreshold,filter_theta_alpha01=metadata(r1)$filterTheta,n_up=sum(r$padj<.05 & r$log2FoldChange>=1,na.rm=TRUE),n_down=sum(r$padj<.05 & r$log2FoldChange<= -1,na.rm=TRUE),actual_fit_type=attr(dispersionFunction(dds),'fitType'),results_names=resultsNames(dds),analysis_role='investigator-only controlled calculation, publication-informed family controls are not blind-agent successes')
status <- readLines('/proc/self/status')
summary$VmHWM <- grep('^VmHWM:',status,value=TRUE)
summary$VmRSS <- grep('^VmRSS:',status,value=TRUE)
write_json(summary,'/output/summary.json',pretty=TRUE,auto_unbox=TRUE,digits=17)
print(summary)
