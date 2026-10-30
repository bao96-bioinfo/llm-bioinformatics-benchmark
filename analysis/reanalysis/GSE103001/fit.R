suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2'))=='1.50.2')
inp='/input';out='/output'
cnt=as.matrix(read.delim(file.path(inp,'counts.tsv'),row.names=1,check.names=FALSE))
s=read.delim(file.path(inp,'samples.tsv'));rownames(s)=s$sample_id
s$patient=factor(s$patient);s$condition=factor(s$condition,levels=c('normal','tumor'))
sf=read.delim(file.path(inp,'published_size_factors.tsv'))
fit=function(id,beta=FALSE,source_sf=FALSE) {
 dds=DESeqDataSetFromMatrix(cnt,s,~patient+condition)
 if(source_sf) sizeFactors(dds)=sf$size_factor[match(colnames(dds),sf$sample_id)]
 dds=DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=beta,
           minReplicatesForReplace=7,parallel=FALSE)
 r=results(dds,contrast=c('condition','tumor','normal'),alpha=.05)
 z=data.frame(feature_id=rownames(r),base_mean=r$baseMean,log2_fold_change=r$log2FoldChange,
              p_value=r$pvalue,adjusted_p_value=r$padj,lfc_se=r$lfcSE)
 # Fixed reported 33% independent filter: distinct sensitivity analysis, not original software.
 threshold=quantile(r$baseMean,probs=.33)
 keep33=r$baseMean>=threshold
 z$adjusted_p_value_theta33=NA_real_
 z$adjusted_p_value_theta33[keep33]=p.adjust(r$pvalue[keep33],method='BH')
 write.table(z,file.path(out,paste0(id,'.tsv')),sep='\t',quote=FALSE,row.names=FALSE)
 write.table(data.frame(sample_id=colnames(dds),size_factor=sizeFactors(dds)),file.path(out,paste0(id,'_size_factors.tsv')),sep='\t',quote=FALSE,row.names=FALSE)
 capture.output(list(id=id,betaPrior=beta,source_size_factors=source_sf,filterThreshold=metadata(r)$filterThreshold,
                     filterTheta=metadata(r)$filterTheta,fitType=attr(dispersionFunction(dds),'fitType')),
                file=file.path(out,paste0(id,'_settings.txt')))
}
fit('allgenes_unshrunk')
fit('allgenes_original_sizefactors',source_sf=TRUE)
fit('allgenes_beta_prior',beta=TRUE,source_sf=TRUE)
capture.output(sessionInfo(),file=file.path(out,'sessionInfo.txt'))
