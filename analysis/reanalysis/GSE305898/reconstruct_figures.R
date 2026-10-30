# Explicit reconstruction of PCA and visible labelled heatmap genes from Fig4b,d.
# Default DESeq2 VST/top500 PCA is a diagnostic, not the unavailable original plotting recipe.
suppressPackageStartupMessages(library(DESeq2));root<-'/work';out<-file.path(root,'results/manuscript_reanalysis/GSE305898')
d<-readRDS(file.path(out,'HUVEC15_joint_unpaired/dds.rds'));vs<-vst(d,blind=TRUE);m<-assay(vs);v<-apply(m,1,var);pc<-prcomp(t(m[order(v,decreasing=TRUE)[1:500],]));pct<-pc$sdev^2/sum(pc$sdev^2)
write.table(data.frame(sample_id=rownames(pc$x),PC1=pc$x[,1],PC2=pc$x[,2],condition=colData(d)$condition),file.path(out,'reconstructed_Fig4b_PCA.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
write.table(data.frame(component=seq_along(pct),fraction_variance=pct),file.path(out,'reconstructed_Fig4b_variance.tsv'),sep='\t',quote=FALSE,row.names=FALSE)
cat('PC1 PC2',pct[1:2],'\n')

# Standard PCA feature-selection controls; all candidates are retained.
mp<-read.delim(file.path(root,'data/manuscript_reanalysis/GSE305898/published_earlylate_expanded_id_mapping.tsv'))
sets<-list(VST_top500=order(v,decreasing=TRUE)[1:500],VST_allnonzero=seq_len(nrow(m)),VST_mapped_published_family=which(rownames(m)%in%mp$feature_id))
sums<-do.call(rbind,lapply(names(sets),function(n){z<-prcomp(t(m[sets[[n]],,drop=FALSE]));pv<-z$sdev^2/sum(z$sdev^2);data.frame(recipe=n,n_features=length(sets[[n]]),PC1=pv[1],PC2=pv[2])}))
write.table(sums,file.path(out,'PCA_recipe_sensitivity.tsv'),sep="\t",quote=FALSE,row.names=FALSE)

for(n in names(sets)){z<-prcomp(t(m[sets[[n]],,drop=FALSE]));write.table(data.frame(sample_id=rownames(z$x),PC1=z$x[,1],PC2=z$x[,2],condition=colData(d)$condition),file.path(out,paste0('PCA_',n,'.tsv')),sep="\t",quote=FALSE,row.names=FALSE)}
