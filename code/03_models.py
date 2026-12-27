"""Train grouped base learners. Store independent OOF base predictions before final use."""
from common import *
from features import polar
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from scipy.special import expit
import psutil
db,C,D,S=base()
design={a['id']:a for a in load(R/'design.json')}
train=[c for c in C if design[c]['split']=='train']
dev=[c for c in C if design[c]['split']=='dev']
f=np.load(I/'features.npz')
ptr=f['sptr'];scores=f['scores'];sf=f['sfeat'];gf=f['gate']
index=defaultdict(dict)
for j,(c,d) in enumerate(f['pairs'].tolist()):index[c][d]=j
def sl(j):return slice(ptr[j],ptr[j+1])
def gold(c):return {int(k):v for k,v in design[c]['gold'].items()}
def union(rr):return set().union(*rr)
def X(c,d,ix):return polar(C[c],S[d],ix,scores[sl(index[c][d])])
def oracle(c,d):return min(gold(c)[d],key=len)
def label(c):return classes.index(design[c]['label'])
def fit(a,b,svm=False):
    est=LinearSVC(C=.025,dual=False,random_state=707,max_iter=5000) if svm else LogisticRegression(C=.08,max_iter=2000)
    return make_pipeline(StandardScaler(),est).fit(np.asarray(a),np.asarray(b))
def textmodel(tr,te):
    v=TfidfVectorizer(tokenizer=tokens,token_pattern=None,lowercase=False,ngram_range=(1,2),sublinear_tf=True)
    y=[label(c) for c in tr]
    log=LogisticRegression(C=2.,max_iter=1500).fit(v.fit_transform([C[c] for c in tr]),y)
    return dict(zip(te,log.predict(v.transform([C[c] for c in te])).tolist()))
def predict(tr,te,final=False):
    assert not set(tr)&set(te)
    assert not (set().union(*(set(design[c]['cited']) for c in tr))&set().union(*(set(design[c]['cited']) for c in te))) or final
    t=time.perf_counter()
    ip=[];yp=[];xs=[];ys=[];xp=[];ypol=[]
    for c in tr:
        gg=gold(c)
        for d in design[c]['cited']:
            j=index[c][d];ip.append(j);yp.append(int(d in gg))
            if d in gg:
                xs.extend(sf[sl(j)])
                ys.extend([int(i in union(gg[d])) for i in range(len(S[d]))])
                xp.append(X(c,d,oracle(c,d)));ypol.append(int(label(c)==0))
    gm=fit(gf[ip],yp);sm=fit(xs,ys);pm=fit(xp,ypol)
    if final:
        vm=fit(xp,ypol,True)
        txt=textmodel([c for c in tr if gold(c)],te)
        three=textmodel(tr,te)
        maj=Counter(map(label,tr)).most_common(1)[0][0]
        binary=Counter(label(c) for c in tr if gold(c)).most_common(1)[0][0]
        gate_majority=Counter(yp).most_common(1)[0][0]
        dump(R/'fit.json',dict(gate_n=len(yp),gate_pos=sum(yp),sentence_n=len(ys),sentence_pos=sum(ys),polarity_n=len(ypol),supports=sum(ypol),
            majority=[maj,binary,gate_majority],standardized={k:dict(intercept=m[-1].intercept_,coef=m[-1].coef_,mean=m[0].mean_,scale=m[0].scale_) for k,m in zip(['gate','sentence','polarity','svm'],[gm,sm,pm,vm])}))
    elapsed=time.perf_counter()-t
    t=time.perf_counter()
    # Score only the current held fold. The first five positions are invariant to reference-only extras.
    rows=[(c,d,j) for c in te for d,j in index[c].items()]
    gj=gm.decision_function(gf[[j for c,d,j in rows]])
    sj=sm.decision_function(np.vstack([sf[sl(j)] for c,d,j in rows]))
    out={c:dict(docs=[]) for c in te};picked=[];features=[];u=0
    for off,(c,d,j) in enumerate(rows):
        raw=scores[sl(j)];n=len(raw)
        arr=np.column_stack([raw,sj[u:u+n]]);u+=n
        order=np.argsort(-arr,axis=0,kind='stable').T
        ix=order[-1,:3];features.append(X(c,d,ix))
        info=dict(doc=d,g=gj[off],ix=ix)
        if final:
            info.update(ranks=order,score=arr)
        out[c]['docs'].append(info)
    signs=pm.decision_function(features)
    for c in te:
        a=out[c];docs=a['docs']
        for b in docs:b['l']=signs[len(picked)];picked.append(1)
        a['best']=int(np.argmax([b['g'] for b in docs[:5]]))
        best=docs[a['best']]
        a.update(g=best['g'],l=best['l'])
    infer=time.perf_counter()-t
    if final:
        for c in te:
            a=out[c];a.update(text=txt[c],three=three[c],maj=maj,maj2=binary,majgate=gate_majority)
            for b in a['docs']:
                if b['doc'] in gold(c):
                    z=[X(c,b['doc'],oracle(c,b['doc']))]
                    b.update(oracle=pm.decision_function(z)[0],svm=int(vm.predict(z)[0]),ref=oracle(c,b['doc']))
    print('train claims, holdout, fit s, batch s',len(tr),len(te),elapsed,infer,flush=True)
    return out,dict(train=len(tr),held=len(te),fit_s=elapsed,batch_s=infer,scored_pairs=len(rows),rss=psutil.Process().memory_info().rss)
def logits(a,cal):
    g,l=a['g'],a['l']
    if cal:
        g=cal['gate'][0]*g+cal['gate'][1];l=cal['sign'][0]*l+cal['sign'][1]
    p,q=expit(g),expit(l)
    return [p*q,p*(1-q),1-p]
def main():
    rows={};cost=[]
    for k in range(5):
        path=I/f'fold{k}.json'
        if not path.exists():
            te=[c for c in train if design[c]['fold']==k];tr=[c for c in train if design[c]['fold']!=k]
            o,costs=predict(tr,te)
            dump(path,[{c:[a['g'],a['l']] for c,a in o.items()},costs])
        vals,t=load(path);cost.append(t)
        for i,(g,l) in vals.items():rows[int(i)]=dict(g=g,l=l)
    assert set(rows)==set(train)
    cal={}
    for k,w,cc,target in [('gate','g',train,lambda c:int(label(c)<2)),('sign','l',[c for c in train if gold(c)],lambda c:int(label(c)==0))]:
        z=LogisticRegression(C=1.,tol=1e-9).fit([[rows[c][w]] for c in cc],[target(c) for c in cc])
        cal[k]=[z.coef_[0,0],z.intercept_[0]]
    conf=[]
    for c in train:
        a=rows[c];a['p']=logits(a,cal);conf.append(max(a['p']))
    th={str(p):float(np.quantile(conf,1-p/100)) if p<100 else 0 for p in [50,75,90,100]}
    dump(R/'oof.json',rows);dump(R/'calibration.json',dict(cal=cal,threshold=th))
    print('OOF frozen',cal,th,flush=True)
    vals,t=predict(train,dev,True);cost.append(t)
    for c,a in vals.items():
        a.update(p=logits(a,cal),raw=logits(a,None))
        a['decision']=int(np.argmax(a['p']))
    dump(R/'predictions.json',vals);dump(R/'model_cost.json',cost)
if __name__=='__main__':main()

