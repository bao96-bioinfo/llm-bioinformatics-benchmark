suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
cnt=as.matrix(read.delim('/input/all_counts.tsv',row.names=1,check.names=FALSE))
s=read.delim('/input/all_samples.tsv');rownames(s)=s$sample_id
fit=function(id,sel,filter='none',test='Wald',joint=FALSE) {
 ss=s[sel,,drop=FALSE]; ss$condition=factor(ss$condition,levels=c('NT','BRCA','DMEM'))
 ss$condition=droplevels(ss$condition); cc=cnt[,ss$sample_id,drop=FALSE]
 if(filter=='benchmark') cc=cc[rowSums(cc>=10)>=3,,drop=FALSE]
 if(filter=='geo') cc=cc[rowSums(cc>=5)>=1,,drop=FALSE]
 dds=DESeqDataSetFromMatrix(cc,ss,~condition)
 if(test=='LRT'){
  if(joint){
   dds$merged=factor(ifelse(dds$condition=='DMEM','DMEM','target'))
   full=model.matrix(~condition,data=as.data.frame(colData(dds)))
   reduced=model.matrix(~merged,data=as.data.frame(colData(dds)))
   stopifnot(qr(full)$rank-qr(reduced)$rank==1,
             max(abs(qr.resid(qr(full),reduced)))<1e-12)
   dds=DESeq(dds,test='LRT',full=full,reduced=reduced,fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7)
  }else{
   dds=DESeq(dds,test='LRT',reduced=~1,fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7)
  }
 }else dds=DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7)
 contrast=if(joint) c(0,1,0) else c('condition','BRCA','NT')
 r=results(dds,contrast=contrast,alpha=.1)
 r05=results(dds,contrast=contrast,alpha=.05)
 z=data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,
              p_value=r$pvalue,adjusted_p_value=r$padj,adjusted_p_value_alpha05=r05$padj)
 write.table(z,paste0('/output/',id,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
 write.table(data.frame(sample_id=colnames(dds),size_factor=sizeFactors(dds)),paste0('/output/',id,'_size_factors.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
 capture.output(list(id=id,test=test,filter=filter,samples=ss$sample_id,filterThreshold=metadata(r)$filterThreshold,
                    filterTheta=metadata(r)$filterTheta,fitType=attr(dispersionFunction(dds),'fitType')),
                file=paste0('/output/',id,'_settings.txt'))
}
fit('pair6_wald',s$condition!='DMEM')
fit('pair6_lrt',s$condition!='DMEM',test='LRT')
fit('pair6_lrt_geo_filter',s$condition!='DMEM',filter='geo',test='LRT')
fit('pair6_lrt_benchmark_filter',s$condition!='DMEM',filter='benchmark',test='LRT')
fit('joint8_target_lrt',s$sample_id!='Meirav_DMEM_3',test='LRT',joint=TRUE)
capture.output(sessionInfo(),file='/output/sessionInfo.txt')
