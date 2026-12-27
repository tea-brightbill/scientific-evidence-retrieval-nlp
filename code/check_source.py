"""Independent raw release checks. Standard library only. Run after intake.
No text is exported. The second mode checks sparse rank checkpoints."""
import json,math,tarfile,sqlite3,sys,re,unicodedata,hashlib
from pathlib import Path
from collections import Counter
from math import log,sqrt,fsum
def read(f):return json.loads(Path(f).read_text(encoding='utf8'))
db=sqlite3.connect('file:private/index/study.sqlite?mode=ro',uri=True)
with tarfile.open('private/source/data.tar.gz') as t:
    def extract(n):return [json.loads(s) for s in t.extractfile('data/'+n+'.jsonl')]
    docs={r['doc_id']:r for r in extract('corpus')}
    train,dev,test=map(extract,['claims_train','claims_dev','claims_test'])
assert len(docs)==5183 and [len(train),len(dev),len(test)]==[809,300,300]
assert len({c['id'] for c in train+dev+test})==1409
assert all(set(x)=={'id','claim'} for x in test)
assert dict(db.execute('select doc,title from document'))=={k:d['title'] for k,d in docs.items()}
ss={(d,j):s for d,v in docs.items() for j,s in enumerate(v['abstract'])}
assert ss=={(d,j):s for d,j,s in db.execute('select * from sentence')}
des={v['id']:v for v in read('results/design.json')}
members=set();links=set();totals={}
for split,data in [('train',train),('dev',dev)]:
    counts=Counter()
    for c in data:
        i=c['id'];labels=set()
        assert des[i]['split']==split and des[i]['cited']==sorted(set(c['cited_doc_ids']))
        for d in set(c['cited_doc_ids']):
            rr=c['evidence'].get(str(d),[]);counts['cited']+=1
            links.add((i,d,1,rr[0]['label'] if rr else None))
        assert des[i]['gold']=={k:[r['sentences'] for r in rs] for k,rs in c['evidence'].items()}
        for k,rs in c['evidence'].items():
            d=int(k);counts['documents']+=1
            for r,e in enumerate(rs):
                labels.add(e['label']);counts['alternatives']+=1
                for j in e['sentences']:
                    assert (d,j) in ss;members.add((i,d,r,j));counts['indices']+=1
        assert labels==({des[i]['label']} if labels else set())
        if not labels:assert des[i]['label']=='NEI'
    totals[split]=dict(counts)
assert links==set(db.execute('select * from link'))
assert members==set(db.execute('select * from membership'))
assert {(i,d,r) for i,d,r,j in members}==set(db.execute('select * from rationale'))
print('Raw archive and SQLite agree',len(ss),totals)
if '--scores' not in sys.argv:raise SystemExit(0)
# Separate term counters. Reconstruct smoothed sublinear TF-IDF and positive BM25.
def words(s):
    s=unicodedata.normalize('NFKC',s).casefold()
    for c in '‐‑‒–−':s=s.replace(c,'-')
    return re.findall(r"(?:[^\W\d_]\.){2,}|\d+(?:[.,]\d+)+%?|[^\W_]+(?:[-'/][^\W_]+)*%?|<=|>=|[+%<>=±≤≥−-]",s)
def features(x):return Counter(x+list(zip(x,x[1:])))
def paper(v):return words(' '.join([v['title'],*v['abstract']]))
df=Counter();length=0;N=len(docs)
for v in docs.values():
    x=paper(v);df.update(features(x).keys());length+=len(x)
av=length/N
def unit(x):
    z={w:(1+log(cnt))*(1+log((N+1)/(1+df[w]))) for w,cnt in features(x).items() if w in df}
    den=sqrt(fsum(v*v for v in z.values()))
    return {k:v/den for k,v in z.items()}
qs=sorted(dev,key=lambda a:a['id'])[::60]
query={q['id']:words(q['claim']) for q in qs}
a={i:unit(s) for i,s in query.items()}
sim={k:{i:{} for i in query} for k in ['R1','R2']}
for d,v in docs.items():
    x=paper(v);b=unit(x);tf=Counter(x)
    den=.3+.9*len(x)/av
    for i,tok in query.items():
        sim['R1'][i][d]=fsum(a[i][k]*b.get(k,0) for k in a[i])
        sim['R2'][i][d]=fsum(log((N+1)/(df[k]+.5))*tf[k]*2.2/(tf[k]+den) for k in set(tok) if tf[k])
check=[]
for k,v in sim.items():
    ref=read('private/index/'+k+'.json')['rows']
    for i,s in v.items():
        r=ref[str(i)];order=sorted(s,key=lambda j:(-s[j],j))
        delta=max(abs(s[j]-u) for j,u in zip(r['d'],r['s']))
        assert delta<1e-9 and r['d']==order[:20],(i,k,delta)
        assert {d:order.index(int(d))+1 for d in des[i]['gold']}==r['g']
        check.append(dict(id=i,method=k,top20=True,all_gold=True,max_abs_error=delta))
Path('evidence/direct_scores.json').write_text(json.dumps(check,indent=2)+'\n')
print('Independent counters OK',list(query),max(r['max_abs_error'] for r in check))

