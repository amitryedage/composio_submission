import csv
from collections import Counter
from .sources import ROOT, read
from .research import MULTI

def evaluate(records):
    by_id={r['id']:r for r in records}
    checks=[]
    held=set(read(ROOT/'eval/sample.json')['held_out'])
    with (ROOT/'eval/checks.csv').open(encoding='utf8') as f:
        for c in csv.DictReader(f):
            r=by_id.get(c['id'])
            if not r:
                continue
            for page in r['_pages']:
                if c['quote'] in page['text']:
                    outcomes={}
                    for stage in ('baseline','grounded','verified','final'):
                        value=r[stage][c['field']]['value']
                        outcomes[stage]=c['expected'] in value if isinstance(value,list) else value==c['expected']
                    checks.append(c|{'url':page['url'],'outcomes':outcomes})
                    break
    report={'sample':sorted(held),'checks':checks,'human':[]}
    gold=ROOT/'eval/gold.csv'
    if gold.exists():
        seen=set()
        with gold.open(encoding='utf8') as f:
            for c in csv.DictReader(f):
                key=(c['id'],c['field'])
                if key in seen or int(c['id']) not in held or not c['url'].startswith('https://') or not c['quote'].strip():
                    raise ValueError('Invalid or duplicate held-out label '+str(key))
                seen.add(key)
                if c['id'] not in by_id:
                    continue
                truth=sorted(c['value'].split('|')) if c['field'] in MULTI else c['value']
                scores={s:by_id[c['id']][s][c['field']]['value']==truth for s in ('baseline','grounded','verified','final')}
                report['human'].append(c|{'outcomes':scores})
    return report
