#!/usr/bin/env Rscript
# Standalone count-to-result starter for the declared Wenric benchmark protocol.
# Optional arguments: counts.tsv samples.tsv output_directory
suppressPackageStartupMessages(library(DESeq2))
stopifnot(as.character(packageVersion("DESeq2")) == "1.50.2")
args <- commandArgs(trailingOnly = TRUE)
if (!length(args)) args <- c("/input/counts.tsv", "/input/samples.tsv", "/work/analysis")
if (length(args) != 3L) stop("Expected counts.tsv samples.tsv output_directory")
if (file.exists(args[3])) stop("Output already exists")
count_data <- read.delim(args[1], check.names = FALSE, stringsAsFactors = FALSE)
sample_data <- read.delim(args[2], check.names = FALSE, stringsAsFactors = FALSE)
stopifnot(colnames(count_data)[1] == "feature_id", !anyDuplicated(count_data$feature_id),
          all(c("sample_id", "patient", "condition") %in% names(sample_data)),
          !anyDuplicated(sample_data$sample_id), !anyDuplicated(names(count_data)[-1]),
          setequal(names(count_data)[-1], sample_data$sample_id),
          setequal(unique(sample_data$condition), c("normal", "tumor")))
count_matrix <- as.matrix(count_data[, sample_data$sample_id, drop = FALSE])
rownames(count_matrix) <- count_data$feature_id
stopifnot(is.numeric(count_matrix), !anyNA(count_matrix), all(is.finite(count_matrix)),
          all(count_matrix >= 0), all(count_matrix == floor(count_matrix)),
          all(count_matrix <= .Machine$integer.max))
storage.mode(count_matrix) <- "integer"
rownames(sample_data) <- sample_data$sample_id
sample_data$patient <- factor(sample_data$patient)
sample_data$condition <- factor(sample_data$condition, levels = c("normal", "tumor"))
design_matrix <- model.matrix(~ patient + condition, sample_data)
stopifnot(qr(design_matrix)$rank == ncol(design_matrix), nrow(design_matrix) > ncol(design_matrix))
minimum_samples <- min(table(sample_data$condition))
keep <- rowSums(count_matrix >= 10L) >= minimum_samples
dds <- DESeqDataSetFromMatrix(count_matrix[keep, , drop = FALSE], sample_data, ~ patient + condition)
dds <- DESeq(dds, test = "Wald", fitType = "parametric", sfType = "ratio",
             betaPrior = FALSE, minReplicatesForReplace = 7L, parallel = FALSE)
contrast <- c("condition", "tumor", "normal")
fit <- results(dds, contrast = contrast, alpha = 0.05, independentFiltering = TRUE,
               cooksCutoff = TRUE, pAdjustMethod = "BH", parallel = FALSE)
result <- data.frame(feature_id = rownames(fit), base_mean = fit$baseMean,
                     log2_fold_change = fit$log2FoldChange, lfc_se = fit$lfcSE,
                     statistic = fit$stat, p_value = fit$pvalue, adjusted_p_value = fit$padj)
dir.create(args[3], recursive = TRUE)
write.table(result, file.path(args[3], "results.tsv"), sep = "\t", quote = FALSE,
            row.names = FALSE, na = "NA")
eligible <- !is.na(result$adjusted_p_value) & result$adjusted_p_value < .05 & abs(result$log2_fold_change) >= 1
summary <- list(design = "~ patient + condition", contrast = contrast,
                sample_ids = sample_data$sample_id, n_tested = nrow(result),
                n_up = sum(eligible & result$log2_fold_change > 0, na.rm = TRUE),
                n_down = sum(eligible & result$log2_fold_change < 0, na.rm = TRUE),
                DESeq2 = as.character(packageVersion("DESeq2")))
cat(jsonlite::toJSON(summary, auto_unbox = TRUE, pretty = TRUE), "\n")
capture.output(sessionInfo(), file = file.path(args[3], "sessionInfo.txt"))
