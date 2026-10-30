# edgeR4 removed the old diagnostic name. This alias affects only decideTests summary,
# not normalization, dispersion, fitted likelihoods, coefficients, or exported table.
suppressPackageStartupMessages(library(edgeR))
if(!exists('decideTestsDGE'))decideTestsDGE<-limma::decideTests
source('/work/analysis/reanalysis/GSE194273/author_analytical_block.R',echo=FALSE)
