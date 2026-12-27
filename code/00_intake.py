"""Run all programs from project root. Supply the exact archive separately."""
import json,hashlib,tarfile,sqlite3,re,itertools,collections,datetime
from pathlib import Path
from collections import Counter
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold
from scipy.sparse.csgraph import connected_components
from scipy.sparse import csr_matrix
P=Path('private/source')
for path in [P,Path('private/index'),Path('results'),Path('private/logs')]:path.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
z=P/'data.tar.gz'
assert sha(z.read_bytes())=='11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be'
names=['corpus','claims_train','claims_dev','claims_test']
keep={'data/'+n+'.jsonl' for n in names}
inv=[]
with tarfile.open(z,'r:gz') as t:
    members=list(t)
    assert len(members)==24 and len({m.name for m in members})==len(members)
    assert sum(m.size for m in members)<15_000_000 and keep<={m.name for m in members}
    for m in members:
        assert (m.isdir() or m.isfile()) and not m.sparse and re.fullmatch(r'[A-Za-z0-9_./]+',m.name)
        assert all(p not in ('','.','..') and not p.endswith('.') for p in m.name.split('/'))
    for m in members:
        b=t.extractfile(m).read() if m.isfile() else None
        inv.append(dict(name=m.name,size=m.size,sha256=sha(b) if b is not None else None,used=m.name in keep))
        if m.name in keep:
            (P/m.name.split('/')[-1]).write_bytes(b)
def save(f,x): Path(f).write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
save('results/archive_inventory.json',inv)
D,T,V,X=[[json.loads(s) for s in (P/(n+'.jsonl')).read_text(encoding='utf-8').splitlines()] for n in names]
print([len(x) for x in [D,T,V,X]],X[0].keys(),flush=True)
assert [len(x) for x in [D,T,V,X]]==[5183,809,300,300]
assert all('evidence' not in c for c in X)
A=T+V+X
def norm(x):return ' '.join(x.casefold().split())
def dupes(texts):return sum(n-1 for n in Counter(map(norm,texts)).values() if n>1)
base=Path('private/index/study.sqlite')
db=sqlite3.connect(base)
db.executescript(Path('code/schema.sql').read_text())
insert=lambda t,x:db.execute(f"INSERT INTO {t} VALUES ({','.join('?'*len(x))})",x)
for d in D:
    i=d['doc_id']
    insert('document',(i,d['title'],int(d['structured'])))
    for j,s in enumerate(d['abstract']):insert('sentence',(i,j,s))
stats=dict(documents=len(D),sentences=sum(len(d['abstract']) for d in D),missing_title=sum(not d['title'].strip() for d in D),
 missing_abstract=sum(not d['abstract'] for d in D),empty_sentences=sum(not s.strip() for d in D for s in d['abstract']),
 duplicate_abstract_excess=dupes(' '.join(d['abstract']) for d in D),duplicate_claim_excess=dupes(c['claim'] for c in A))
src=[];ev=[];split=[];y=[]
for part,C in zip(['train','dev','test'],[T,V,X]):
    counts=Counter();lens=Counter();labs=Counter()
    for c in C:
        i=c['id'];e=c.get('evidence',{});cit=c.get('cited_doc_ids',[])
        ss=set(cit);ee=set(map(int,e))
        labels={r['label'] for rs in e.values() for r in rs}
        lab=('NEI' if not e else (next(iter(labels)) if len(labels)==1 else 'MIXED')) if part!='test' else None
        assert c['claim'].strip() 
        counts['duplicate_citations']+=len(cit)-len(ss)
        insert('claim',(i,part,c['claim'],lab))
        src.append(ss);ev.append(ee);split.append(part);y.append(lab)
        if lab:labs[lab]+=1
        counts.update(dict(claims=1,cited=len(ss),evidence=len(ee),noncited_evidence=len(ee-ss),cited_no_evidence=len(ss-ee),
         multiple_docs=int(len(e)>1),positive=int(bool(e)),multi_required_claim=int(bool(e) and min(len(r['sentences']) for a in e.values() for r in a)>1)))
        for j in sorted(ss|ee):
            rs=e.get(str(j),[])
            ll={r['label'] for r in rs}
            assert len(ll)<=1 and ll<=set(['SUPPORT','CONTRADICT']) and (rs or j not in ee)
            insert('link',(i,j,int(j in ss),next(iter(ll),None)))
            if not rs: continue
            counts['alternative_docs']+=len(rs)>1
            counts['multi_required_docs']+=min(len(r['sentences']) for r in rs)>1
            seen=set()
            for k,r in enumerate(rs):
                ix=r['sentences'];assert ix
                insert('rationale',(i,j,k))
                counts['sets']+=1;lens[len(ix)]+=1
                for a in ix:
                    counts['memberships']+=1;counts['overlap_memberships']+=a in seen;seen.add(a)
                    insert('membership',(i,j,k,a))
    stats[part]={**counts,'set_lengths':dict(lens),'classes':dict(labs),'distinct_cited':len(set.union(*src[-len(C):])),'distinct_gold':len(set.union(*ev[-len(C):]))}
print(stats)
# Similarity uses only training vocabulary and IDF. Fit separate all-claim audit for test-only comparisons.
near=[];edges=[]
n=len(T)+len(V)
for total,fit in [(n,len(T)),(len(A),len(A))]:
    texts=[c['claim'] for c in A[:total]]
    v=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5)).fit(texts[:fit])
    a=v.transform(texts);m=(a@a.T).tocoo()
    for i,j,x in zip(m.row,m.col,m.data):
        if i>=j or x<.85 or (total>n and j<n):continue
        near.append([A[i]['id'],A[j]['id'],split[i],split[j],round(x,8)])
        if total==n:edges.append((i,j))
save('results/near_claims.json',sorted(near))
stats['near_by_split']=dict(Counter(a+'_'+b for _,_,a,b,_ in near))
for k,arr in [('cited',src),('gold',ev)]:
    s=set.union(*arr[:len(T)])
    stats['shared_'+k]=sorted(s & set.union(*arr[len(T):n]))
    stats['dev_shared_'+k]=sum(bool(s&m) for m in arr[len(T):n])
idx=collections.defaultdict(list)
for i in range(n):
    for j in src[i]|ev[i]:idx[j].append(i)
for li in idx.values():edges.extend(itertools.combinations(li,2))
def groups(l,h):
    M=csr_matrix(([1]*len(edges),tuple(zip(*edges))),shape=(n,n))
    return connected_components(M[l:h,l:h],directed=False)[1]
t=len(T)
g=groups(0,t);v=groups(t,n);cross=groups(0,n);allg=set(cross[:t])
fold=np.zeros(t,int)
for f,(_,ix) in enumerate(StratifiedGroupKFold(5,shuffle=True,random_state=707).split(T,y[:t],g)): fold[ix]=f
rows=[]
for i in range(n):
    b=i<t
    rows.append(dict(id=A[i]['id'],split=split[i],group=int(g[i] if b else v[i-t]),fold=int(fold[i]) if b else None,
        bridge=bool(not b and cross[i] in allg),label=y[i],cited=sorted(src[i]),gold={k:[r['sentences'] for r in rs] for k,rs in A[i]['evidence'].items()}))
    insert('design',tuple(list(rows[-1].values())[k] for k in [0,2,3,4]))
stats.update(train_groups=len(set(g)),dev_groups=len(set(v)),dev_bridges=sum(a['bridge'] for a in rows),max_dev_group=max(Counter(v).values()),
    max_train_group=max(Counter(g).values()),fold_sizes=np.bincount(fold).tolist())
assert not db.execute('pragma foreign_key_check').fetchall()
db.commit();assert db.execute('pragma integrity_check').fetchone()[0]=='ok';db.close()
save('results/design.json',rows);save('results/intake.json',stats)
print({k:v for k,v in stats.items() if k not in ('train','dev','test')})

