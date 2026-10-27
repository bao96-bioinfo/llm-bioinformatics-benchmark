if (getRversion() < "4.5.0" || getRversion() >= "4.6.0") stop("R 4.5 is required")
options(repos = c(CRAN = "https://cloud.r-project.org"), Ncpus = 2L)
if (!requireNamespace("BiocManager", quietly = TRUE)) install.packages("BiocManager")
packages <- c("BiocVersion", "BiocGenerics", "Biobase", "BiocParallel", "matrixStats",
              "locfit", "ggplot2", "Rcpp", "RcppArmadillo", "MatrixGenerics", "S4Vectors",
              "IRanges", "GenomicRanges", "SummarizedExperiment", "jsonlite")
BiocManager::install(packages, version = "3.22", ask = FALSE, update = FALSE,
                     dependencies = NA, Ncpus = 2L)
install.packages("/tmp/DESeq2_1.50.2.tar.gz", repos = NULL, type = "source")
stopifnot(as.character(packageVersion("DESeq2")) == "1.50.2")
stopifnot(startsWith(as.character(packageVersion("BiocVersion")), "3.22."))
stopifnot(requireNamespace("jsonlite", quietly = TRUE))
