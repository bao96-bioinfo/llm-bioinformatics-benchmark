suppressPackageStartupMessages(library(DESeq2))
set.seed(20261027)
counts <- matrix(rnbinom(120L * 12L, mu = 100, size = 20), nrow = 120L)
rownames(counts) <- paste0("software_fixture_", seq_len(nrow(counts)))
colnames(counts) <- paste0("sample_", seq_len(ncol(counts)))
samples <- data.frame(condition = factor(rep(c("control", "treated"), each = 6L)),
                      row.names = colnames(counts))
dds <- DESeqDataSetFromMatrix(counts, samples, ~ condition)
dds <- DESeq(dds, fitType = "mean", quiet = TRUE, parallel = FALSE)
result <- results(dds, contrast = c("condition", "treated", "control"))
stopifnot(nrow(result) == 120L, all(is.finite(result$log2FoldChange)),
          all(is.finite(result$pvalue)), all(result$pvalue >= 0 & result$pvalue <= 1))
packages <- as.data.frame(installed.packages()[, c("Package", "Version", "Built"), drop = FALSE])
report <- list(R = as.character(getRversion()), DESeq2 = as.character(packageVersion("DESeq2")),
               Bioconductor = paste(strsplit(as.character(packageVersion("BiocVersion")), "\\.")[[1]][1:2], collapse = "."),
               functional_fit = TRUE, installed_packages = packages)
cat(jsonlite::toJSON(report, auto_unbox = TRUE, dataframe = "rows", pretty = TRUE))
