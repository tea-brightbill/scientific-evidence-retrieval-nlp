"""Optional run against two audited AllenAI modules in private/scorer."""
import json,hashlib,sys
from pathlib import Path
J=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
for r in J('evidence/upstream.json'):
    if r['file'].endswith('.py'):
        f=Path('private/scorer')/Path(r['file']).name
        b=f.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['git_blob']
sys.path.insert(0,str(Path('private').resolve()))
from scorer import data,metrics
g=data.GoldDataset('private/source/corpus.jsonl','private/source/claims_dev.jsonl')
p='private/index/official.jsonl'
with open(p,'w',encoding='utf8') as out:
    for i,v in J('results/predictions.json').items():
        b=v['docs'][v['best']];label=v['decision']
        e={} if label==2 else {str(b['doc']):dict(sentences=b['ix'],label=['SUPPORT','CONTRADICT'][label])}
        print(json.dumps(dict(id=int(i),evidence=e)),file=out)
score=metrics.compute_metrics(data.PredictedDataset(g,p))
our=J('results/official.json')
for k,col in score.items():
    local='abstract_label' if k=='abstract_label_only' else k
    for m,v in col.items():assert abs(our[local][m]-v)<1e-12
print('AllenAI score agreement',score.to_string())
score.to_csv('evidence/upstream_scoring.csv',lineterminator='\n')

