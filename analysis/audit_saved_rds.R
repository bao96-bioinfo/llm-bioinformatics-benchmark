# Independent inspection of saved model objects; no refits and no model calls.
suppressPackageStartupMessages(library(DESeq2))
args<-commandArgs(TRUE); manifest<-read.delim(args[1],check.names=FALSE,stringsAsFactors=FALSE)
out<-args[2];dir.create(out,recursive=TRUE,showWarnings=FALSE)
cache<-new.env();records<-list()
for(i in seq_len(nrow(manifest))){
 m<-manifest[i,]; if(!exists(m$study_id,cache,inherits=FALSE)){
  z<-read.delim(m$counts_path,check.names=FALSE,stringsAsFactors=FALSE);rownames(z)<-z[[1]];z<-as.matrix(z[,-1,drop=FALSE]);assign(m$study_id,z,cache)
 }
 source<-get(m$study_id,cache);r<-list(episode_id=m$episode_id,study_id=m$study_id,rds_path=m$rds_path,object_class=NA_character_,n_features=NA_integer_,n_samples=NA_integer_,all_samples_match=NA,counts_match_input=NA,design=NA_character_,error=NA_character_)
 tryCatch({x<-readRDS(m$rds_path);r$object_class<-paste(class(x),collapse=';')
  if(inherits(x,'DESeqDataSet')){
   cm<-counts(x);r$n_features<-nrow(cm);r$n_samples<-ncol(cm);r$all_samples_match<-setequal(colnames(cm),colnames(source));r$design<-paste(deparse(design(x)),collapse=' ')
   r$counts_match_input<-all(rownames(cm)%in%rownames(source))&&all(colnames(cm)%in%colnames(source))&&all(cm==source[rownames(cm),colnames(cm),drop=FALSE])
  }
 },error=function(e)r$error<<-conditionMessage(e));records[[i]]<-as.data.frame(r,stringsAsFactors=FALSE)
}
write.table(do.call(rbind,records),file=file.path(out,'objects.tsv'),sep='\t',quote=FALSE,row.names=FALSE,na='NA')
capture.output(sessionInfo(),file=file.path(out,'sessionInfo.txt'))
