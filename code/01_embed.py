"""CPU inference only. Inputs are ordered by numeric source ID within type."""
import hashlib,time,os,json,sqlite3
from pathlib import Path
os.environ['TOKENIZERS_PARALLELISM']='false'
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
P=Path('private/model')
I=Path('private/index')
z=I/'embeddings.npy'
db=sqlite3.connect(I/'study.sqlite')
for name,h in [('model.onnx','6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452'),('tokenizer.json','be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037')]:
    assert hashlib.sha256((P/name).read_bytes()).hexdigest()==h
cfg=ort.SessionOptions();cfg.intra_op_num_threads=2;cfg.inter_op_num_threads=1
cfg.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
cfg.enable_mem_pattern=False;cfg.enable_cpu_mem_arena=False
ss=ort.InferenceSession(str(P/'model.onnx'),cfg,providers=['CPUExecutionProvider'])
tok=Tokenizer.from_file(str(P/'tokenizer.json'))
tok.no_padding();tok.no_truncation()
docs=[r for r in db.execute('select doc,title from document order by doc')]
sent=[s for s, in db.execute('select body from sentence order by doc,ix')]
claim=[s for s, in db.execute("select body from claim where split!='test' order by id")]
full=[' '.join([title]+[s for s, in db.execute('select body from sentence where doc=? order by ix',(i,))]) for i,title in docs]
N=len(full)+len(claim)+len(sent)
mat=np.lib.format.open_memmap(z,'r+' if z.exists() else 'w+',dtype='float32',shape=(N,384))
start=0;log=I/'embed_progress.json'
profile=json.loads(log.read_text()) if log.exists() else []
for typ,group in zip(['claims','documents','sentences'],[claim,full,sent]):
    t=time.perf_counter();c=time.process_time()
    if any(x['type']==typ for x in profile):
        start+=len(group);continue
    tok.no_truncation()
    lens=np.array([len(tok.encode(x).ids) for x in group])
    tok.enable_truncation(max_length=256)
    order=np.argsort(lens,kind='stable')
    names={n.name for n in ss.get_inputs()}
    for j in range(0,len(group),24):
        ix=order[j:j+24];where=start+ix
        if np.allclose(np.linalg.norm(mat[where],axis=1),1,atol=1e-5):continue
        enc=tok.encode_batch([group[i] for i in ix])
        size=max(len(e.ids) for e in enc)
        for e in enc:e.pad(size)
        x={k:np.array([getattr(e,a) for e in enc],dtype=np.int64) for k,a in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')] if k in names}
        features=ss.run(None,x)[0]
        mask=x['attention_mask'][:,:,None].astype(np.float32)
        pooled=(features*mask).sum(1)/mask.sum(1)
        mat[where]=pooled/np.linalg.norm(pooled,axis=1,keepdims=True)
        if j%2400==0:mat.flush();print(typ,j,len(group))
    start+=len(group);mat.flush()
    profile.append(dict(type=typ,n=len(group),truncated=int(sum(lens>256)),seconds=time.perf_counter()-t,cpu=time.process_time()-c,bytes=len(group)*384*4))
    log.write_text(json.dumps(profile,indent=2))
    print(profile[-1])
assert np.allclose(np.linalg.norm(mat,axis=1),1,atol=1e-5)
Path('results/embeddings.json').write_text(json.dumps(profile,indent=2)+'\n')

