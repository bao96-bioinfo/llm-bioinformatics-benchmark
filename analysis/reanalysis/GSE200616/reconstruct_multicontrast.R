suppressPackageStartupMessages(library(DESeq2))
cnt=as.matrix(read.delim('/input/all_counts.tsv',row.names=1,check.names=FALSE))
s=read.delim('/input/all_samples.tsv');rownames(s)=s$sample_id
for(group in c('NT','BRCA')) {
 ss=s[s$condition %in% c(group,'DMEM') & s$sample_id!='Meirav_DMEM_3',]
 ss$condition=factor(ss$condition,levels=c('DMEM',group))
 dds=DESeqDataSetFromMatrix(cnt[,ss$sample_id],ss,~condition)
 dds=DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7)
 r=results(dds,contrast=c('condition',group,'DMEM'),independentFiltering=FALSE)
 write.table(data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,
                        p_value=r$pvalue,adjusted_p_value=r$padj),
             paste0('/output/pair_',group,'_DMEM_wald.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
}
capture.output(sessionInfo(),file='/output/multicontrast_sessionInfo.txt')
