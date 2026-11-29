"""Optional tool-free model pass. Provider credentials never enter research pages."""
import json
import os
import urllib.request
from .sources import ROOT
from .research import MULTI, VALUES, cite, unknown, verify


def ask(prompt, payload):
    body={'model':os.environ.get('RESEARCH_MODEL','gpt-4o-mini'),'response_format':{'type':'json_object'},
          'messages':[{'role':'system','content':(ROOT/'prompts'/prompt).read_text()},
                      {'role':'user','content':json.dumps(payload,ensure_ascii=False)}]}
    req=urllib.request.Request('https://api.openai.com/v1/chat/completions',json.dumps(body).encode(),
        {'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPENAI_API_KEY']})
    with urllib.request.urlopen(req,timeout=75) as f:
        response=json.load(f)
    result=json.loads(response['choices'][0]['message']['content'])
    if not isinstance(result,dict):
        raise ValueError('Expected a JSON object')
    return result,response.get('usage',{})


def enrich(app,pages,fields):
    schema={k:v for k,v in VALUES.items() if k not in ('main_blocker','buildability')}
    payload={'app':app['app_name'],'allowed_values':schema,'list_fields':sorted(MULTI),
             'pages':[{'url':p['url'],'excerpt':p['text'][:10000]} for p in pages]}
    raw,usage=ask('extract.txt',payload)
    sources={p['url']:p for p in pages}
    for key,item in raw.items():
        if key not in (*schema,'one_liner') or not isinstance(item,dict):
            continue
        value=item.get('value')
        if key in MULTI:
            if not isinstance(value,list) or not value or any(v not in schema[key] for v in value):
                continue
            value=sorted(set(value))
        elif not isinstance(value,str) or (key!='one_liner' and value not in schema[key]) or len(value)>240:
            continue
        entries=item.get('evidence')
        if not isinstance(entries,list) or not entries:
            continue
        citations=[]
        for e in entries:
            if not isinstance(e,dict) or not isinstance(e.get('url'),str) or e['url'] not in sources:
                break
            snippet=e.get('snippet')
            if not isinstance(snippet,str) or not 8<=len(snippet)<=600 or snippet not in sources[e['url']]['text']:
                break
            citations.append(cite(sources[e['url']],snippet))
        else:
            fields[key]={'value':value,'evidence':citations,'status':'source_matched'}
    verify(fields,pages)
    claimed={k:v for k,v in fields.items() if v['value'] is not None}
    decisions,validation_usage=ask('verify.txt',payload|{'claims':claimed})
    for k in claimed:
        if decisions.get(k) is not True:
            fields[k]=unknown('Independent model check did not confirm the claim')
        else:
            fields[k]['status']='model_checked'
    return [usage,validation_usage]
