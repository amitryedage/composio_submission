"""Evidence extraction, source matching and conservative decision rules."""
import re
from collections import defaultdict

ACCESS = ['self_serve_free','self_serve_trial','paid_plan_required','admin_approval','partner_gated','contact_sales','vendor_approval']
VALUES = {
    'credential_path':['account_settings','admin_issued','bot_registration'],
    'auth_methods':['oauth2','api_key','basic','bearer_token','bot_token','personal_token','jwt','hmac','other'],
    'sandbox_access':ACCESS+['free_sandbox'],
    'production_access':ACCESS,
    'api_type':['rest','graphql','http_api','soap','cli','sdk_only'],
    'api_breadth':['narrow','medium','broad'],
    'existing_mcp':['official','community'],
    'main_blocker':['paid_plan','app_review','admin_approval','partner_program','contact_sales','no_public_api','not_an_api_product'],
    'buildability':['ready_now','ready_with_effort','blocked_needs_outreach','blocked_other','skill_or_cli']
}
FIELDS = ['one_liner',*VALUES]
MULTI = {'auth_methods','api_type'}

# Deliberately conservative patterns. Rule output is a lower bound on documented methods.
RULES = [
 ('credential_path','account_settings',r'(?:you can (?:create|generate)|create|generate) (?:an? |your |multiple )?(?:personal access token|API key) (?:in|from|either in|for your)[^.!?\n]{1,65}'),
 ('credential_path','admin_issued',r'only admin users can create API tokens|must have Organization Owner access to that organization'),
 ('credential_path','bot_registration',r'Obtaining a token is as simple as contacting @BotFather'),
 ('auth_methods','oauth2',r'\boauth\s*2(?:\.0)?\b'),
 ('auth_methods','api_key',r'\bAPI[ -]keys?\b'),
 ('auth_methods','basic',r'\b(?:HTTP )?Basic Auth(?:entication)?\b'),
 ('auth_methods','bearer_token',r'\bBearer (?:access )?tokens?\b|Authorization:\s*Bearer'),
 ('auth_methods','bot_token',r'unique authentication token when it is created|\bbot tokens?\b'),
 ('auth_methods','personal_token',r'\bpersonal access tokens?\b'),
 ('auth_methods','jwt',r'\bJSON Web Tokens?\b'),
 ('auth_methods','hmac',r'\bHMAC-SHA256\b'),
 ('api_type','rest',r'\bREST(?:ful)? API\b'),
 ('api_type','graphql',r'\bGraphQL API\b'),
 ('api_type','http_api',r'\bHTTP-based interface\b'),
 ('api_type','cli',r'This is a command-line interface \(CLI\)'),
 ('sandbox_access','free_sandbox',r'\bSandbox is a free\b'),
 ('production_access','paid_plan_required',r'API access (?:is (?:only )?available|requires) (?:on |with |a )?(?:a )?paid (?:plan|subscription)'),
 ('production_access','partner_gated',r'(?:API access|access to the API) requires (?:a |an )?(?:partner agreement|partnership)'),
 ('production_access','contact_sales',r'contact (?:our )?sales (?:team )?(?:to (?:request|obtain|enable) (?:production |API )?access)'),
 ('existing_mcp','official',r'(?:\bofficial\b.{0,40}MCP server|\bour (?:remote )?MCP server|GitHub.s MCP Server is|GitHub MCP Server is)'),
]

def unknown(reason='Insufficient evidence in retrieved sources'):
    return {'value':None,'evidence':[],'status':'unresolved','reason':reason}


def cite(page,snippet):
    return {k:page[k] for k in ('url','retrieved_at','text_sha256')} | {'snippet':snippet}


def match_quote(page, match):
    text=page['text']
    start=max(text.rfind('\n',0,match.start())+1,match.start()-100)
    stop=text.find('\n',match.end())
    end=min(stop if stop!=-1 else len(text),match.end()+125)
    return text[start:end].strip()


def candidates(pages):
    result=defaultdict(dict)
    for page in pages:
        for field,value,pattern in RULES:
            for m in re.finditer(pattern,page['text'],re.I):
                q=match_quote(page,m)
                # Exclude menus, unsupported options and obvious references to other providers.
                if len(q)<20 or re.search(r'\b(?:deprecated|no longer|not supported|does not support)\b',q,re.I):
                    continue
                if field=='auth_methods' and not re.search(r'auth|request|credential|token|generate|create|integrat|header|access|use your',q,re.I):
                    continue
                result[field].setdefault(value,cite(page,q))
                break
    return result


def extract(pages):
    fields={f:unknown() for f in FIELDS}
    for field,options in candidates(pages).items():
        if field not in MULTI and len(options)!=1:
            fields[field]=unknown('Retrieved sources support multiple values. Review scope.')
            continue
        fields[field]={'value':sorted(options) if field in MULTI else next(iter(options)),
                       'evidence':[e | {'supports':v} for v,e in options.items()],'status':'source_matched'}
    return fields


def verify(fields,pages):
    sources={p['url']:p for p in pages}
    for f,item in fields.items():
        if item['value'] is None:
            continue
        if not item['evidence'] or any(e['url'] not in sources or e['snippet'] not in sources[e['url']]['text'] for e in item['evidence']):
            fields[f]=unknown('Quoted text could not be verified')
    return fields


def decide(fields):
    api=fields['api_type']
    access=fields['production_access']
    mapping={'vendor_approval':('blocked_needs_outreach','app_review'),'paid_plan_required':('ready_with_effort','paid_plan'),'admin_approval':('ready_with_effort','admin_approval'),
             'partner_gated':('blocked_needs_outreach','partner_program'),'contact_sales':('blocked_needs_outreach','contact_sales')}
    if api['value']==['cli']:
        verdict,block,evidence='skill_or_cli','not_an_api_product',api['evidence']
    elif access['value'] in mapping:
        verdict,block=mapping[access['value']]
        evidence=access['evidence']
    elif access['value'] in ('self_serve_free','self_serve_trial') and api['value'] and fields['auth_methods']['value']:
        verdict,block='ready_now',None
        evidence=access['evidence']+api['evidence']+fields['auth_methods']['evidence']
    else:
        return
    for field,value in [('buildability',verdict),('main_blocker',block)]:
        if value is not None and fields[field]['value'] is None:
            fields[field]={'value':value,'evidence':evidence,'status':'derived'}
