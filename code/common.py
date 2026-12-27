import re,sqlite3,json,time,os
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer,CountVectorizer,TfidfTransformer
from sklearn.preprocessing import normalize
I=Path('private/index')
R=Path('results')
def dump(path,data):
    def conv(o):
        if hasattr(o,'tolist'):return o.tolist()
        raise TypeError(type(o))
    Path(path).write_text(json.dumps(data,default=conv,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n',encoding='utf8')
def load(path):return json.loads(Path(path).read_text(encoding='utf8'))
def base():
    db=sqlite3.connect(I/'study.sqlite')
    db.execute('pragma foreign_keys=on')
    claims=dict(db.execute("select id,body from claim where split!='test' order by id"))
    doc=dict(db.execute("select doc,title from document order by doc"))
    abstract=defaultdict(list)
    for d,x in db.execute("select doc,body from sentence order by doc,ix"):abstract[d].append(x)
    return db,claims,doc,abstract
# NFKC followed by Unicode hyphen harmonization. Ratios and comparisons retain symbols.
import unicodedata
def tokens(s):
    s=unicodedata.normalize('NFKC',s).casefold().translate(str.maketrans('‐‑‒–−','-----'))
    return re.findall(r'(?:[^\W\d_]\.){2,}|\d+(?:[.,]\d+)+%?|[^\W_]+(?:[-\x27/][^\W_]+)*%?|<=|>=|[+%<>=±≤≥−-]',s)
def split_tokens(s):return [a for w in tokens(s) for a in w.split('-') if a]
def mat(d,q,method='word',tok=tokens):
    kw=dict(tokenizer=tok,lowercase=False,token_pattern=None)
    if method in ['word','lsa']:
        vec=TfidfVectorizer(**kw,ngram_range=(1,2 if method=='word' else 1),sublinear_tf=True,dtype=np.float64)
        x=vec.fit_transform(d)
        return x,vec.transform(q)
    vec=CountVectorizer(**kw,dtype=np.float64)
    x=vec.fit_transform(d);y=vec.transform(q)
    y.data.fill(1)
    if method=='overlap':
        x.data.fill(1)
        # Denominator includes distinct query terms absent from corpus.
        return x,sparse.csr_matrix(y.multiply(np.array([1/max(len(set(tok(a))),1) for a in q])[:,None]))
    assert method=='bm25'
    n=x.shape[0]
    df=np.bincount(x.indices,minlength=x.shape[1])
    idf=np.log1p((n-df+.5)/(df+.5))
    z=np.asarray(x.sum(1)).ravel()
    b=1.2*(.25+.75*z/z.mean())
    x.data=2.2*x.data/(x.data+np.repeat(b,np.diff(x.indptr)))*idf[x.indices]
    return x,y
def blocks():
    db,C,D,S=base()
    a=np.load(I/'embeddings.npy',mmap_mode='r')
    n=len(C);m=len(D)
    return db,C,D,S,a[:n],a[n:n+m],a[n+m:]
classes=['SUPPORT','CONTRADICT','NEI']

