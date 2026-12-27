"""Optional reader, using the separately obtained corpus on this computer only."""
import json,sys
from pathlib import Path
if len(sys.argv)!=2:raise SystemExit("Supply a single numeric SciFact document ID.")
d=int(sys.argv[1])
with Path('private/source/corpus.jsonl').open(encoding='utf8') as f:
    for line in f:
        item=json.loads(line)
        if item['doc_id']==d:
            print('SciFact / S2ORC •',d,item['title'])
            for i,s in enumerate(item['abstract']):print(i,s)
            break
    else:raise SystemExit('Unknown ID')
