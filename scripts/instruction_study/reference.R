#!/usr/bin/env Rscript
# Fixed full-cohort numerical reference for the approved three-instruction study.
# Rscript reference_deseq2.R counts.tsv samples.tsv analysis.dcf output_directory
args <- commandArgs(trailingOnly = TRUE)
if (!length(args) %in% c(4L,5L)) stop("Expected counts.tsv samples.tsv analysis.dcf output_directory")
if (!requireNamespace("DESeq2", quietly = TRUE)) stop("DESeq2 is not installed")
if (as.character(packageVersion("DESeq2")) != "1.50.2") stop("Protocol requires DESeq2 1.50.2")
if (getRversion() < "4.5.0" || getRversion() >= "4.6.0") stop("Candidate reference requires the R 4.5 series (Bioconductor 3.22)")
spec <- read.dcf(args[[3]])
required <- c("Design", "ConditionA", "ConditionB")
if (!all(required %in% colnames(spec)) || nrow(spec) != 1L) stop("Invalid analysis specification")
condition_a <- unname(spec[1, "ConditionA"])
condition_b <- unname(spec[1, "ConditionB"])
if (condition_a == condition_b) stop("Comparison groups must differ")
counts <- read.delim(args[[1]], check.names = FALSE, stringsAsFactors = FALSE)
samples <- read.delim(args[[2]], check.names = FALSE, stringsAsFactors = FALSE)
if (!all(c("sample_id", "condition") %in% colnames(samples))) stop("Missing sample metadata columns")
if (colnames(counts)[1] != "feature_id" || anyDuplicated(counts[[1]])) stop("Invalid feature identifiers")
if (anyDuplicated(samples$sample_id) || anyDuplicated(colnames(counts)[-1])) stop("Duplicate samples")
if (!setequal(samples$sample_id, colnames(counts)[-1])) stop("Counts and sample metadata must name exactly the same samples")
if (!all(c(condition_a, condition_b) %in% samples$condition)) stop("Missing target comparison group")
counts <- counts[, c("feature_id", samples$sample_id), drop = FALSE]
rownames(counts) <- counts$feature_id
matrix_counts <- as.matrix(counts[, -1, drop = FALSE])
if (!is.numeric(matrix_counts) || anyNA(matrix_counts) || any(!is.finite(matrix_counts)) ||
    any(matrix_counts < 0) || any(matrix_counts != floor(matrix_counts)) || any(matrix_counts > .Machine$integer.max)) stop("Counts must be finite nonnegative integers")
storage.mode(matrix_counts) <- "integer"
rownames(samples) <- samples$sample_id
if ("Categorical" %in% colnames(spec)) {
  for (column in strsplit(spec[1, "Categorical"], ",", fixed = TRUE)[[1]]) {
    if (!column %in% names(samples)) stop("Missing categorical covariate")
    samples[[column]] <- factor(samples[[column]])
  }
}
samples$condition <- factor(samples$condition, levels = c(condition_a, sort(setdiff(unique(as.character(samples$condition)), condition_a))))
design <- as.formula(spec[1, "Design"])
model <- model.matrix(design, data = samples)
if (nrow(model) != nrow(samples) || anyNA(model) || qr(model)$rank != ncol(model)) stop("Design is not estimable for every included sample")
if (nrow(model) <= ncol(model)) stop("No residual degrees of freedom")
minimum_samples <- min(table(samples$condition)[c(condition_a, condition_b)])
if (length(args)==5L && args[[5]]=="validate") {
  cat(sprintf("samples=%d groups=%d minimum=%d\n",nrow(samples),nlevels(samples$condition),minimum_samples))
  quit(status=0)
}
keep <- rowSums(matrix_counts >= 10L) >= minimum_samples
if (!any(keep)) stop("No genes pass the declared filter")
dds <- DESeq2::DESeqDataSetFromMatrix(matrix_counts[keep, , drop = FALSE], samples, design)
dds <- DESeq2::DESeq(dds, test = "Wald", fitType = "parametric", sfType = "ratio",
                      betaPrior = FALSE, minReplicatesForReplace = 7L, parallel = FALSE)
result <- DESeq2::results(dds, contrast = c("condition", condition_b, condition_a),
                         alpha = 0.05, independentFiltering = TRUE, cooksCutoff = TRUE,
                         pAdjustMethod = "BH", parallel = FALSE)
table <- data.frame(feature_id = rownames(result), base_mean = result$baseMean,
                    log2_fold_change = result$log2FoldChange, lfc_se = result$lfcSE,
                    statistic = result$stat, p_value = result$pvalue,
                    adjusted_p_value = result$padj, stringsAsFactors = FALSE)
output <- args[[4]]
if (dir.exists(output)) stop("Output directory already exists; reference outputs are immutable")
dir.create(output, recursive = TRUE)
write.table(table, file.path(output, "results.tsv"), sep = "\t", quote = FALSE, row.names = FALSE, na = "NA")
write.table(data.frame(feature_id = rownames(matrix_counts), retained = keep),
            file.path(output, "filter.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
write.table(samples, file.path(output, "included_samples.tsv"), sep = "\t", quote = FALSE, row.names = FALSE)
capture.output(sessionInfo(), file = file.path(output, "sessionInfo.txt"))
saveRDS(list(dds=dds,result=result), file.path(output, "primary_fit.rds"))
write.table(model,file.path(output,"design_matrix.tsv"),sep="\t",quote=FALSE,col.names=NA)
jsonlite::write_json(list(samples=nrow(samples),groups=as.list(table(samples$condition)),rank=qr(model)$rank,columns=ncol(model),residual_df=nrow(model)-ncol(model),minimum_samples=as.integer(minimum_samples),retained=sum(keep),design=deparse(design),contrast=c("condition",condition_b,condition_a)),file.path(output,"summary.json"),auto_unbox=TRUE,pretty=TRUE)
eligible <- !is.na(table$adjusted_p_value) & table$adjusted_p_value < .05 & abs(table$log2_fold_change) >= 1
capture.output(list(status = "executed_fixed_specification_reference", design = deparse(design),
                    contrast = c("condition", condition_b, condition_a), minimum_samples = minimum_samples,
                    n_tested = nrow(table), n_up = sum(eligible & table$log2_fold_change > 0, na.rm = TRUE),
                    n_down = sum(eligible & table$log2_fold_change < 0, na.rm = TRUE),
                    DESeq2 = as.character(packageVersion("DESeq2"))), file = file.path(output, "fit_summary.txt"))
