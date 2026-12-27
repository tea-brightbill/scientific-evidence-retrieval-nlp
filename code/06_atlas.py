"""Build the standalone evidence browser with permitted claims and numeric outputs only."""
import csv,json,sqlite3,sys
from pathlib import Path
R=Path('results')
def read(k):return json.loads((R/(k+'.json')).read_text(encoding='utf8'))
def tab(k):return list(csv.DictReader((R/(k+'.csv')).open(encoding='utf8')))
if '--reuse-claims' in sys.argv:
    # Rebuild from the licensed text already embedded in the checked release.
    text=Path('explorer/index.html').read_text(encoding='utf8')
    old=json.loads(text.split('<script id="payload" type="application/json">')[1].split('</script>')[0])
    claims={r['id']:r['text'] for r in old['items']}
else:
    claims=dict(sqlite3.connect('private/index/study.sqlite').execute("select id,body from claim where split='dev'"))
assert len(claims)==300
design={a['id']:a for a in read('design')}
pred=read('predictions');rank=read('rankings');items=[]
for r in tab('pipeline'):
    c=r['id'];a=pred[c];i=int(c)
    item={k:int(float(v)) if k not in ('stage','stratum','confidence') else v for k,v in r.items() if v}
    item.update(rawDecision=max(range(3),key=a['raw'].__getitem__),text=claims[i],gold=design[i]['gold'],p=a['p'],confidence=max(a['p']),rank={m:s[c] for m,s in rank.items()},
        docs=[{k:b[k] for k in ('doc','ranks','l')} for b in a['docs'] if b['doc'] in rank['R6'][c]['d'][:5] or str(b['doc']) in design[i]['gold']])
    items.append(item)
payload=dict(items=items,ret=[a for a in tab('retrieval') if a['cohort']=='all'],dec=tab('decomposition')[0],select=tab('selective'),off=read('official'))
src=Path('code/atlas_template.html').read_text(encoding='utf8')
Path('explorer/index.html').write_text(src.replace('__PAYLOAD__',json.dumps(payload,separators=(',',':'),ensure_ascii=True).replace('<',r'\u003c')),encoding='utf8')
print('Atlas',len(items),'claims',sum(len(x['docs']) for x in items),'comparison papers')
