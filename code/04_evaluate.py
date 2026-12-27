"""No optimization in this program. References enter only for scoring."""
from common import *
from features import rep,cov
from sklearn.metrics import confusion_matrix,precision_recall_fscore_support,log_loss
import pandas as pd
def tab(name,rows):
    pd.DataFrame(rows).to_csv(R/(name+'.csv'),index=False,float_format='%.13g',lineterminator='\n')
def prf(n,m,h):
    return dict(predicted=n,reference=m,correct=h,precision=h/max(1,n),recall=h/max(1,m),f1=2*h/max(1,n+m))
db,C,D,S=base()
design={a['id']:a for a in load(R/'design.json') if a['split']=='dev'}
pred={int(c):a for c,a in load(R/'predictions.json').items()}
ranks=load(R/'rankings.json')
ids=sorted(pred);K=[1,3,5,10,20]
g={c:{int(d):rr for d,rr in a['gold'].items()} for c,a in design.items()}
pos=[c for c in ids if g[c]]
assert len(pos)==188 and len(ids)==300
ref={c:classes.index(a['label']) for c,a in design.items()}
thresholds=load(R/'calibration.json')['threshold']
def mean(x):return float(np.mean(list(x)))
def win(rr,ix):return any(set(r)<=set(ix) for r in rr)
def present(rr):return set().union(*rr)
def minsize(c):return min(len(ix) for r in g[c].values() for ix in r)
def sign(b):return 0 if b>=0 else 1
def best(c):return pred[c]['docs'][pred[c]['best']]
def complete(c,b):return win(g[c].get(b['doc'],[]),b['ix'])
def subgroup(c):return 'linked' if design[c]['bridge'] else 'disjoint'
def macro(r,k):
    a=np.array(r);x=int(sum(a<=k))
    return dict(recall=x/len(a),hit=int(x>0),all_found=int(x==len(a)),ndcg=(1/np.log2(a[a<=k]+1)).sum()/(1/np.log2(np.arange(min(k,len(a)))+2)).sum())
summary=[];unit=[];lookup={}
for model,rows in ranks.items():
    for c in pos:
        r=sorted(rows[str(c)]['g'].values())
        assert len(r)==len(g[c])
        row=dict(id=c,method=model,rr=1/min(r),ap=mean((i+1)/v for i,v in enumerate(r)))
        for k in K:
            row.update({n+str(k):x for n,x in macro(r,k).items()})
        unit.append(row);lookup[c,model]=row
    for cohort,cc in [('all',pos)]+[(s,[c for c in pos if subgroup(c)==s]) for s in ['disjoint','linked']]:
        for k in K:
            z=[lookup[c,model] for c in cc]
            summary.append(dict(method=model,cohort=cohort,n=len(z),k=k,**{n:mean(row[n+str(k)] for row in z) for n in ['recall','hit','all_found','ndcg']},
             mrr=mean(a['rr'] for a in z),map=mean(a['ap'] for a in z)))
tab('retrieval',summary);tab('retrieval_by_claim',unit)
names=['Overlap','TFIDF','BM25','MiniLM','Logistic']
local=[]
for mode in ['oracle','top5']:
    for method,name in enumerate(names):
        for k in [1,2,3]:
            found=[];hits=guesses=truth=0;first=[];ndoc=0
            for c in pos:
                ok=False
                truth+=sum(len(present(rr)) for rr in g[c].values())
                for j,b in enumerate(pred[c]['docs']):
                    d=b['doc'];rr=g[c].get(d,[])
                    if not (rr if mode=='oracle' else j<5):continue
                    ix=b['ranks'][method]
                    guesses+=len(ix[:k]);hits+=len(present(rr)&set(ix[:k]))
                    if rr:
                        ndoc+=int(win(rr,ix[:k]))
                        first.append(min(ix.index(i) for i in present(rr))+1)
                    ok=ok or win(rr,ix[:k])
                found.append(ok)
            single=[i for i,c in enumerate(pos) if minsize(c)==1]
            multi=[i for i,c in enumerate(pos) if minsize(c)>1]
            local.append(dict(mode=mode,method=name,k=k,**prf(guesses,truth,hits),claims_complete=sum(found),rate=mean(found),single=sum(found[i] for i in single),
               single_n=len(single),multi=sum(found[i] for i in multi),multi_n=len(multi),doc_complete=ndoc,observed_gold=len(first),mean_first=mean(first)))
tab('sentences',local)
cls=[]
def classification(task,name,y,p,L):
    a=confusion_matrix(y,p,labels=range(len(L)))
    prec,rec,f1,n=precision_recall_fscore_support(y,p,labels=range(len(L)),zero_division=0)
    cls.append(dict(task=task,name=name,classes=L,n=len(y),matrix=a,precision=prec,recall=rec,f1=f1,support=n,macro=mean(f1),micro=a.trace()/a.sum(),accuracy=a.trace()/a.sum()))
pair=[(c,b) for c in pos for b in pred[c]['docs'] if b['doc'] in g[c]]
cit=[(c,b) for c in ids for b in pred[c]['docs'] if b['doc'] in design[c]['cited']]
assert len(pair)==209 and len(cit)==339
for key in ['majority','claim','logistic','svm','selected']:
    classification('polarity',key,[ref[c] for c,b in pair],[dict(majority=pred[c]['maj2'],claim=pred[c]['text'],logistic=sign(b['oracle']),svm=1-b['svm'],selected=sign(b['l']))[key] for c,b in pair],classes[:2])
for k in ['majority','logistic']:
    classification('citation',k,[int(b['doc'] in g[c]) for c,b in cit],[int(b['g']>=0) if k=='logistic' else pred[c]['majgate'] for c,b in cit],['unmarked','annotated'])
for k in ['majority','claim','raw','calibrated']:
    classification('state',k,[ref[c] for c in ids],[dict(majority=pred[c]['maj'],claim=pred[c]['three'],raw=int(np.argmax(pred[c]['raw'])),calibrated=pred[c]['decision'])[k] for c in ids],classes)
dump(R/'classification.json',cls)
pp=[];off=Counter()
stages=['retrieval','selection','candidate','NEI','polarity','success']
for c in ids:
    a=pred[c];b=best(c);p=a['decision'];y=ref[c]
    z=a['docs'][:5];docs=[item for item in a['docs'] if item['doc'] in g[c]]
    ret=[item for item in z if item['doc'] in g[c]]
    ok=[item for item in ret if complete(c,item)]
    assert [item['doc'] for item in z]==ranks['R6'][str(c)]['d'][:5]
    assert len(docs)==len(g[c])
    stage=('no_annotation' if not g[c] else stages[0] if not ret else stages[1] if not ok else stages[2] if not complete(c,b)
          else stages[3] if p==2 else stages[4] if p!=y else stages[5])
    doc=b['doc'];rr=g[c].get(doc,[]);ix=b['ix']
    if p!=2:
        off['docs']+=1;off['sent']+=len(ix)
        off['label']+=int(bool(rr) and p==y)
        off['joint']+=int(stage=='success')
        credit=sum(len(r) for r in rr if set(r)<=set(ix))
        off['selection']+=credit;off['signed']+=credit*int(p==y)
    t,w,h,n,u,d,m,A=rep(C[c]);T,W,H,N,U,B,M,ac=rep(' '.join(S[doc][i] for i in ix))
    grounded=int(stage=='success' or p==y==2)
    row=dict(id=c,group=design[c]['group'],stratum=subgroup(c),y=y,pred=p,confidence=max(a['p']),correct=int(y==p),grounded=grounded,
             stage=stage,document=doc,chosen_rank=a['best']+1,chosen_gold=int(bool(rr)),chosen_complete=int(complete(c,b)),
             negation=int(n),direction=int(u or d),numeric=int(bool(m)),acronym=int(bool(A)),numeric_mismatch=int(bool(m and M and not m&M)),
             opposed=int((u and B) or (d and U)),high_overlap=int(cov(w,W)>=.65),contradict_overlap=int(y==1 and cov(w,W)>=.65),
             multi=int(bool(g[c]) and minsize(c)>1),high=int(max(a['p'])>=thresholds['50']))
    if g[c]:
        row.update(hit=int(bool(ret)),localized=int(bool(ok)),A=int(any(sign(v['oracle'])==y for v in docs)),
         B=int(any(complete(c,v) and sign(v['l'])==y for v in docs)),
         C=int(any(sign(v['oracle'])==y for v in ret)),D=int(any(sign(v['l'])==y for v in ok)),
         success=int(stage=='success'),any_signed=int(any(sign(v['l'])==y for v in ret)),emitted_correct_doc=int(p==y and bool(rr)),
         oracle_share=mean(sign(v['oracle'])==y for v in docs))
    pp.append(row)
tab('pipeline',pp);lu={r['id']:r for r in pp}
official={k:prf(off['docs'] if k.startswith('abstract') else off['sent'],len(pair) if k.startswith('abstract') else sum(len(present(rr)) for c in pos for rr in g[c].values()),off[n]) for k,n in zip(
 ['abstract_label','abstract_rationalized','sentence_selection','sentence_label'],['label','joint','selection','signed'])}
dump(R/'official.json',official)
decomp=[]
for tag in ['all','disjoint','linked']:
    sub=[a for a in pp if tag=='all' or a['stratum']==tag];p=[a for a in sub if a['y']!=2]
    decomp.append(dict(stratum=tag,n=len(sub),positive=len(p),accuracy=mean(a['correct'] for a in sub),grounded=mean(a['grounded'] for a in sub),
      **{k:sum(a[k] for a in p) for k in ['hit','localized','A','B','C','D','any_signed','emitted_correct_doc','correct']},
      **{k:sum(a['stage']==k for a in p) for k in stages}))
tab('decomposition',decomp)
flags=[]
for field in ['negation','direction','numeric','acronym','numeric_mismatch','opposed','high_overlap','contradict_overlap','multi']:
    for val in [0,1]:
        s=[r for r in pp if r['y']<2 and r[field]==val]
        flags.append(dict(flag=field,value=val,n=len(s),**{key:sum(a['stage']==key for a in s) for key in stages},
              correct=sum(a['correct'] for a in s),high=sum(a['high'] for a in s)))
tab('taxonomy',flags)
rel=[];calib=[];select=[];risk=[]
Y=np.array([ref[c] for c in ids])
for name in ['raw','p']:
    prob=np.array([pred[c][name] for c in ids])
    hot=np.eye(3)[Y];guess=prob.argmax(1);conf=prob.max(1);correct=guess==Y
    order=np.lexsort((ids,-conf))
    r=np.cumsum(~correct[order])/np.arange(1,len(ids)+1)
    for i,j in enumerate(order):
        risk.append(dict(model=name,id=ids[j],rank=i+1,confidence=conf[j],coverage=(i+1)/len(ids),risk=r[i]))
    for k,key in enumerate(classes+['maximum']):
        score=prob[:,k] if k!=3 else conf
        outcome=hot[:,k] if k!=3 else correct
        bins=np.minimum(9,(score*10).astype(int))
        gap=0
        for j in sorted(set(bins)):
            sel=bins==j;avg=score[sel].mean();frac=outcome[sel].mean()
            gap+=sel.mean()*abs(avg-frac)
            rel.append(dict(model=name,target=key,bin10=j,n=sel.sum(),predicted=avg,observed=frac))
        calib.append(dict(model=name,target=key,ece=gap,brier=((score-outcome)**2).mean() if k!=3 else ((prob-hot)**2).sum(1).mean(),
           logloss=log_loss(Y,prob,labels=[0,1,2]) if k==3 else None,aurc=r.mean() if k==3 else None))
for k,t in thresholds.items():
    a=[r for r in pp if r['confidence']>=t];w=[r for r in pp if r['confidence']<t]
    s=[r for r in a if r['y']<2]
    select.append(dict(target=k,threshold=t,n=len(a),coverage=len(a)/len(ids),withheld=len(w),**{'withheld_'+label:sum(r['y']==j for r in w) for j,label in enumerate(classes)},
       accuracy=mean(r['correct'] for r in a),grounded=mean(r['grounded'] for r in a),
       positive=len(s),joint=sum(r['success'] for r in s),miss=sum(r['stage']=='retrieval' for r in s),wrong_after_miss=sum(r['stage']=='retrieval' and not r['correct'] for r in s),
       signed=sum(r['pred']!=2 for r in a),unmarked_selected=sum(r['pred']!=2 and not r['chosen_gold'] for r in a)))
tab('reliability',rel);tab('calibration',calib);tab('risk',risk);tab('selective',select)
# Each resampling draw weights whole development components. Same counts for every contrast.
rng=np.random.default_rng(70707)
blocks=np.array([lu[c]['group'] for c in ids])
out=[];draws={}
def arr(h):return np.array([h(c) for c in ids],float)
valid=arr(lambda c:ref[c]<2)
def resample(label,z):
    n=max(z)+1;w=rng.multinomial(n,np.full(n,1/n),2000)[:,z]
    draws[label+'_weights']=w.astype('uint16')
    def boot(k,v,d=valid):
        a=w@v/(w@d)
        est=sum(v)/sum(d)
        lo,hi=np.quantile(a,[.025,.975]);draws[label+'_'+k]=a
        out.append(dict(sample=label,metric=k,estimate=est,lo=lo,hi=hi))
    def recall(k):return arr(lambda c:lookup[c,k]['recall5'] if g[c] else 0)
    def field(k):return arr(lambda c:lu[c].get(k,0))
    boot('R6_minus_R2',recall('R6')-recall('R2'))
    if label=='claim':return
    boot('R6_minus_R5',recall('R6')-recall('R5'))
    for k in ranks:boot(k,recall(k))
    for k in ['hit','localized','A','B','C','D','success']:boot(k,field(k))
    for k in ['B','C','D','success']:boot(k+'_minus_A',field(k)-field('A'))
    boot('accuracy',field('correct'),np.ones(len(ids)))
    boot('strict',field('grounded'),np.ones(len(ids)))
    boot('versus_claim',field('correct')-arr(lambda c:ref[c]==pred[c]['three']),np.ones(len(ids)))
    boot('accepted50',field('correct')*field('high'),field('high'))
    boot('polarity',arr(lambda c:sum(sign(b['oracle'])==ref[c] for b in pred[c]['docs'] if 'oracle' in b)),arr(lambda c:len(g[c])))
    boot('official_joint_f1',2*field('success'),arr(lambda c:len(g[c])+(pred[c]['decision']!=2)))
resample('group',blocks);resample('claim',np.arange(len(ids)))
tab('intervals',out);np.savez_compressed(R/'bootstrap.npz',ids=ids,**draws)
with db:
    db.executemany('insert or replace into prediction values (?,?,?,?,?,?)',[(r['id'],classes[r['pred']],*pred[r['id']]['p'],r['stage']) for r in pp])
    for k,items in [('retrieval',summary),('sentences',local),('classification',cls),('decomposition',decomp),('official',[official]),('selective',select),('intervals',out)]:
        for j,v in enumerate(items):
            db.execute('insert or replace into performance values (?,?,?)',(k,str(j),json.dumps(v,default=lambda x:x.tolist())))
assert not db.execute('pragma foreign_key_check').fetchall()
print('SQLite',db.execute('pragma integrity_check').fetchone(),db.execute('select count(*) from performance').fetchone())
print('primary',out[0]);print('pipeline',decomp[0]);print(official)

