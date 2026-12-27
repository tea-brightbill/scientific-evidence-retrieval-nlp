"""Post-result exploratory analysis. Run from the repository root.
Only reads accepted outputs. No training, tuning, text processing or retrieval.
Use --check to compare in memory with existing extension tables.
"""
import csv, json, math, sys
from pathlib import Path
from collections import Counter
import numpy as np
if not __debug__:raise RuntimeError('Assertions must be enabled')
R=Path('results');E=Path('exploratory')
check='--check' in sys.argv
if not check:E.mkdir(exist_ok=True)
def obj(k):return json.loads((R/(k+'.json')).read_text(encoding='utf8'))
def rows(k):return list(csv.DictReader((R/(k+'.csv')).open(encoding='utf8')))
def compare(a,b):
    np.testing.assert_allclose(a,b,atol=5e-12,rtol=5e-12,equal_nan=True)
def save(k,data):
    f=E/(k+'.csv')
    if check:
        with f.open(encoding='utf8') as stream:old=list(csv.DictReader(stream))
        assert len(old)==len(data),k
        for a,b in zip(old,data):
            assert a.keys()==b.keys()
            for t,v in b.items():
                if isinstance(v,str) or v is None:assert a[t]==('' if v is None else v),(k,t)
                else:assert math.isclose(float(a[t]),v,rel_tol=1e-11,abs_tol=1e-12),(k,t)
    else:
        with f.open('w',encoding='utf8',newline='') as stream:
            w=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n')
            w.writeheader();w.writerows(data)
L=['SUPPORT','CONTRADICT','NEI']
design={v['id']:v for v in obj('design') if v['split']=='dev'}
pred={int(i):v for i,v in obj('predictions').items()}
assert set(design)==set(pred)
cfg=obj('calibration')
with np.load(R/'bootstrap.npz',allow_pickle=False) as z:
    ids=z['ids'].tolist();W=z['group_weights'].astype(float)
assert len(ids)==len(set(ids))==300 and set(ids)==set(pred)
groups=np.array([design[i]['group'] for i in ids])
_,idx,inv=np.unique(groups,return_index=True,return_inverse=True)
assert len(idx)==247 and W.shape==(2000,300) and np.all(W[:,idx].sum(1)==247)
assert np.array_equal(W[:,idx][:,inv],W)
y=np.array([L.index(design[i]['label']) for i in ids])
m=np.array([len(design[i]['gold']) for i in ids])
assert sum(m)==209 and sum(y!=2)==188 and np.array_equal(y!=2,m>0)
P=[np.array([pred[i][k] for i in ids]) for k in ('raw','p')]
raw,cal=[p.argmax(1) for p in P]
assert np.array_equal(cal,[pred[i]['decision'] for i in ids])
xg=np.array([pred[i]['g'] for i in ids]);xl=np.array([pred[i]['l'] for i in ids])
sigmoid=lambda x:1/(1+np.exp(-x))
a,b=cfg['cal']['gate'];c,d=cfg['cal']['sign']
for p,g,h in zip(P,[xg,a*xg+b],[xl,c*xl+d]):
    u,v=sigmoid(g),sigmoid(h)
    compare(p,np.column_stack([u*v,u*(1-v),1-u]))
    # The largest signed probability must meet or exceed the NEI probability.
    win=g>=-np.log(np.maximum(v,1-v))
    assert np.array_equal(p.argmax(1),np.where(win,(h<0).astype(int),2))
tables=[];metrics=[];summary=[];transition=[];change=[];select=[];ci=[];draws={}
def counts(aa,bb,s):
    return np.bincount(3*aa[s]+bb[s],minlength=9).reshape(3,3)
def vec(t):return {l:int(v) for l,v in zip(L,t)}
for j,ref in enumerate(L+['ALL']):
    s=(y==j) if j<3 else np.ones(len(ids),bool)
    tt=counts(raw,cal,s)
    for k,t in enumerate(tt):transition.append(dict(reference=ref,raw=L[k],**vec(t)))
    def n(z):return int(sum(s&z))
    ok=raw==y;yes=cal==y;diff=raw!=cal
    change.append(dict(reference=ref,n=int(sum(s)),correct_retained=n(ok&yes),correct_lost=n(ok&~yes),
          corrected=n(~ok&yes),wrong_changed=n(~ok&~yes&diff),wrong_same=n(~ok&~yes&~diff),
          changed=n(diff),support_to_contradict=tt[0,1],contradict_to_support=tt[1,0],
          to_NEI=n(diff&(cal==2)),from_NEI=n(diff&(raw==2)),NEI_transitions=n(diff&((cal==2)|(raw==2)))))
first={int(v['id']):v for v in rows('pipeline')}
complete=[];audit=[]
for i,r,k in zip(ids,raw,cal):
    v=pred[i];doc=v['docs'][v['best']]
    assert v['best']<5 and doc['ix']==doc['ranks'][4][:3] and doc['doc']==int(first[i]['document'])
    gold=design[i]['gold'].get(str(doc['doc']),[])
    good=any(set(alt)<=set(doc['ix'][:3]) for alt in gold)
    assert int(good)==int(first[i]['chosen_complete'])
    complete.append(good)
    audit.append(dict(id=i,reference=design[i]['label'],raw=L[r],calibrated=L[k],changed=int(r!=k),document=doc['doc'],
            indices=' '.join(map(str,doc['ix'])),complete=int(good),joint_raw=int(good and L[r]==design[i]['label']),
            joint_calibrated=int(good and L[k]==design[i]['label']),confidence=max(v['p'])))
complete=np.array(complete)
save('decisions',audit);save('transitions',transition);save('changes',change)
def ratio(num,den):
    return np.divide(num,den,out=np.full(np.shape(den),np.nan),where=np.asarray(den)>0)
def weighted(out):
    # Row zero is the full dataset, remaining rows are the original grouped draws.
    w=np.vstack([np.ones(len(ids)),W])
    n=w.sum(1);ok=out==y;correct=w@ok;joint=w@(complete&ok)
    TP=np.column_stack([w@((y==j)&ok) for j in range(3)])
    predn=np.column_stack([w@(out==j) for j in range(3)])
    true=np.column_stack([w@(y==j) for j in range(3)])
    return dict(joint_f1=ratio(2*joint,w@(m+(out!=2))),joint_rate=ratio(joint,w@(y!=2)),
        contradiction_recall=ratio(TP[:,1],true[:,1]),macro_f1=ratio(2*TP,true+predn).mean(1),accuracy=ratio(correct,n))
versions=['raw','calibrated']
for name,p,out in zip(versions,P,[raw,cal]):
    M=counts(y,out,np.ones(len(ids),bool))
    tp=M.diagonal();prec=tp/M.sum(0);rec=tp/M.sum(1);f1=2*tp/(M.sum(0)+M.sum(1))
    old=next(item for item in obj('classification') if item['task']=='state' and item['name']==name)
    assert M.tolist()==old['matrix']
    for key,arr in [('precision',prec),('recall',rec),('f1',f1),('accuracy',tp.sum()/300),('macro',f1.mean())]:compare(old[key],arr)
    for j,label in enumerate(L):
        tables.append(dict(rule=name,reference=label,**vec(M[j])))
        metrics.append(dict(rule=name,reference=label,n=M[j].sum(),predicted=M[:,j].sum(),precision=prec[j],recall=rec[j],f1=f1[j]))
    scores=next(v for v in rows('calibration') if v['model']==('raw' if name=='raw' else 'p') and v['target']=='maximum')
    brier=((p-np.eye(3)[y])**2).sum()/len(ids)
    loss=-np.log(p[np.arange(len(ids)),y]).mean()
    compare([brier,loss],[float(scores['brier']),float(scores['logloss'])])
    ok=y==out;joint=complete&ok;signed=int(sum(out!=2));h=int(sum(joint))
    z=dict(rule=name,correct=int(sum(ok)),accuracy=ok.mean(),macro_f1=f1.mean(),brier=brier,logloss=loss,signed=signed,
        gold=int(sum(m)),joint_support=int(sum(joint&(y==0))),joint_contradict=int(sum(joint&(y==1))),joint=h,
        joint_rate=h/int(sum(y!=2)),joint_precision=h/signed,joint_recall=h/int(sum(m)),joint_f1=2*h/(signed+int(sum(m))),
        correct_NEI=int(tp[2]),strict_correct=h+int(tp[2]),strict_accuracy=(h+tp[2])/len(ids))
    summary.append(z);draws[name]=weighted(out)
    if name=='calibrated':
        off=obj('official')['abstract_rationalized']
        for k in ['precision','recall','f1']:compare(z['joint_'+k],off[k])
        assert all(joint[j]==(first[i]['stage']=='success') for j,i in enumerate(ids))
    print(z)
save('confusion',tables);save('classes',metrics);save('performance',summary)
paired={}
for k,rc in draws['raw'].items():
    diff=draws['calibrated'][k]-rc
    paired[k]=diff[1:]
    defined=diff[1:][np.isfinite(diff[1:])]
    lo,hi=np.quantile(defined,[.025,.975],method='linear')
    ci.append(dict(metric=k,raw=rc[0],calibrated=diff[0]+rc[0],difference=diff[0],lower=lo,upper=hi,
        valid=len(defined),undefined=len(diff)-1-len(defined)))
save('paired_intervals',ci)
save('paired_draws',[dict(draw_index=j,**{k:v[j] for k,v in paired.items()}) for j in range(len(W))])
for target,t in cfg['threshold'].items():
    keep=P[1].max(1)>=t
    old=next(r for r in rows('selective') if r['target']==target)
    assert sum(keep)==int(old['n'])
    for j,label in enumerate(L):
        eligible=(y==j);s=eligible&keep;n=int(sum(eligible));u=int(sum(s));correct=int(sum(s&(cal==j)))
        assert n-u==int(old['withheld_'+label])
        select.append(dict(nominal=int(target),threshold=t,reference=label,eligible=n,accepted=u,withheld=n-u,coverage=u/n,
            **vec(np.bincount(cal[s],minlength=3)),correct=correct,recall_accepted=correct/u if u else None,
            correct_per_eligible=correct/n,joint=int(sum(s&complete&(cal==j))) if j<2 else None))
save('selective_by_class',select)
ret={(int(r['id']),r['method']):float(r['recall5']) for r in rows('retrieval_by_claim')}
diffs=[ret[i,'R6']-ret[i,'R2'] for i in ids if design[i]['gold']]
stage=Counter(r['stage'] for r in first.values() if r['stage']!='no_annotation')
fail=len(diffs)-stage['success']
out=dict(improved=sum(x>0 for x in diffs),tied=sum(x==0 for x in diffs),reduced=sum(x<0 for x in diffs),
    failures=fail,after_retrieval=fail-stage['retrieval'],fraction_after=1-stage['retrieval']/fail,sign_boundary=-d/c,
    gate_floor=-b/a,gate_at_equal_signs=(math.log(2)-b)/a)
save('context',[out])
print('Transitions',change)
print('Context',out)
print('Post-result extension reconciled against accepted outputs.', 'Read-only check passed.' if check else 'Tables written.')

