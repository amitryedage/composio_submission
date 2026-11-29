import copy
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from .sources import ROOT,CACHE,collect,fetch,read,save,roster
from .research import extract,verify,decide,unknown,cite
from . import model,review
from .specs import inspect_spec

def research(app,refresh=False,use_model=False):
    start=time.monotonic()
    runfile=CACHE/'runs'/(app['id']+'.json')
    if runfile.exists() and not refresh:
        plan=read(runfile)
        if plan.get('seeds',app['source_urls'])==app['source_urls']:
            pages=[fetch(url) for url in plan['pages']]
            errors=plan['errors']
        else:
            pages,errors=collect(app)
    else:
        pages,errors=collect(app,refresh)
    save(runfile,{'seeds':app['source_urls'],'pages':[p['requested'] for p in pages],'errors':errors})
    baseline=extract(pages[:1])
    grounded=extract(pages)
    verified=verify(copy.deepcopy(grounded),pages)
    usage=[]
    if use_model and pages:
        usage=model.enrich(app,pages,verified)
    try:
        breadth=inspect_spec(app['id'],refresh)
        if breadth:
            verified['api_breadth']=breadth
    except (OSError,ValueError) as exc:
        errors=errors+[{'url':read(ROOT/'specs.json')[app['id']]['url'],'error':str(exc)}]
    if verified['one_liner']['value'] is None:
        brand=re.escape(app['app_name'].split(' (')[0])
        definition=re.compile(r'(?:^|(?<=[.!?] ))(?:The )?'+brand+r" (?:is (?:an? |the )|helps |lets |allows |provides |enables )[^.!?\n]{15,185}[.!?]",re.I|re.M)
        for page in pages:
            match=definition.search(page['text'])
            if match:
                sentence=match.group(0)
                verified['one_liner']={'value':sentence,'evidence':[cite(page,sentence)],'status':'source_matched'}
                break
    for fields in (baseline,grounded,verified):
        decide(fields)
    final=copy.deepcopy(verified)
    changes=review.apply(ROOT/'source_notes.csv',app,pages,final)
    changes+=review.apply(ROOT/'eval/human.csv',app,pages,final,human=True)
    if changes:
        for key in ('buildability','main_blocker'):
            if final[key]['status']=='derived':
                final[key]=unknown()
        decide(final)
    return {'id':app['id'],'name':app['app_name'],'category':app['category'],'hint':app['website_hint'],
            'overview':app['overview'],'sources':[{'url':p['url'],'retrieved_at':p['retrieved_at']} for p in pages],
            'errors':errors,'baseline':baseline,'grounded':grounded,'verified':verified,'final':final,
            'changes':changes,'usage':usage,'elapsed_seconds':round(time.monotonic()-start,2),'_pages':pages}


def run(name=None,refresh=False,use_model=False,workers=8):
    if use_model and not os.getenv('OPENAI_API_KEY'):
        raise ValueError('Set OPENAI_API_KEY before using --model')
    rows=roster()
    if name:
        rows=[r for r in rows if name.casefold() in (r['id'],r['app_name'].casefold())]
        if not rows:
            raise ValueError('App not found. Add its public documentation URLs to apps.csv.')
    def job(a):
        return research(a,refresh,use_model)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(job,rows))
