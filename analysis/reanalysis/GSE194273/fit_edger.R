# Controlled changes to the original edgeR analytic procedure.
suppressPackageStartupMessages(library(edgeR));suppressPackageStartupMessages(library(limma))
args<-commandArgs(trailingOnly=TRUE);tag<-if(length(args))args[1] else 'current'
root<-'/work';dat<-file.path(root,'data/manuscript_reanalysis/GSE194273');out<-file.path(root,'results/manuscript_reanalysis/GSE194273')
for(fam in c('published_family','reference_family','all'))for(paired in if(fam=='published_family')c(TRUE,FALSE) else TRUE){
 id<-paste0('edgeR_',tag,'_',fam,if(paired)'_paired' else '_unpaired');target<-file.path(out,id);dir.create(target,recursive=TRUE,showWarnings=FALSE)
 df<-as.matrix(read.delim(file.path(dat,paste0(fam,'_counts.tsv')),row.names=1,check.names=FALSE));express<-c(rep('O_L',4),rep('O_H',4));mouse<-rep(paste0('M',1:4),2);y<-DGEList(df,remove.zeros=TRUE);y$samples$condition<-relevel(as.factor(express),ref='O_H');y<-calcNormFactors(y,lib.size=y$samples$lib.size,method='TMM',p=.75);design<-if(paired)model.matrix(~0+express+mouse) else model.matrix(~0+express)
 y<-estimateGLMTrendedDisp(y,design);y<-estimateGLMTagwiseDisp(y,design,prior.df=10);y<-estimateGLMRobustDisp(y,design,prior.df=10,verbose=TRUE);fit<-glmFit(y,design=design,prior.count=.125);lrt<-glmLRT(fit,contrast=makeContrasts(expressO_H-expressO_L,levels=design));r<-topTags(lrt,adjust.method='BH',n=Inf)$table
 write.table(data.frame(feature_id=rownames(r),log2_fold_change=r$logFC,log_cpm=r$logCPM,statistic=r$LR,p_value=r$PValue,adjusted_p_value=r$FDR),file.path(target,'results.tsv'),sep='\t',quote=FALSE,row.names=FALSE);write.table(y$samples,file.path(target,'normalization.tsv'),sep='\t',quote=FALSE);capture.output(sessionInfo(),file=file.path(target,'sessionInfo.txt'));saveRDS(list(y=y,fit=fit,result=lrt),file.path(target,'fit.rds'));cat('FINISHED',id,nrow(r),'\n')
}
