#!/usr/bin/env Rscript
# Computational consistency checks; not independent biological adjudication.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 4L) stop("Expected counts.tsv samples.tsv reference_directory output.json")
if (file.exists(args[4])) stop("Check output already exists")
suppressPackageStartupMessages(library(DESeq2))
dds <- readRDS(file.path(args[3], "dds.rds"))
source_counts <- read.delim(args[1], check.names = FALSE)
source_samples <- read.delim(args[2], check.names = FALSE)
table <- read.delim(file.path(args[3], "results.tsv"), check.names = FALSE)
filter <- read.delim(file.path(args[3], "filter.tsv"), check.names = FALSE)
minimum_samples <- min(table(source_samples$condition))
matrix_counts <- as.matrix(source_counts[, source_samples$sample_id, drop = FALSE])
expected_keep <- rowSums(matrix_counts >= 10L) >= minimum_samples
stopifnot(identical(colnames(dds), source_samples$sample_id),
          identical(filter$feature_id, source_counts$feature_id),
          identical(filter$retained, unname(expected_keep)),
          identical(rownames(dds), source_counts$feature_id[expected_keep]),
          identical(table$feature_id, rownames(dds)))
pair_counts <- with(source_samples, table(patient, condition))
stopifnot(ncol(pair_counts) == 2L, all(pair_counts == 1L))
supported <- which(!is.na(table$adjusted_p_value))
stopifnot(length(supported) > 0L, all(is.finite(table$p_value[supported])),
          isTRUE(all.equal(p.adjust(table$p_value[supported], method = "BH"),
                           table$adjusted_p_value[supported], tolerance = 1e-10)))
reverse <- results(dds, contrast = c("condition", "normal", "tumor"), alpha = .05,
                   independentFiltering = TRUE, cooksCutoff = TRUE, pAdjustMethod = "BH", parallel = FALSE)
stopifnot(isTRUE(all.equal(as.numeric(reverse$log2FoldChange), -table$log2_fold_change, tolerance = 1e-9)),
          isTRUE(all.equal(as.numeric(reverse$pvalue), table$p_value, tolerance = 1e-9)),
          isTRUE(all.equal(as.numeric(reverse$padj), table$adjusted_p_value, tolerance = 1e-9)))
report <- list(status = "computational_checks_passed_pending_independent_review",
               n_samples = ncol(dds), n_pairs = nrow(pair_counts), n_raw_features = nrow(source_counts),
               n_tested_features = nrow(table), n_valid_adjusted_p_values = length(supported),
               sample_order_verified = TRUE, paired_structure_verified = TRUE,
               filter_verified = TRUE, BH_verified_for_adjusted_family = TRUE,
               reverse_contrast_sign_and_p_values_verified = TRUE)
writeLines(jsonlite::toJSON(report, auto_unbox = TRUE, pretty = TRUE), args[4])
