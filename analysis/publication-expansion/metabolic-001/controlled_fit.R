# Private source-informed investigation; never used inside a blind episode.
suppressPackageStartupMessages(library(DESeq2))
s <- jsonlite::fromJSON('/input/settings.json')
raw <- read.delim('/input/counts.tsv',check.names=FALSE,stringsAsFactors=FALSE)
samples <- read.delim('/input/samples.tsv',check.names=FALSE,stringsAsFactors=FALSE)
rownames(raw) <- raw$feature_id
rownames(samples) <- samples$sample_id
samples$condition <- relevel(factor(samples$condition),ref=s$condition_a)
if (isTRUE(s$target_only)) samples <- droplevels(samples[samples$condition %in% c(s$condition_a,s$condition_b),,drop=FALSE])
mat <- as.matrix(raw[,samples$sample_id,drop=FALSE]);storage.mode(mat) <- 'integer'
minimum <- min(table(samples$condition)[c(s$condition_a,s$condition_b)])
if(s$mode=='saved') {
  saved <- readRDS('/input/primary_fit.rds')
  stopifnot(is.list(saved),inherits(saved$dds,'DESeqDataSet'))
  dds <- saved$dds
} else {
  keep <- rep(TRUE,nrow(mat))
  if(s$family=='common') keep <- rowSums(mat>=10)>=minimum
  if(s$family=='source_normalized') keep <- rownames(mat) %in% read.delim('/input/source_normalized_feature_ids.tsv')$feature_id
  if(s$family=='source_publication') keep <- rownames(mat) %in% read.delim('/input/publication.tsv')$feature_id
  if(s$family=='custom') keep <- rownames(mat) %in% read.delim('/input/custom_feature_ids.tsv')$feature_id
  dds <- DESeqDataSetFromMatrix(mat[keep,,drop=FALSE],samples,design=~condition)
  if(s$normalization=='source') {
    sf <- read.delim('/input/source_size_factors.tsv',stringsAsFactors=FALSE)
    stopifnot(setequal(sf$sample_id,colnames(dds)))
    sizeFactors(dds) <- sf$size_factor[match(colnames(dds),sf$sample_id)]
  }
  if(s$normalization=='full_family') {
    full <- DESeqDataSetFromMatrix(mat,samples,design=~condition)
    full <- estimateSizeFactors(full,type='ratio')
    sizeFactors(dds) <- sizeFactors(full)
  }
  dds <- DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=isTRUE(s$beta_prior),minReplicatesForReplace=7L,parallel=FALSE)
}
cd <- as.data.frame(colData(dds)); X <- model.matrix(design(dds),cd)
# Map source groups by sample identity, without relying on agent factor spelling.
meta <- samples[match(colnames(dds),samples$sample_id),,drop=FALSE]
a <- unique(as.character(cd$condition[meta$condition==s$condition_a]))
b <- unique(as.character(cd$condition[meta$condition==s$condition_b]))
stopifnot(length(a)==1L,length(b)==1L,a!=b)
contrast <- c('condition',b,a)
export <- function(r,name) {
  out <- data.frame(feature_id=rownames(r),log2_fold_change=r$log2FoldChange,p_value=r$pvalue,adjusted_p_value=r$padj)
  write.table(out,paste0('/work/',name,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
  full <- as.data.frame(r);full$feature_id <- rownames(full)
  write.table(full,paste0('/work/',name,'_details.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
}
summary <- list()
for(i in seq_len(nrow(s$extractions))) {
  e <- s$extractions[i,]
  r <- results(dds,contrast=contrast,alpha=e$alpha,independentFiltering=e$independent_filtering,cooksCutoff=e$cooks,pAdjustMethod='BH',parallel=FALSE)
  export(r,e$name)
  summary[[e$name]] <- list(alpha=e$alpha,independent_filtering=e$independent_filtering,cooks=e$cooks,rows=nrow(r),p_nonmissing=sum(!is.na(r$pvalue)),q_nonmissing=sum(!is.na(r$padj)),filterThreshold=metadata(r)$filterThreshold,filterTheta=metadata(r)$filterTheta)
  if(isTRUE(s$normal_shrink)) {
    shrunk <- lfcShrink(dds,contrast=contrast,res=r,type='normal')
    export(shrunk,paste0(e$name,'_normal_shrink'))
  }
}
original <- as.matrix(raw[rownames(dds),colnames(dds),drop=FALSE]);storage.mode(original)<-'integer'
audit <- list(study=s$study_id,variant=s$variant,settings=s,design=paste(deparse(design(dds)),collapse=' '),sample_ids=colnames(dds),feature_count=nrow(dds),raw_counts_match=identical(unname(original),unname(counts(dds))),rank=qr(X)$rank,n_columns=ncol(X),residual_df=nrow(X)-qr(X)$rank,betaPrior=attr(dds,'betaPrior'),betaPriorVar=attr(dds,'betaPriorVar'),dispersionFit=attributes(dispersionFunction(dds)),result_names=resultsNames(dds),size_factors=setNames(as.list(sizeFactors(dds)),colnames(dds)),extractions=summary,R=R.version.string,DESeq2=as.character(packageVersion('DESeq2')))
jsonlite::write_json(audit,'/work/audit.json',pretty=TRUE,auto_unbox=TRUE,null='null',digits=16)
write.table(data.frame(sample_id=colnames(dds),size_factor=sizeFactors(dds)),'/work/size_factors.tsv',sep='\t',quote=FALSE,row.names=FALSE)
write.table(data.frame(feature_id=rownames(dds),counts(dds,normalized=TRUE),check.names=FALSE),'/work/normalized_counts.tsv',sep='\t',quote=FALSE,row.names=FALSE,na='NA')
saveRDS(dds,'/work/controlled_dds.rds')
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
