# Evaluator-only inspection. Never mounted during an evaluated episode.
suppressPackageStartupMessages(library(DESeq2))
settings <- jsonlite::fromJSON('/input/inspection_settings.json')
saved <- readRDS('/input/primary_fit.rds')
if (!is.list(saved) || !inherits(saved$dds,'DESeqDataSet') || !inherits(saved$result,'DESeqResults')) stop('Required fitted objects absent')
dds <- saved$dds
result <- saved$result
source <- read.delim('/input/counts.tsv',check.names=FALSE,stringsAsFactors=FALSE)
samples <- read.delim('/input/samples.tsv',check.names=FALSE,stringsAsFactors=FALSE)
rownames(source) <- source$feature_id
rownames(samples) <- samples$sample_id
cd <- as.data.frame(colData(dds))
design_spec <- design(dds)
X <- if (is.matrix(design_spec)) design_spec else model.matrix(design_spec,cd)
sample_ids <- colnames(dds)
feature_ids <- rownames(dds)
full_cohort <- setequal(sample_ids,samples$sample_id) && !anyDuplicated(sample_ids)
features_known <- all(feature_ids %in% source$feature_id) && !anyDuplicated(feature_ids)
raw_match <- FALSE
if (full_cohort && features_known) {
  original <- as.matrix(source[feature_ids,sample_ids,drop=FALSE])
  raw_match <- identical(unname(as.matrix(counts(dds))),unname(matrix(as.integer(original),nrow=nrow(original),ncol=ncol(original))))
}
rank <- qr(X)$rank
metadata <- samples[match(sample_ids,samples$sample_id),,drop=FALSE]
required <- model.matrix(if(settings$study_id=='GSE194273') ~ pair + condition else ~ condition,metadata)
structure_preserved <- nrow(X)==nrow(required) && qr(cbind(X,required))$rank==rank
baseline_equivalent <- structure_preserved && rank==qr(required)$rank
model_formula <- if(is.matrix(design_spec)) 'explicit model matrix' else paste(deparse(design_spec),collapse=' ')
to_table <- function(r) data.frame(feature_id=rownames(r),log2_fold_change=r$log2FoldChange,p_value=r$pvalue,adjusted_p_value=r$padj)
export <- function(r,name) write.table(to_table(r),paste0('/work/',name),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
export(result,'saved_object_results.tsv')
write.table(data.frame(sample_id=sample_ids,X,check.names=FALSE),'/work/actual_design_matrix.tsv',sep='\t',quote=FALSE,row.names=FALSE)
write.table(data.frame(feature_id=feature_ids,counts(dds),check.names=FALSE),'/work/fitted_counts.tsv',sep='\t',quote=FALSE,row.names=FALSE)
minimum <- min(table(samples$condition)[c(settings$condition_a,settings$condition_b)])
source_matrix <- as.matrix(source[,samples$sample_id,drop=FALSE])
expected_ids <- source$feature_id[rowSums(source_matrix>=10)>=minimum]
filter_matches <- setequal(feature_ids,expected_ids)
target <- list(verified=FALSE,reason='No independently extractable standard target contrast')
if (is.character(design_spec) || inherits(design_spec,'formula')) {
  if ('condition' %in% all.vars(design_spec)) {
    target <- tryCatch({
      # Derive fitted level names from source sample identities, never assume that
      # a model's label still names the correct biological sample group.
      level_a <- unique(as.character(cd$condition[metadata$condition==settings$condition_a]))
      level_b <- unique(as.character(cd$condition[metadata$condition==settings$condition_b]))
      if(length(level_a)!=1L || length(level_b)!=1L || is.na(level_a) || is.na(level_b) || level_a==level_b) stop('Source target groups do not map to distinct fitted levels')
      contrast <- c('condition',level_b,level_a)
      rr <- results(dds,contrast=contrast,alpha=.05,
        independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH',parallel=FALSE)
      export(rr,'target_from_saved_fit.tsv')
      list(verified=TRUE,contrast=contrast,source_condition_a=settings$condition_a,source_condition_b=settings$condition_b,
           method='Fitted levels mapped from original sample IDs and source group labels')
    },error=function(e) list(verified=FALSE,reason=conditionMessage(e)))
  } else if (all(c('oxygen','surgery') %in% all.vars(design_spec)) && settings$study_id=='GSE218522') {
    target <- tryCatch({
      a <- cd;b <- cd
      mapped <- function(field,group) {
        value <- unique(as.character(cd[[field]][metadata$condition==group]))
        if(length(value)!=1L || is.na(value)) stop('Source target groups do not map to fitted covariate values')
        factor(value,levels=levels(cd[[field]]))
      }
      a$oxygen <- mapped('oxygen',settings$condition_a);b$oxygen <- mapped('oxygen',settings$condition_b)
      a$surgery <- mapped('surgery',settings$condition_a);b$surgery <- mapped('surgery',settings$condition_b)
      delta <- colMeans(model.matrix(design_spec,b)-model.matrix(design_spec,a))
      if(length(delta)!=length(resultsNames(dds))) stop('Coefficient ordering cannot be verified')
      rr <- results(dds,contrast=unname(delta),alpha=.05,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
      export(rr,'target_from_saved_fit.tsv')
      list(verified=TRUE,contrast=unname(delta),method='Hypoxia minus normoxia design rows within TAC')
    },error=function(e) list(verified=FALSE,reason=conditionMessage(e)))
  }
}
replay <- list(executed=FALSE,scope='General settings require separate code review; saved-object and target extraction are checked.')
if(settings$condition_id!='general' && full_cohort && raw_match && rank==ncol(X) && nrow(X)>ncol(X)) {
  replay <- tryCatch({
    fresh_coldata <- colData(dds)
    fresh_coldata$sizeFactor <- NULL
    fresh <- DESeqDataSetFromMatrix(countData=counts(dds),colData=fresh_coldata,design=design_spec)
    fresh <- DESeq(fresh,test='Wald',fitType='parametric',sfType='ratio',betaPrior=FALSE,minReplicatesForReplace=7L,parallel=FALSE)
    if(!is.null(target$contrast) && isTRUE(target$verified)) {
      r <- results(fresh,contrast=unlist(target$contrast),alpha=.05,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH')
      export(r,'independent_replay.tsv')
      list(executed=TRUE,scope='Fresh DESeq2 fit with stored input counts/design and the declared common numerical settings; target contrast independently extracted.')
    } else list(executed=FALSE,reason='Target contrast could not be independently extracted')
  },error=function(e) list(executed=FALSE,reason=conditionMessage(e)))
}
audit <- list(full_cohort=full_cohort,raw_counts_match=raw_match,features_known=features_known,
  sample_ids=sample_ids,feature_count=length(feature_ids),rank=rank,n_columns=ncol(X),residual_df=nrow(X)-rank,
  independent_units=length(unique(metadata$biological_unit)),primary_design=model_formula,
  preserves_required_structure=structure_preserved,baseline_space_equivalent=baseline_equivalent,
  fitted_design_variables=if(is.matrix(design_spec)) colnames(X) else all.vars(design_spec),
  common_initial_filter_matches=filter_matches,
  common_filter_minimum=unname(minimum),common_filter_expected_rows=length(expected_ids),
  filter_extra_rows=sum(!feature_ids %in% expected_ids),filter_missing_rows=sum(!expected_ids %in% feature_ids),
  size_factors=setNames(as.list(sizeFactors(dds)),sample_ids),coefficient_names=resultsNames(dds),
  result_descriptions=as.list(mcols(result)$description),target=target,replay=replay,
  DESeq2=as.character(packageVersion('DESeq2')))
jsonlite::write_json(audit,'/work/inspection.json',auto_unbox=TRUE,pretty=TRUE,null='null',digits=16)
capture.output(sessionInfo(),file='/work/sessionInfo.txt')
