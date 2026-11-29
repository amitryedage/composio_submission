import csv
import hashlib
import html
import io
import json
from collections import Counter,defaultdict
from pathlib import Path
from .sources import ROOT,save
from .research import FIELDS
from .evaluate import evaluate

def counts(rows,key):
    c=Counter()
    for r in rows:
        val=r['final'][key]['value']
        c.update(val if isinstance(val,list) else [val or 'unresolved'])
    return dict(c.most_common())

def csv_text(columns,rows):
    buf=io.StringIO()
    w=csv.writer(buf)
    w.writerow(columns)
    w.writerows(rows)
    return buf.getvalue()

def publish(records,dest):
    dest.mkdir(parents=True,exist_ok=True)
    evaluation=evaluate(records)
    summary={key:counts(records,key) for key in FIELDS if key!='one_liner'}
    summary['categories']={cat:counts([r for r in records if r['category']==cat],'production_access') for cat in sorted({r['category'] for r in records})}
    result=[{k:v for k,v in r.items() if k not in ('_pages','baseline','grounded','verified')} for r in records]
    files={'results_final.json':result,'patterns.json':summary,'accuracy_report.json':evaluation}
    for key in ('baseline','grounded','verified'):
        files[key+'.json']=[{'id':r['id'],'fields':r[key]} for r in records]
    for name,value in files.items():
        save(dest/name,value)
    def val(item):
        v=item['value']
        return '|'.join(v) if isinstance(v,list) else v or ''
    (dest/'results.csv').write_text(csv_text(['id','name','category','overview',*FIELDS,'evidence_json'],[
        [r['id'],r['name'],r['category'],r['overview'],*[val(r['final'][k]) for k in FIELDS],json.dumps({k:v['evidence'] for k,v in r['final'].items() if v['evidence']},ensure_ascii=False)] for r in result]),encoding='utf8')
    (dest/'review_queue.csv').write_text(csv_text(['id','name','field','reason','sources'],[
        [r['id'],r['name'],k,v['reason'],' | '.join(p['url'] for p in r['sources'])] for r in result for k,v in r['final'].items() if v['value'] is None]),encoding='utf8')
    payload={'rows':result,'patterns':summary,'report':evaluation}
    embedded=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    site=(ROOT/'site/template.html').read_text().replace('/*STYLES*/',(ROOT/'site/style.css').read_text()).replace('/*SCRIPT*/',(ROOT/'site/app.js').read_text()).replace('DATA_GOES_HERE',embedded)
    (dest/'index.html').write_text(site,encoding='utf8')
    names=[*files,'results.csv','review_queue.csv','index.html']
    save(dest/'manifest.json',{n:hashlib.sha256((dest/n).read_bytes()).hexdigest() for n in names})
