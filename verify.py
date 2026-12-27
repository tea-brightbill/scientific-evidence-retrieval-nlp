"""Portable reconstruction from release tables. Requires only Python 3.11+ and NumPy.
Run at repository root, without -O. No network, source corpus or model needed.
"""
from pathlib import Path
import csv,hashlib,json,math,itertools,sys
from collections import Counter,defaultdict
import numpy as np
if not __debug__:raise RuntimeError('Run with assertions enabled')
R=Path('results')
def read(f):return json.loads((R/(f+'.json')).read_text(encoding='utf8'))
def csvs(f):return list(csv.DictReader((R/(f+'.csv')).open(encoding='utf8')))
def check(v,y):
    if not np.allclose(np.array(v,float),np.array(y,float),atol=1e-9,rtol=1e-9):raise AssertionError((v,y))
def avg(xs):
    a=list(xs);return math.fsum(a)/len(a)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if Path('MANIFEST.sha256').exists():
    files={}
    for line in Path('MANIFEST.sha256').read_text(encoding='utf8').splitlines():
        h,f=line.split('  ',1)
        assert f not in files and Path(f).resolve().is_relative_to(Path.cwd())
        files[f]=h
        assert digest(Path(f))==h,f
    print('Manifest OK',len(files),'hashed files')
receipt=json.loads(Path('evidence/registration.json').read_text())
for f,k in [('results/design.json','design'),('docs/Protocol.md','protocol')]:
    assert digest(Path(f))==receipt[k+'_sha256'].lower()
# v1.0 release audit. Only the explicit --full option expands the saved-score
# reconstruction to the unchanged registered ranks and earlier intervals.
if set(sys.argv[1:])-{'--full'}:raise SystemExit('Usage: python verify.py [--full]')
if not Path('MANIFEST.sha256').exists() and '--full' not in sys.argv:
    raise RuntimeError('Run in an intact release with MANIFEST.sha256')
if Path('MANIFEST.sha256').exists():
    expected={f for f in files if f.startswith(('results/','figures/'))}
    expected.update(['docs/Protocol.md','evidence/registration.json'])
    pinned={}
    for record in Path('evidence/registered.sha256').read_text(encoding='utf8').splitlines():
        h,f=record.split('  ',1)
        assert f in expected and f not in pinned and digest(Path(f))==h,f
        pinned[f]=h
    assert set(pinned)==expected
    print('Registered tables, figures, protocol and receipt match',len(pinned),'accepted fingerprints')
import subprocess
subprocess.run([sys.executable,'-B','code/08_recalibration.py','--check'],check=True)
upstream=list(csv.DictReader(Path('evidence/upstream_scoring.csv').open(encoding='utf8')))
assert len(upstream)==3
for row in upstream:check(row['abstract_rationalized'],read('official')['abstract_rationalized'][row['']])
scores=list(csv.DictReader(open('exploratory/upstream.csv',encoding='utf8')))
outcomes=list(csv.DictReader(open('exploratory/performance.csv',encoding='utf8')))
assert len(scores)==len(outcomes)==2
for a,b in zip(scores,outcomes):
    assert a['rule']==b['rule']
    for key in ('precision','recall','f1'):check(a[key],b['joint_'+key])
payload=json.loads(Path('explorer/index.html').read_text(encoding='utf8').split('<script id="payload" type="application/json">')[1].split('</script>')[0])
pred=read('predictions')
assert len(payload['items'])==len(pred)==300
assert {str(x['id']) for x in payload['items']}==set(pred)
for v in payload['items']:
    q=pred[str(v['id'])]
    assert v['rawDecision']==q['raw'].index(max(q['raw'])) and v['pred']==q['decision']
    assert v['p']==q['p'] and v['document']==q['docs'][q['best']]['doc']
print('Both scorer records and all 300 atlas decision pairs agree.')
if '--full' not in sys.argv:
    print('Offline release verification passed. Use --full to replay the original numerical audit.')
    raise SystemExit(0)
names=['SUPPORT','CONTRADICT','NEI']
rows={x['id']:x for x in read('design')};D=sorted(i for i,x in rows.items() if x['split']=='dev')
T=sorted(set(rows)-set(D));assert len(T)==809 and len(D)==300
for i,j in itertools.combinations(T,2):
    if set(rows[i]['cited'])&set(rows[j]['cited']):assert rows[i]['fold']==rows[j]['fold']
for i,j,a,b,x in read('near_claims'):
    if a==b=='train':assert rows[i]['fold']==rows[j]['fold']
y={i:names.index(rows[i]['label']) for i in D}
gold={i:{int(k):[set(r) for r in v] for k,v in rows[i]['gold'].items()} for i in D}
P=[i for i in D if gold[i]]
assert (len(P),sum(map(len,gold.values())),sum(len(r) for a in gold.values() for v in a.values() for r in v))==(188,209,366)
print('Design OK',len(T),len(P),len(D),len(set(rows[i]['group'] for i in D)))
Z=np.load(R/'ranks.npz',allow_pickle=False);doc=Z['doc'];assert Z['claim'].tolist()==D and len(set(doc))==5183
assert np.all(np.diff(doc)>0)
rank=read('rankings');store={};fuse=1/(60.+Z['R2'])+1/(60.+Z['R5'])
for name,m in rank.items():
    ar=Z[name];assert np.all(np.sort(ar,axis=1)==np.arange(1,5184))
    for j,i in enumerate(D):
        a=m[str(i)];order=np.argsort(ar[j]);assert a['d']==doc[order[:20]].tolist()
        assert all(x>=z for x,z in zip(a['s'],a['s'][1:]))
        if name=='R6':
            assert np.array_equal(order,np.lexsort((doc,-fuse[j])))
            check(a['s'],fuse[j,order[:20]])
        if i in P:
            rr=[p for p,d in enumerate(doc[order],1) if d in gold[i]]
            assert rr==sorted(a['g'].values())
            store[name,i]=rr
for row in csvs('retrieval'):
    n=row['method'];k=int(row['k'])
    cc=[i for i in P if row['cohort'] in ('all','linked' if rows[i]['bridge'] else 'disjoint')]
    assert len(cc)==int(row['n'])
    def dcg(r):return sum(1/math.log2(p+1) for p in r if p<=k)
    v=[]
    for i in cc:
        r=store[n,i];h=sum(p<=k for p in r)
        v.append([h/len(r),h>0,h==len(r),dcg(r)/dcg(range(1,len(r)+1)),1/r[0],avg((j+1)/p for j,p in enumerate(r))])
    check(np.mean(v,axis=0),[row[s] for s in ('recall','hit','all_found','ndcg','mrr','map')])
print('All full-rank permutations and fusion OK',len(D)*len(doc)*len(rank),'ranks and',len(csvs('retrieval')),'summaries')
A={int(k):v for k,v in read('predictions').items()};dec={};stage={};joint={};effects={}
M=read('calibration');oof=read('oof')
def transform(a,cal):
    v=[]
    for h,k in [('gate','g'),('sign','l')]:
        slope,bias=M['cal'][h] if cal else (1,0)
        v.append(1/(1+math.exp(-bias-slope*a[k])))
    g,q=v
    return [g*q,g*(1-q),1-g]
for i in T:check(oof[str(i)]['p'],transform(oof[str(i)],True))
for k,t in M['threshold'].items():
    if k!='100':check(t,np.percentile([max(a['p']) for a in oof.values()],100-int(k)))
def sets(i,b):return gold[i].get(b['doc'],[])
def complete(i,b):return any(r<=set(b['ix']) for r in sets(i,b))
def bsign(x):return int(x<0)
hit=Counter();ps={int(r['id']):r for r in csvs('pipeline')}
for i in D:
    a=A[i];five=a['docs'][:5]
    assert [b['doc'] for b in five]==rank['R6'][str(i)]['d'][:5]
    for b in a['docs']:
        for j,r in enumerate(b['ranks']):
            assert r==sorted(range(len(b['score'])),key=lambda u:-b['score'][u][j])
        assert b['ix']==b['ranks'][4][:3]
        if sets(i,b):assert set(b['ref']) in sets(i,b)
    b=max(five,key=lambda v:v['g']);check([b['g'],b['l']],[a['g'],a['l']])
    assert a['best']==five.index(b)
    check(transform(a,True),a['p']);check(transform(a,False),a['raw'])
    pred=a['p'].index(max(a['p']));assert pred==a['decision'];dec[i]=pred
    gg=sets(i,b);em=pred!=2
    covered=set().union(*(r for r in gg if r<=set(b['ix'])))
    ok=bool(gg) and y[i]==pred
    hit.update(d=int(em),s=len(b['ix'])*em,l=int(ok),j=int(ok and bool(covered)),a=len(covered)*em,b=len(covered)*ok)
    joint[i]=int(ok and bool(covered))
    s='no_annotation'
    if i in P:
        opportunities=[v for v in a['docs'] if sets(i,v)]
        s='retrieval'
        if any(sets(i,v) for v in five):s='selection'
        if any(complete(i,v) for v in five):s='candidate'
        if complete(i,b):s='NEI' if not em else 'success' if ok else 'polarity'
        effects[i]=[int(any((not supplied or complete(i,v)) and bsign(v['l' if supplied else 'oracle'])==y[i] for v in pool if sets(i,v))) for pool in (opportunities,five) for supplied in (False,True)]
        check(effects[i],[ps[i][k] for k in 'ABCD'])
        assert (s=='success')==bool(joint[i])
    stage[i]=s;assert s==ps[i]['stage']
def triple(z,n,m):return [z/max(n,1),z/max(1,m),2*z/max(1,n+m)]
for k,r in read('official').items():
    d=k.startswith('abstract')
    n=hit['d' if d else 's'];m=209 if d else 366
    z=hit[dict(abstract_label='l',abstract_rationalized='j',sentence_selection='a',sentence_label='b')[k]]
    check([r[t] for t in ('correct','predicted','reference','precision','recall','f1')],[z,n,m,*triple(z,n,m)])
for r in csvs('decomposition'):
    ids=[i for i in P if r['stratum'] in ('all','linked' if rows[i]['bridge'] else 'disjoint')]
    check([r[k] for k in 'ABCD'],np.sum([effects[i] for i in ids],axis=0))
    for k in ('retrieval','selection','candidate','NEI','polarity','success'):check(r[k],sum(stage[i]==k for i in ids))
for r in csvs('sentences'):
    j=['Overlap','TFIDF','BM25','MiniLM','Logistic'].index(r['method']);k=int(r['k'])
    n=z=nd=multi=0;found=set();first=[]
    for i in P:
        for ix,b in enumerate(A[i]['docs']):
            rr=sets(i,b);u=set().union(*rr)
            if not (u if r['mode']=='oracle' else ix<5):continue
            order=b['ranks'][j];ret=order[:k];n+=len(ret);z+=sum(x in u for x in ret)
            if u:first.append(next(h for h,t in enumerate(order,1) if t in u))
            if any(all(t in ret for t in e) for e in rr):nd+=1;found.add(i)
    multi=sum(all(len(e)>1 for v in gold[i].values() for e in v) for i in found)
    check([r[h] for h in ('precision','recall','f1','claims_complete','multi','doc_complete','mean_first')],[*triple(z,n,366),len(found),multi,nd,avg(first)])
print('Localization, alternate sets, A-D, official metrics and exclusive attribution OK',dict(Counter(stage.values())))
for r in read('classification'):
    L=len(r['classes']);m=np.zeros((L,L),int);k=r['name']
    for i,a in A.items():
        if r['task']=='state':
            m[y[i],{'calibrated':dec[i],'claim':a['three'],'raw':np.argmax(a['raw']),'majority':a['maj']}[k]]+=1
        else:
            for b in a['docs']:
                if r['task']=='polarity' and sets(i,b):
                    pr={'majority':a['maj2'],'claim':a['text'],'logistic':bsign(b['oracle']),'svm':1-b['svm'],'selected':bsign(b['l'])}[k]
                    m[y[i],pr]+=1
                if r['task']=='citation' and b['doc'] in rows[i]['cited']:
                    m[int(bool(sets(i,b))),int(b['g']>=0) if k=='logistic' else a['majgate']]+=1
    check(r['matrix'],m);check(r['micro'],m.trace()/m.sum())
    scores=[triple(m[j,j],sum(m[:,j]),sum(m[j])) for j in range(L)]
    check(np.array(scores).T,[r['precision'],r['recall'],r['f1']]);check(r['macro'],avg(s[-1] for s in scores))
for r in csvs('calibration'):
    k=r['model'];t=r['target'];probs=[];obs=[];bins=defaultdict(list)
    for i in D:
        a=A[i][k];z=max(a) if t=='maximum' else a[names.index(t)]
        truth=int(y[i]==(a.index(z) if t=='maximum' else names.index(t)))
        bins[min(int(10*z),9)].append(z-truth)
        probs.append(z);obs.append(truth)
    check(r['ece'],sum(abs(sum(v)) for v in bins.values())/300)
    if t=='maximum':
        check(r['logloss'],-avg(math.log(A[i][k][y[i]]) for i in D))
        check(r['brier'],avg(1-2*A[i][k][y[i]]+sum(u*u for u in A[i][k]) for i in D))
        order=sorted(D,key=lambda i:(-max(A[i][k]),i))
        bad=[A[i][k].index(max(A[i][k]))!=y[i] for i in order]
        check(r['aurc'],avg(avg(bad[:i]) for i in range(1,301)))
    else:check(r['brier'],avg((x-v)**2 for x,v in zip(probs,obs)))
for r in csvs('selective'):
    acc=[i for i in D if max(A[i]['p'])>=M['threshold'][r['target']]]
    check([r[k] for k in ['n','accuracy','grounded','miss','joint']],[len(acc),avg(y[i]==dec[i] for i in acc),avg(joint[i] or y[i]==dec[i]==2 for i in acc),sum(stage[i]=='retrieval' for i in acc),sum(joint[i] for i in acc)])
    for j,k in enumerate(names):check(r['withheld_'+k],sum(y[i]==j and i not in acc for i in D))
print('All confusion matrices, F1, Brier, log loss, ECE, selective risk, AURC and thresholds OK')
W=np.load(R/'bootstrap.npz',allow_pickle=False);assert W['ids'].tolist()==D
cw=W['claim_weights'];gw=W['group_weights'];assert gw.shape==cw.shape==(2000,300)
assert np.all(cw.sum(1)==300)
gi=[rows[i]['group'] for i in D]
unique=[gi.index(j) for j in sorted(set(gi))]
assert np.all(gw[:,unique].sum(1)==247)
assert np.array_equal(gw[:,unique][:,gi],gw)
for r in csvs('intervals'):
    w=cw if r['sample']=='claim' else gw;k=r['metric']
    num=[];den=[]
    for i in D:
        f=int(i in P);d=f
        def rec(m):return avg(x<=5 for x in store[m,i]) if f else 0
        if k.startswith('R'):v=rec(k.split('_')[0])-(rec(k.split('_')[-1]) if '_' in k else 0)
        elif k in ('accuracy','strict','versus_claim','accepted50'):
            d=int(k!='accepted50' or max(A[i]['p'])>=M['threshold']['50'])
            v=d*(int(y[i]==dec[i]) if k!='strict' else int(joint[i] or y[i]==dec[i]==2))
            if k=='versus_claim':v-=int(y[i]==A[i]['three'])
        elif k=='polarity':d=len(gold[i]);v=sum(bsign(b['oracle'])==y[i] for b in A[i]['docs'] if sets(i,b))
        elif k=='official_joint_f1':d=len(gold[i])+int(dec[i]!=2);v=2*joint[i]
        elif k=='hit':v=int(f and stage[i]!='retrieval')
        elif k=='localized':v=int(f and stage[i] not in ['retrieval','selection'])
        else:
            a=effects.get(i,[0]*4)
            v=joint[i] if k.startswith('success') else a['ABCD'.index(k[0])]
            if k.endswith('_minus_A'):v-=a[0]
        num.append(v);den.append(d)
    draws=np.dot(w,num)/np.dot(w,den)
    check(draws,W[r['sample']+'_'+k]);check([r['lo'],r['hi'],r['estimate']],[*np.percentile(draws,[2.5,97.5]),sum(num)/sum(den)])
print('Verified',len(csvs('intervals')),'contrasts and all corresponding 2,000-draw distributions')
print('Offline reconstruction passed. Source acquisition and model inference are separate checks.')

