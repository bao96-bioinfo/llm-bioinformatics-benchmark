suppressPackageStartupMessages(library(DESeq2));stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
root<-'/work';dat<-file.path(root,'data/manuscript_reanalysis/GSE194273');out<-file.path(root,'results/manuscript_reanalysis/GSE194273')
s<-read.delim(file.path(dat,'samples.tsv'));rownames(s)<-s$sample_id;s$condition<-factor(s$condition,levels=c('selp_low','selp_high'));s$pair<-factor(s$pair)
for(fam in c('published_family','reference_family'))for(paired in c(TRUE,FALSE)){
 id<-paste0('DESeq2_',fam,if(paired)'_paired' else '_unpaired');target<-file.path(out,id);dir.create(target,recursive=TRUE,showWarnings=FALSE)
 m<-as.matrix(read.delim(file.path(dat,paste0(fam,'_counts.tsv')),row.names=1,check.names=FALSE));design<-if(paired)~pair+condition else ~condition
 d<-DESeqDataSetFromMatrix(m,s,design);d<-DESeq(d,quiet=TRUE,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7)
 emit<-function(r,name)write.table(data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,lfc_se=r$lfcSE,statistic=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj),file.path(target,name),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
 emit(results(d,contrast=c('condition','selp_high','selp_low'),alpha=.05),'results.tsv');emit(results(d,contrast=c('condition','selp_high','selp_low'),alpha=.05,independentFiltering=FALSE,cooksCutoff=FALSE),'results_no_filter.tsv')
 write.table(data.frame(sample_id=colnames(d),size_factor=sizeFactors(d)),file.path(target,'normalization.tsv'),sep='\t',quote=FALSE,row.names=FALSE);capture.output(sessionInfo(),file=file.path(target,'sessionInfo.txt'));cat('FINISHED',id,nrow(d),'\n')
}
