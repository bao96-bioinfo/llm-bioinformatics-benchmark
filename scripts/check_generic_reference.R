#!/usr/bin/env Rscript
# Internal computational checks do not replace independent scientific review.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 5L || file.exists(args[5])) stop("Expected counts, samples, specification, fit directory, new JSON")
suppressPackageStartupMessages(library(DESeq2))
spec <- read.dcf(args[3])
dds <- readRDS(file.path(args[4], "dds.rds"))
counts <- read.delim(args[1], check.names = FALSE, colClasses = c(feature_id = "character"))
samples <- read.delim(args[2], check.names = FALSE)
result <- read.delim(file.path(args[4], "results.tsv"), check.names = FALSE, colClasses = c(feature_id = "character"))
filter <- read.delim(file.path(args[4], "filter.tsv"), check.names = FALSE, colClasses = c(feature_id = "character"))
keep <- rowSums(as.matrix(counts[, samples$sample_id, drop = FALSE]) >= 10L) >= min(table(samples$condition))
stopifnot(identical(colnames(dds), samples$sample_id), identical(filter$feature_id, counts$feature_id),
          identical(filter$retained, unname(keep)), identical(rownames(dds), counts$feature_id[keep]),
          identical(result$feature_id, rownames(dds)))
pairing <- if ("PairedBy" %in% colnames(spec)) unname(spec[1,"PairedBy"]) else "none"
n_pairs <- NULL
if (pairing != "none") {
  pairs <- table(samples[[pairing]], samples$condition)
  stopifnot(ncol(pairs) == 2L, all(pairs == 1L)); n_pairs <- nrow(pairs)
}
eligible <- which(!is.na(result$adjusted_p_value))
stopifnot(all(is.finite(result$p_value[eligible])),
          isTRUE(all.equal(p.adjust(result$p_value[eligible], "BH"), result$adjusted_p_value[eligible], tolerance=1e-10)))
reverse <- results(dds, contrast=c("condition", unname(spec[1,"ConditionA"]), unname(spec[1,"ConditionB"])),
                   alpha=.05, independentFiltering=TRUE, cooksCutoff=TRUE, pAdjustMethod="BH", parallel=FALSE)
stopifnot(isTRUE(all.equal(as.numeric(reverse$log2FoldChange), -result$log2_fold_change, tolerance=1e-9)),
          isTRUE(all.equal(as.numeric(reverse$pvalue), result$p_value, tolerance=1e-9)),
          isTRUE(all.equal(as.numeric(reverse$padj), result$adjusted_p_value, tolerance=1e-9)))
report <- list(status="computational_checks_passed_pending_independent_review", n_samples=ncol(dds),
               n_pairs=n_pairs, n_raw_features=nrow(counts), n_tested_features=nrow(result),
               sample_order_verified=TRUE, filter_verified=TRUE, BH_verified_for_adjusted_family=TRUE,
               reverse_contrast_sign_and_p_values_verified=TRUE)
writeLines(jsonlite::toJSON(report, auto_unbox=TRUE, pretty=TRUE, null="null"), args[5])
