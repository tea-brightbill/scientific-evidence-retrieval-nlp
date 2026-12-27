"""Construct text-only predictors on ordinary top-five and separate reference pairs."""
from common import *
from functools import lru_cache
import gc,psutil
@lru_cache(100000)
def rep(s):
    t=tokens(s);w=set(t)
    neg=bool(w & set('not no never neither nor failed fails lack lacks lacking absent absence without cannot unable unrelated negligible null non'.split()) or any(x.startswith('non-') for x in w))
    up=any(x.startswith(('increas','higher','more','positiv','enhanc','promot','elevat','improv','greater','activat','accelerat','induc','stronger','augment')) for x in w)
    dn=any(x.startswith(('decreas','lower','less','negativ','deplet','reduc','inhibit','suppress','attenuat','declin','weaker','fewer','impair','diminish','prevent')) for x in w)
    nums={x for x in w if x[:1].isdigit()}
    acro=set(re.findall(r'\b[A-Z][A-Z\d-]+\b',s))
    return t,w,set(zip(t,t[1:])),neg,up,dn,nums,acro
def cov(a,b):return len(a&b)/max(1,len(a))
def pair(c,s):
    t,w,h,n,u,d,m,a=rep(c)
    T,W,H,N,U,D,M,A=rep(s)
    return [len(t),len(T),cov(w,W),cov(W,w),cov(h,H),cov({i for i in w if len(i)>4},W),len(w&W),len(h&H),
      n,N,n!=N,n and N,u,d,U,D,(u and D) or (d and U),(u and U) or (d and D),u!=U,d!=D,
      len(m),len(M),cov(m,M),bool(m-M),bool(m and M and not m&M),len(a),cov(a,A),
      cov(set(zip(t,t[1:],t[2:])),set(zip(T,T[1:],T[2:])))]
def polar(c,ss,ix,scores):
    sub=scores[list(ix)]
    return np.array(pair(c,' '.join(ss[j] for j in sorted(ix)))+sub.max(0).tolist()+sub.mean(0).tolist(),float)
def make():
    t=time.perf_counter()
    db,C,D,S,Q,E,F=blocks()
    assert (R/'embeddings.json').exists()
    design={a['id']:a for a in load(R/'design.json')}
    retrieved=load(I/'R6.json')['rows']
    # Reference-only extras appended after ordinary candidates. Never passed to ordinary selection.
    pairs=[(c,d) for c in C for d in dict.fromkeys(retrieved[str(c)]['d'][:5]+design[c]['cited'])]
    ci={c:i for i,c in enumerate(C)};di={d:i for i,d in enumerate(D)}
    docs=[' '.join([D[i]]+S[i]) for i in D]
    sentences=[s for d in D for s in S[d]]
    off=np.cumsum([0]+[len(S[i]) for i in D])
    ii=np.array([ci[c] for c,d in pairs]);jj=np.array([di[d] for c,d in pairs])
    ptr=np.cumsum([0]+[len(S[d]) for c,d in pairs])
    si=np.repeat(ii,np.diff(ptr));sj=np.concatenate([np.arange(off[j],off[j+1]) for j in jj])
    def calc(texts,x,y,a,b):
        out=np.zeros((len(a),4))
        for col,name in enumerate(['overlap','word','bm25','dense']):
            if col<3:v,w=mat(texts,list(C.values()),name)
            for start in range(0,len(a),512):
                h=slice(start,start+512)
                if col<3:out[h,col]=np.asarray(v[b[h]].multiply(w[a[h]]).sum(1)).ravel()
                else:out[h,col]=np.einsum('ij,ij->i',x[b[h]],y[a[h]])
            if col<3:del v,w
            gc.collect()
        return out
    ds=calc(docs,E,Q,ii,jj);sc=calc(sentences,F,Q,si,sj)
    sf=[];gate=[]
    for j,(c,d) in enumerate(pairs):
        ss=S[d];n=len(ss);s=sc[ptr[j]:ptr[j+1]]
        order=np.argsort(np.argsort(-s,axis=0,kind='stable'),axis=0)
        for k,sen in enumerate(ss):
            sf.append(pair(C[c],sen)+[k/max(1,n-1),k==0,k==n-1,n]+list(s[k])+list(1/(1+order[k])))
        ix=np.argsort(-s[:,3],kind='stable')[:3]
        gate.append(np.r_[ds[j],s.max(0),s.mean(0),pair(C[c],D[d]),polar(C[c],ss,ix,s)])
    arrays=dict(pairs=pairs,sptr=ptr,scores=sc,sfeat=np.array(sf),gate=np.array(gate))
    np.savez(I/'features.npz',**arrays)
    profile=dict(seconds=time.perf_counter()-t,pairs=len(pairs),sentences=len(sf),gate_width=len(gate[0]),sentence_width=len(sf[0]),rss=psutil.Process().memory_info().rss)
    dump(R/'feature_cost.json',profile);print(profile)
if __name__=='__main__':make()

