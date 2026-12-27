# Independent, read-only audit from the accepted exports. Run at repository root.
# R 4.3.3 and jsonlite. No Python calls, fitting, sampling or retrieval.
options(warn=2)
readj <- function(n) jsonlite::fromJSON(paste0("results/",n,".json"),simplifyVector=FALSE)
tab <- function(n,where="exploratory") read.csv(file.path(where,paste0(n,".csv")),check.names=FALSE)
same <- function(a,b) {
  x <- as.numeric(unlist(a)); z <- as.numeric(unlist(b))
  if(length(x)!=length(z)||!all(is.na(x)==is.na(z))||any(abs(x-z)>1e-11,na.rm=TRUE))
       stop("Mismatch at ",deparse(sys.call(-1)[[1]])," ",paste(head(x),collapse=" ")," versus ",paste(head(z),collapse=" "))
}
# Read only the two required little-endian arrays from the original compressed NPZ.
pull <- function(n,dtype,len) {
  con <- unz("results/bootstrap.npz",paste0(n,".npy"),open="rb");on.exit(close(con))
  h <- readBin(con,"raw",8)
  stopifnot(identical(as.integer(h),c(147L,78L,85L,77L,80L,89L,1L,0L)))
  size <- readBin(con,"integer",1L,size=2,signed=FALSE,endian="little")
  header <- rawToChar(readBin(con,"raw",size))
  stopifnot(grepl(dtype,header,fixed=TRUE),grepl(if(n=="group_weights") "True" else "False",header,fixed=TRUE))
  x <- readBin(con,"integer",len,size=2L,signed=FALSE,endian="little")
  stopifnot(length(x)==len)
  x
}
ids16 <- matrix(pull("ids","<i8",1200),ncol=4,byrow=TRUE)
stopifnot(all(ids16[,-1]==0))
ids <- as.character(ids16[,1])
w <- matrix(pull("group_weights","<u2",600000),nrow=2000,byrow=FALSE)
D <- Filter(function(x) x$split=="dev",readj("design"))
names(D) <- vapply(D,function(x) as.character(x$id),"")
P <- readj("predictions");stopifnot(setequal(names(P),ids),setequal(names(D),ids),!anyDuplicated(ids))
D <- D[ids]; P <- P[ids]
block <- sapply(D,function(x)x$group)
stopifnot(length(unique(block))==247,all(rowSums(w[,!duplicated(block)])==247))
for(ix in split(seq_along(ids),block)) if(length(ix)>1)
    for(i in ix[-1]) stopifnot(all(w[,i]==w[,ix[1]]))
L <- c("SUPPORT","CONTRADICT","NEI")
y <- match(sapply(D,function(x)x$label),L)
nref <- sapply(D,function(x)length(x$gold));stopifnot(sum(nref)==209)
# Choose the document from the maximum of the first five stored gate scores.
doc <- lapply(P,function(x)x$docs[[which.max(sapply(x$docs[1:5],function(b)b$g))]])
eligible <- mapply(function(x,b) {
   sets <- x$gold[[as.character(b$doc)]]
   ix <- head(unlist(b$ranks[[5]]),3)
   any(vapply(sets,function(z)all(unlist(z)%in%ix),TRUE))
},D,doc)
C <- readj("calibration")
G <- sapply(doc,function(b)b$g); H <- sapply(doc,function(b)b$l)
probs <- function(g,h){
   # Normalize the two signed odds relative to the probability of NEI.
   M <- cbind(exp(g)*plogis(h),exp(g)*plogis(-h),1)
   M/rowSums(M)
}
map <- function(x,k) x*C$cal[[k]][[1]]+C$cal[[k]][[2]]
p <- list(raw=probs(G,H),calibrated=probs(map(G,"gate"),map(H,"sign")))
for(k in names(p)) same(p[[k]],do.call(rbind,lapply(P,function(a)unlist(a[[if(k=="raw")"raw" else "p"]]))))
action <- lapply(p,function(x)max.col(x,ties.method="first"))
decision <- tab("decisions")
stopifnot(all(as.character(decision$id)==ids),all(decision$reference==L[y]),all(decision$raw==L[action$raw]),
          all(decision$calibrated==L[action$calibrated]))
same(decision$document,sapply(doc,function(b)b$doc));same(decision$complete,eligible)
makeM <- function(a,b) table(factor(a,levels=1:3),factor(b,levels=1:3))
for(k in names(p)) {
  j <- action[[k]];pr <- p[[k]];M <- makeM(y,j)
  z <- diag(M);actual <- rowSums(M);returned <- colSums(M)
  F <- z/((actual+returned)/2)
  x <- tab("confusion");same(as.matrix(x[x$rule==k,L]),M)
  x <- tab("classes");v <- x[x$rule==k,]
  same(v$precision,z/returned);same(v$recall,z/actual);same(v$f1,F)
  x <- tab("performance");v <- x[x$rule==k,]
  same(v$macro_f1,mean(F));same(v$accuracy,sum(z)/sum(M))
  same(v$brier,mean(rowSums(pr^2)+1-2*pr[cbind(seq_along(y),y)]))
  same(v$logloss,mean(log(1/pr[cbind(seq_along(y),y)])))
  h <- j==y & eligible;nr <- sum(j!=3)
  same(v$signed,nr);same(v$joint_support,sum(h&y==1));same(v$joint_contradict,sum(h&y==2))
  same(v$joint_rate,mean(h[y!=3]));same(v$strict_accuracy,mean(h|(j==3&y==3)))
  same(c(v$joint_precision,v$joint_recall,v$joint_f1),c(sum(h)/nr,sum(h)/sum(nref),2*sum(h)/(nr+sum(nref))))
  same(decision[[paste0("joint_",k)]],h)
  x <- tab("upstream");same(x[x$rule==k,c("precision","recall","f1")],c(v$joint_precision,v$joint_recall,v$joint_f1))
  cat(k,"correct",sum(z),"signed",nr,"joint",sum(h),"strict",sum(h|(j==3&y==3)),"\n")
}
T <- tab("transitions");B <- tab("changes")
for(f in c(L,"ALL")) {
  sel <- L[y]==f|f=="ALL"
  r <- action$raw[sel];s <- action$calibrated[sel];a <- y[sel]
  u <- r==a;v <- s==a
  same(as.matrix(T[T$reference==f,L]),makeM(r,s))
  same(B[B$reference==f,-1],c(length(a),sum(u&v),sum(u&!v),sum(!u&v),sum(!u&!v&r!=s),
     sum(!u&!v&r==s),sum(r!=s),sum(r==1&s==2),sum(r==2&s==1),sum(s==3&r!=3),sum(r==3&s!=3),sum((s==3)!=(r==3))))
}
S <- tab("selective_by_class")
for(i in seq_len(nrow(S))) {
  v <- S[i,];ix <- which(L[y]==v$reference);t <- C$threshold[[as.character(v$nominal)]]
  keep <- ix[apply(p$calibrated[ix,],1,max)>=t]
  r <- action$calibrated[keep];h <- r==y[keep]
  same(v[,c(2,4:14)],c(t,length(ix),length(keep),length(ix)-length(keep),length(keep)/length(ix),tabulate(r,3),sum(h),
     mean(h),sum(h)/length(ix),if(v$reference=="NEI") NA else sum(h&eligible[keep])))
}
# Re-create empirical samples via index replication instead of weighted products.
scores <- function(ix,k) {
  b <- action[[k]][ix];a <- y[ix];hits <- sum(b==a & eligible[ix])
  M <- makeM(a,b);tp <- diag(M)
  c(joint_f1=hits/mean(c(sum(b!=3),sum(nref[ix]))),joint_rate=hits/sum(a!=3),
    contradiction_recall=mean(b[a==2]==2),macro_f1=mean(2*tp/(rowSums(M)+colSums(M))),accuracy=mean(b==a))
}
diffs <- function(ix)scores(ix,"calibrated")-scores(ix,"raw")
Z <- t(vapply(seq_len(nrow(w)),function(i)diffs(rep(seq_along(y),times=w[i,])),numeric(5)))
E <- tab("paired_draws")
same(Z,as.matrix(E[,-1]))
ci <- tab("paired_intervals");same(ci$difference,diffs(seq_along(y)))
for(j in seq_len(5)) {
  same(ci$undefined[j],sum(!is.finite(Z[,j])))
  same(c(ci$lower[j],ci$upper[j]),quantile(Z[,j],c(.025,.975),na.rm=TRUE,type=7))
}
R <- tab("retrieval_by_claim","results");s <- R[R$method=="R6",];u <- R[R$method=="R2",]
delta <- s$recall5-u$recall5[match(s$id,u$id)]
Q <- tab("pipeline","results");failed <- subset(Q,!is.na(success)&success==0)
same(tab("context")[1,1:6],c(sum(delta>0),sum(delta==0),sum(delta<0),nrow(failed),sum(failed$hit),mean(failed$hit)))
cat("Transitions, 12 selective strata, frozen evidence, classification and probability metrics agree.\n")
cat("All 10,000 paired deltas and five percentile intervals agree. Undefined",sum(!is.finite(Z)),"\n")
cat("Independent R audit passed. R",as.character(getRversion()),"jsonlite",as.character(packageVersion("jsonlite")),"\n")
