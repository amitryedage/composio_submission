"""Apply explicit source annotations only while their evidence is present."""
import csv
from .research import MULTI, VALUES, cite

def apply(path,app,pages,fields,human=False):
    if not path.exists():
        return []
    changes=[]
    with path.open(encoding='utf8') as f:
        for row in csv.DictReader(f):
            if row['id']!=app['id']:
                continue
            field,quote=row['field'],row['quote']
            values=row['value'].split('|') if field in MULTI else [row['value']]
            if field not in VALUES or any(v not in VALUES[field] for v in values) or not quote.strip():
                raise ValueError('Invalid annotation '+str(row))
            for page in pages:
                if human and page['url']!=row.get('url'):
                    continue
                if quote not in page['text']:
                    continue
                value=sorted(set(values)) if field in MULTI else row['value']
                prior=fields[field]['value']
                fields[field]={'value':value,'evidence':[cite(page,quote)],'status':'human_reviewed' if human else 'source_annotation','scope':row['scope']}
                changes.append({'field':field,'before':prior,'after':value,'source':page['url'],'human':human})
                break
            else:
                if human:
                    raise ValueError('Human correction has no matching source and quote for '+app['app_name']+' / '+field)
    return changes
