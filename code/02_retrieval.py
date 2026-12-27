"""One index at a time. Private ranks are aligned to ascending IDs."""
from common import *
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.decomposition import TruncatedSVD
import gc,psutil
db,C,D,S,Q,E,_=blocks()
q=list(C.values());d=[' '.join([D[i]]+S[i]) for i in D]
docs=np.array(list(D));pos={i:j for j,i in enumerate(D)}
design={r['id']:r for r in load(R/'design.json')}
dev=np.array([i for i,c in enumerate(C) if design[c]['split']=='dev'])
def size(a):return a.data.nbytes+a.indices.nbytes+a.indptr.nbytes if sparse.issparse(a) else a.nbytes
def run(k):
    print(k,flush=True)
    time0=time.perf_counter()
    if k=='R3':
        v=HashingVectorizer(analyzer='char_wb',ngram_range=(3,5),n_features=2**18,alternate_sign=False,norm=None,dtype=np.float32)
        tf=TfidfTransformer(sublinear_tf=True)
        x=tf.fit_transform(v.transform(d));y=tf.transform(v.transform(q))
    elif k=='R4':
        x,y=mat(d,q,'lsa')
        sv=TruncatedSVD(128,n_iter=5,random_state=707)
        x=normalize(sv.fit_transform(x));y=normalize(sv.transform(y))
    elif k=='R5':
        assert np.allclose(np.linalg.norm(E,axis=1),1,atol=1e-5)
        x=E;y=Q
    elif k=='R6':
        x=np.load(I/'R2.npy',mmap_mode='r');y=np.load(I/'R5.npy',mmap_mode='r')
    else:x,y=mat(d,q,{'R0':'overlap','R1':'word','R2':'bm25','R2split':'bm25'}[k],split_tokens if k=='R2split' else tokens)
    if k!='R6':xt=x.T
    prep=time.perf_counter()-time0
    scores=[];order=[];ranks=np.empty((len(q),len(d)),dtype='uint16')
    t=time.perf_counter()
    for i in range(0,len(q),32):
        sl=slice(i,i+32)
        if k=='R6':a=1/(60.+x[sl])+1/(60.+y[sl])
        else:a=y[sl]@xt
        if sparse.issparse(a):a=a.toarray()
        assert np.isfinite(a).all()
        ix=np.argsort(-a,axis=1,kind='stable')
        ranks[sl]=np.argsort(ix,axis=1)+1
        order.extend(docs[ix[:,:20]].tolist());scores.extend(np.take_along_axis(a,ix[:,:20],1).tolist())
    dur=time.perf_counter()-t
    info=dict(id=k,shape=x.shape,bytes=size(x),prep_s=prep,query_s=dur,batch_ms_per_query=dur*1000/len(C),rss_after=psutil.Process().memory_info().rss)
    np.save(I/(k+'.npy'),ranks)
    np.save(I/(k+'_dev.npy'),ranks[dev])
    rows={}
    for i,c in enumerate(C):
        rows[c]=dict(d=order[i],s=scores[i],g={j:int(ranks[i,pos[int(j)]]) for j in design[c]['gold']})
    dump(I/(k+'.json'),dict(profile=info,rows=rows));print(info,flush=True)
models=['R0','R1','R2','R2split','R3','R4','R5','R6']
out={};tim=[]
for k in models:
    if k=='R5' and '--lexical' in __import__('sys').argv:break
    if not (I/(k+'.json')).exists():run(k)
    a=load(I/(k+'.json'));tim.append(a['profile'])
    out[k]={c:a['rows'][str(c)] for c in C if design[c]['split']=='dev'}
    gc.collect()
if len(out)!=len(models):raise SystemExit(0)
dump(R/'rankings.json',out);dump(R/'retrieval_cost.json',tim)
# Rank arrays exported for complete independent fusion and rank comparisons.
np.savez_compressed(R/'ranks.npz',doc=docs,claim=np.array(list(C))[dev],**{k:np.load(I/(k+'_dev.npy'),mmap_mode='r') for k in models})
with db:
    for k,m in out.items():
        db.executemany('insert or replace into ranking values (?,?,?,?,?)',((c,k,j+1,d,v['s'][j]) for c,v in m.items() for j,d in enumerate(v['d'])))
print('rankings',db.execute('select count(*) from ranking').fetchone())

