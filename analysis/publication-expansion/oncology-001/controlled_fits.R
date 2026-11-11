# Publication-informed reviewer controls. This script is never an evaluated agent.
suppressPackageStartupMessages(library(DESeq2))
settings <- jsonlite::fromJSON('/input/spec.json')
configs <- jsonlite::fromJSON('/input/control_config.json',simplifyVector=FALSE)
out <- list()
export <- function(r,name) {
  x <- data.frame(feature_id=rownames(r),baseMean=r$baseMean,log2_fold_change=r$log2FoldChange,
                  lfcSE=r$lfcSE,stat=r$stat,p_value=r$pvalue,adjusted_p_value=r$padj)
  write.table(x,paste0('/work/',name,'.tsv'),sep='\t',row.names=FALSE,quote=FALSE,na='NA')
}
for (cfg in configs) {
  name <- cfg$id
  message('Reviewer control: ',name)
  cp <- if(is.null(cfg$counts_file)) 'counts.tsv' else cfg$counts_file
  sp <- if(is.null(cfg$samples_file)) 'samples.tsv' else cfg$samples_file
  cc <- read.delim(paste0('/input/',cp),check.names=FALSE,row.names=1)
  cd <- read.delim(paste0('/input/',sp),check.names=FALSE,row.names=1)
  if(!is.null(cfg$sample_ids)) cd <- cd[unlist(cfg$sample_ids),,drop=FALSE]
  cm <- as.matrix(cc[,rownames(cd),drop=FALSE]);storage.mode(cm)<-'integer'
  cd$condition <- relevel(factor(cd$condition),ref=settings$condition_a)
  fm <- as.formula(cfg$design)
  for(v in setdiff(all.vars(fm),'condition')) cd[[v]] <- factor(cd[[v]])
  minimum <- min(table(cd$condition)[c(settings$condition_a,settings$condition_b)])
  keep <- switch(cfg$filter,benchmark=rowSums(cm>=10)>=minimum,
                 all_nonzero=rowSums(cm)>0,all=rep(TRUE,nrow(cm)),
                 fixed=rownames(cm) %in% read.delim('/input/fixed_features.tsv')$feature_id,
                 mean_gt10=rowMeans(cm)>10,stop('Unrecognized filter'))
  dds <- DESeqDataSetFromMatrix(cm[keep,,drop=FALSE],cd,design=fm)
  if(isTRUE(cfg$source_size_factors)) {
    sf<-read.delim('/input/original_size_factors.tsv',row.names=1)
    sizeFactors(dds)<-sf[colnames(dds),'size_factor']
  }
  dds <- DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=isTRUE(cfg$betaPrior),
               minReplicatesForReplace=7L,parallel=FALSE,quiet=TRUE)
  extracted<-list()
  for(alpha in unlist(cfg$alpha)) {
    a<-format(alpha,scientific=FALSE,trim=TRUE)
    r<-results(dds,contrast=c('condition',settings$condition_b,settings$condition_a),alpha=alpha,
               independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
    export(r,paste0(name,'_alpha',a))
    md<-metadata(r)
    extracted[[a]]<-list(rows=nrow(r),finite_effect=sum(is.finite(r$log2FoldChange)),
                         finite_p=sum(is.finite(r$pvalue)),finite_q=sum(is.finite(r$padj)),
                         filter_threshold=unname(md$filterThreshold),filter_theta=md$filterTheta)
    if(isTRUE(cfg$export_no_cooks)) {
      rr<-results(dds,contrast=c('condition',settings$condition_b,settings$condition_a),alpha=alpha,
                  independentFiltering=TRUE,cooksCutoff=FALSE,pAdjustMethod='BH')
      export(rr,paste0(name,'_alpha',a,'_no_cooks'))
    }
  }
  mm<-model.matrix(fm,cd)
  sf<-sizeFactors(dds)
  write.table(data.frame(sample_id=names(sf),size_factor=unname(sf)),paste0('/work/',name,'_size_factors.tsv'),
              sep='\t',row.names=FALSE,quote=FALSE)
  saveRDS(dds,paste0('/work/',name,'_dds.rds'))
  out[[name]]<-list(config=cfg,rows=nrow(dds),samples=colnames(dds),rank=qr(mm)$rank,residual_df=nrow(mm)-qr(mm)$rank,
                   size_factors=as.list(sf),result_info=extracted,DESeq2=as.character(packageVersion('DESeq2')),
                   beta_prior_variance=as.list(attr(dds,'betaPriorVar')),
                   dispersion_trend_coefficients=as.list(attr(dispersionFunction(dds),'coefficients')))
}
jsonlite::write_json(out,'/work/controls_summary.json',pretty=TRUE,auto_unbox=TRUE,digits=16,null='null')
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
