suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
cnt=as.matrix(read.delim('/input/all_counts.tsv',row.names=1,check.names=FALSE))
s=read.delim('/input/all_samples.tsv');rownames(s)=s$sample_id
fit=function(id,sel,all_lines=FALSE) {
 ss=s[sel,,drop=FALSE]; cc=cnt[,ss$sample_id,drop=FALSE]
 if(all_lines) {
  ss$group=factor(paste(ss$cell_line,ss$condition,sep='_'))
  stopifnot(nlevels(ss$group)==9, all(table(ss$group)==5))
  design=~group;contrast=c('group','MCF7_elacestrant_E2','MCF7_fulvestrant_E2')
 }else{
  ss$condition=factor(ss$condition);design=~condition;contrast=c('condition','elacestrant_E2','fulvestrant_E2')
 }
 dds=DESeqDataSetFromMatrix(cc,ss,design)
 dds=DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,
           minReplicatesForReplace=7,parallel=FALSE)
 r=results(dds,contrast=contrast,alpha=.05)
 z=data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,
              p_value=r$pvalue,adjusted_p_value=r$padj,lfc_se=r$lfcSE)
 write.table(z,paste0('/output/',id,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
 write.table(data.frame(feature_id=rownames(dds),counts(dds,normalized=TRUE),check.names=FALSE),paste0('/output/',id,'_normalized.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
 capture.output(list(id=id,samples=ss$sample_id,design=design,contrast=contrast,filterThreshold=metadata(r)$filterThreshold,
                     filterTheta=metadata(r)$filterTheta,size_factors=sizeFactors(dds),fitType=attr(dispersionFunction(dds),'fitType')),
                file=paste0('/output/',id,'_settings.txt'))
}
fit('pair10_allgenes',s$cell_line=='MCF7' & s$condition!='E2')
fit('parental15_allgenes',s$cell_line=='MCF7')
fit('all45_ninegroups',rep(TRUE,nrow(s)),TRUE)
capture.output(sessionInfo(),file='/output/sessionInfo.txt')
