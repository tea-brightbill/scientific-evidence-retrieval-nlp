"""Recompute final fitted linear margins from private design matrices and exported parameters."""
from pathlib import Path
import json,numpy as np
from common import base
from features import polar
def read(n):return json.loads(Path('results',n+'.json').read_text())
models=read('fit')['standardized']
f=np.load('private/index/features.npz',allow_pickle=False)
db,C,D,S=base()
pointer=f['sptr'];sc=f['scores']
def predict(name,x):
    m=models[name]
    # Move the intercept back to the original feature scale.
    w=np.array(m['coef'][0])/np.array(m['scale'])
    intercept=m['intercept'][0]-np.dot(w,m['mean'])
    return np.asarray(x)@w+intercept
pair={tuple(b):j for j,b in enumerate(f['pairs'])}
g=predict('gate',f['gate']);s=predict('sentence',f['sfeat'])
a=read('predictions');n=t=r=0;err=[]
for c,v in a.items():
    i=int(c)
    for b in v['docs']:
        d=b['doc'];j=pair[i,d];ix=slice(pointer[j],pointer[j+1])
        err.extend([abs(g[j]-b['g']),max(abs(s[ix]-np.array(b['score'])[:,4]))])
        z=polar(C[i],S[d],b['ix'],sc[ix])
        err.append(abs(predict('polarity',z)-b['l']))
        if 'ref' in b:
            z=polar(C[i],S[d],b['ref'],sc[ix])
            err.append(abs(predict('polarity',z)-b['oracle']))
            assert (predict('svm',z)>0)==b['svm'];r+=1
        n+=1;t+=len(b['score'])
assert max(err)<1e-9 and r==209
print('Raw-scale linear checks OK. Pairs',n,'sentences',t,'annotated signs',r,'max discrepancy',max(err))
