"""Optional local cross-check with the two pinned original AllenAI scoring files.
Use --resources to point at a private directory containing source/ and scorer/.
No model, corpus lookup service, package download or prediction submission.
"""
import csv,hashlib,json,sys,tempfile,argparse
from pathlib import Path
if not __debug__:raise RuntimeError('Assertions must be enabled')
opts=argparse.ArgumentParser()
opts.add_argument('--resources',default='private')
opts.add_argument('--check',action='store_true')
args=opts.parse_args();root=Path(args.resources).resolve()
read=lambda name:json.loads(Path(name).read_text(encoding='utf8'))
for r in read('evidence/upstream.json'):
    if r['file'].endswith('.py'):
        f=root/'scorer'/Path(r['file']).name
        b=f.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['git_blob']
for r in read('results/archive_inventory.json'):
    if r['used'] and Path(r['name']).name in ['corpus.jsonl','claims_dev.jsonl']:
        assert hashlib.sha256((root/'source'/Path(r['name']).name).read_bytes()).hexdigest()==r['sha256']
sys.path.insert(0,str(root))
from scorer import data,metrics
assert all(Path(m.__file__).resolve()==root/'scorer'/n for m,n in [(data,'data.py'),(metrics,'metrics.py')])
src=data.GoldDataset(root/'source/corpus.jsonl',root/'source/claims_dev.jsonl')
pred=read('results/predictions.json')
with open('exploratory/performance.csv',encoding='utf8') as f:expected={r['rule']:r for r in csv.DictReader(f)}
rows=[]
for label,prob in [('raw','raw'),('calibrated','p')]:
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'submission_format_local_only.jsonl'
        with path.open('w',encoding='utf8') as out:
            for i,a in pred.items():
                b=a['docs'][a['best']];j=max(range(3),key=a[prob].__getitem__)
                e={} if j==2 else {str(b['doc']):dict(sentences=b['ranks'][4][:3],label=['SUPPORT','CONTRADICT'][j])}
                print(json.dumps(dict(id=int(i),evidence=e)),file=out)
        tab=metrics.compute_metrics(data.PredictedDataset(src,path))
    row=dict(rule=label)
    for k in ['precision','recall','f1']:
        row[k]=float(tab['abstract_rationalized'][k])
        assert abs(row[k]-float(expected[label]['joint_'+k]))<1e-12
    rows.append(row)
dest=Path('exploratory/upstream.csv')
if not args.check:
    with dest.open('w',newline='',encoding='utf8') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
with dest.open(encoding='utf8') as stream:
    old=list(csv.DictReader(stream))
assert len(old)==2
for a,b in zip(rows,old):
    assert a['rule']==b['rule'] and all(abs(a[k]-float(b[k]))<1e-12 for k in ['precision','recall','f1'])
print('AllenAI abstract label + rationale agreement',rows)
