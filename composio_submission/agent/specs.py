"""Count HTTP method/path pairs in a named catalog snapshot."""
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from .sources import CACHE, ROOT, read, save

def inspect_spec(app_id,refresh=False):
    entry=read(ROOT/'specs.json').get(app_id)
    if not entry:
        return None
    url=entry['url']
    if not url.startswith('https://api.apis.guru/v2/specs/'):
        raise ValueError('Unexpected spec host')
    path=CACHE/('spec-'+hashlib.sha256(url.encode()).hexdigest()+'.json')
    if path.exists() and not refresh:
        return read(path)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'AppResearchAgent/1.0'}),timeout=20) as response:
        raw=response.read(24_000_001)
    if len(raw)>24_000_000:
        raise ValueError('Spec exceeds size limit')
    spec=json.loads(raw)
    methods={'get','put','post','delete','options','head','patch','trace'}
    count=sum(len(set(item)&methods) for item in spec['paths'].values())
    if not count:
        return None
    result={'value':'narrow' if count<20 else 'medium' if count<100 else 'broad',
            'status':'spec_count','operation_count':count,'spec_title':spec['info']['title'],
            'evidence':[{'url':url,'snippet':spec['info']['title'],'retrieved_at':datetime.now(timezone.utc).isoformat(),
                         'file_sha256':hashlib.sha256(raw).hexdigest(),'method':'Count HTTP operations under /paths in this catalog version.'}]}
    save(path,result)
    return result
