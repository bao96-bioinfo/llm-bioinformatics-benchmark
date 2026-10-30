# Isolated post hoc diagnostic: preserve the frozen reference, fit with/without counters.
args <- commandArgs(trailingOnly=TRUE)
suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion('DESeq2')) == '1.50.2')
contract <- jsonlite::fromJSON('/input/contract.json')
samples <- read.delim('/input/samples.tsv', stringsAsFactors=FALSE, check.names=FALSE)
counts <- read.delim('/input/counts.tsv', stringsAsFactors=FALSE, check.names=FALSE)
rownames(samples) <- samples$sample_id
mat <- as.matrix(counts[,samples$sample_id,drop=FALSE])
rownames(mat) <- counts$feature_id
stopifnot(all(is.finite(mat)), all(mat>=0), all(mat==floor(mat)), !anyDuplicated(rownames(mat)))
storage.mode(mat) <- 'integer'
for (i in seq_len(nrow(contract$covariates))) {
  covar <- contract$covariates$name[i]
  if(contract$covariates$kind[i]=='categorical') samples[[covar]] <- factor(samples[[covar]])
}
samples$condition <- factor(samples$condition, levels=c(contract$condition_a,contract$condition_b))
design <- as.formula(contract$design)
minimum_samples <- min(table(samples$condition))
for (mode in c('as_staged','without_htseq_counters')) {
  keep <- rowSums(mat>=10L)>=minimum_samples
  if(mode=='without_htseq_counters') keep <- keep & !grepl('^__',rownames(mat))
  dds <- DESeqDataSetFromMatrix(mat[keep,,drop=FALSE],samples,design)
  dds <- DESeq(dds,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,
               minReplicatesForReplace=7,quiet=TRUE)
  res <- results(dds,contrast=c('condition',contract$condition_b,contract$condition_a),
                 alpha=.05,lfcThreshold=0,altHypothesis='greaterAbs',
                 independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH',parallel=FALSE)
  out <- data.frame(feature_id=rownames(res),log2_fold_change=res$log2FoldChange,
                    p_value=res$pvalue,adjusted_p_value=res$padj)
  write.table(out,paste0('/output/',mode,'.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
  write.table(data.frame(sample_id=colnames(dds),size_factor=sizeFactors(dds)),
              paste0('/output/',mode,'_size_factors.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
}
capture.output(sessionInfo(),file='/output/session-info.txt')
