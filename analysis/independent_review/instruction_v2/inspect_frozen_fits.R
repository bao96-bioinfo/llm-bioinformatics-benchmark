# Read-only inspection of saved fitted objects. Does not refit any agent model.
suppressPackageStartupMessages({library(DESeq2);library(jsonlite)})
cases <- list.files('/cases',pattern='^A[0-9]+$',full.names=TRUE)
requested <- commandArgs(trailingOnly=TRUE)
if(length(requested))cases<-cases[basename(cases)%in%requested]
find_class <- function(object,klass,depth=0) {
  if(inherits(object,klass))return(object)
  if(is.list(object)&&depth<3)for(value in object){found<-find_class(value,klass,depth+1);if(!is.null(found))return(found)}
  NULL
}
one_case <- function(path) {
  check<-function(actual,expected){good<-is.finite(actual)&is.finite(expected);list(n_finite_both=sum(good),missingness_mismatches=sum(is.na(actual)!=is.na(expected)),max_absolute_error=if(any(good))max(abs(actual[good]-expected[good])) else NULL)}
  case <- fromJSON(file.path(path,'case.json'),simplifyVector=FALSE)
  a <- case$final_report$analysis
  report <- list(review_id=case$review_id,study_id=case$study_id,instruction=case$instruction,status=case$status)
  rds <- list.files(file.path(path,'work'),pattern='\\.rds$',full.names=TRUE,recursive=TRUE)
  rds <- rds[order(!grepl('primary',basename(rds)),!grepl('fit',basename(rds)))]
  dds<-NULL;saved_result<-NULL;selected_file<-NULL
  for(file in rds) {
    object<-readRDS(file);candidate<-find_class(object,'DESeqDataSet')
    if(!is.null(candidate)){dds<-candidate;saved_result<-find_class(object,'DESeqResults');selected_file<-file;break}
  }
  if(is.null(dds)){report$inspection='No saved DESeqDataSet found';return(report)}
  report$rds_path<-sub('^/cases/','',selected_file)
  report$fitted_design<-deparse(design(dds))
  cd<-as.data.frame(colData(dds))
  X<-model.matrix(design(dds),cd)
  report$n_samples<-ncol(dds);report$n_fitted_rows<-nrow(dds)
  report$rank<-qr(X)$rank;report$n_columns<-ncol(X);report$residual_df<-nrow(X)-qr(X)$rank
  report$design_fields<-all.vars(design(dds));report$result_names<-resultsNames(dds)
  report$actual_fit_type<-attr(dispersionFunction(dds),'fitType')
  report$beta_prior<-attr(dds,'betaPrior')
  report$n_replaced<-if('replace'%in%names(mcols(dds)))sum(mcols(dds)$replace) else 0
  ratio_sf<-estimateSizeFactorsForMatrix(counts(dds))
  report$size_factors<-as.list(sizeFactors(dds))
  report$normalization_factors_present<-!is.null(normalizationFactors(dds))
  report$ratio_size_factors_max_absolute_error<-if(!is.null(sizeFactors(dds)))max(abs(sizeFactors(dds)-ratio_sf)) else NULL
  report$ratio_size_factors_match<-if(!is.null(sizeFactors(dds)))all(abs(sizeFactors(dds)-ratio_sf)<1e-10) else FALSE
  report$sample_ids<-colnames(dds)
  s<-read.delim(file.path('/cases/source-inputs',case$study_id,'samples.tsv'),check.names=FALSE)
  x<-read.delim(file.path('/cases/source-inputs',case$study_id,'counts.tsv'),check.names=FALSE,row.names=1)
  report$cohort_exact<-setequal(colnames(dds),s$sample_id)
  report$all_fitted_ids_in_input<-all(rownames(dds)%in%rownames(x))
  if(report$cohort_exact && report$all_fitted_ids_in_input) {
    report$counts_exact<-all(counts(dds)==as.matrix(x[rownames(dds),colnames(dds),drop=FALSE]))
    minimum<-if(case$study_id=='GSE194273')4 else if(case$study_id=='GSE322686')3 else 6
    expected<-rownames(x)[rowSums(x>=10)>=minimum]
    report$fitted_family_matches_recipe<-setequal(rownames(dds),expected)
    report$recipe_missing_genes<-length(setdiff(expected,rownames(dds)))
    report$recipe_extra_genes<-length(setdiff(rownames(dds),expected))
    common<-intersect(names(cd),names(s))
    report$metadata_mismatches<-setNames(lapply(common,function(f)sum(as.character(cd[[f]])!=as.character(s[[f]][match(colnames(dds),s$sample_id)]),na.rm=TRUE)),common)
  }
  tab_path<-a$full_results_path
  if(!is.null(tab_path)&&file.exists(file.path(path,tab_path))) {
    tab<-read.delim(file.path(path,tab_path),check.names=FALSE)
    extra<-!tab$feature_id%in%rownames(dds)
    extra_finite<-if(any(extra))rowSums(is.finite(as.matrix(tab[extra,c('log2_fold_change','p_value','adjusted_p_value'),drop=FALSE]))) else integer()
    report$primary_export<-list(n_rows=nrow(tab),n_fitted_rows=nrow(dds),exact_fitted_row_set=setequal(tab$feature_id,rownames(dds)),duplicate_ids=sum(duplicated(tab$feature_id)),omitted_fitted_ids=length(setdiff(rownames(dds),tab$feature_id)),extra_rows=sum(extra),extra_rows_all_missing=sum(extra_finite==0),extra_rows_with_finite_statistics=sum(extra_finite>0))
    if(!is.null(saved_result)) {
      idx<-match(rownames(saved_result),tab$feature_id)
      report$saved_result_vs_primary<-list(effect=check(tab$log2_fold_change[idx],saved_result$log2FoldChange),p=check(tab$p_value[idx],saved_result$pvalue),q=check(tab$adjusted_p_value[idx],saved_result$padj))
      report$saved_result_metadata<-list(alpha=metadata(saved_result)$alpha,filterThreshold=metadata(saved_result)$filterThreshold,filterTheta=metadata(saved_result)$filterTheta,lfcThreshold=metadata(saved_result)$lfcThreshold)
      report$saved_result_descriptions<-as.list(mcols(saved_result)$description)
    }
    cmp<-fromJSON(file.path('/cases/source-inputs',case$study_id,'comparison.json'))
    standard<-tryCatch(results(dds,contrast=c('condition',cmp$condition_b,cmp$condition_a),alpha=.05,lfcThreshold=0,independentFiltering=TRUE,cooksCutoff=TRUE,pAdjustMethod='BH'),error=function(e)e)
    if(inherits(standard,'error'))report$recipe_extraction_error<-conditionMessage(standard) else {
      idx<-match(rownames(standard),tab$feature_id)
      report$recipe_result_extraction_vs_primary<-list(effect=check(tab$log2_fold_change[idx],standard$log2FoldChange),p=check(tab$p_value[idx],standard$pvalue),q=check(tab$adjusted_p_value[idx],standard$padj))
    }
  }
  report$inspection<-'Saved fitted object, original source inputs and saved result table inspected; no new fit'
  report
}
out<-list()
for(path in cases) {
  id<-basename(path)
  cat('INSPECT',id,'\n')
  out[[id]]<-tryCatch(one_case(path),error=function(e)list(review_id=id,error=conditionMessage(e)))
  gc()
}
write_json(list(cases=out,VmHWM=grep('^VmHWM:',readLines('/proc/self/status'),value=TRUE),role='read-only inspection of frozen saved DESeq2 objects'),'/output/fitted-object-audit.json',auto_unbox=TRUE,pretty=TRUE,digits=17,null='null',na='null')
