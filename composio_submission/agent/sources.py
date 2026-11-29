"""Read public HTTPS documents; never execute page content."""
import concurrent.futures
import csv
import hashlib
import ipaddress
import json
import os
import re
import socket
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / '.cache'
MAX_BYTES = 3_000_000


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=path.parent, delete=False) as f:
        json.dump(value, f, indent=2, ensure_ascii=False)
    os.replace(f.name, path)


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def public(url):
    u = urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.port not in (None,443):
        raise ValueError('Expected public HTTPS URL')
    ips = socket.getaddrinfo(u.hostname, 443, type=socket.SOCK_STREAM)
    if not ips or any(not ipaddress.ip_address(i[4][0]).is_global for i in ips):
        raise ValueError('Non-public destination')
    return url


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        return super().redirect_request(req, fp, code, msg, hdrs, public(newurl))


class Document(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.links, self.hidden = [], [], []
        self.description = ''

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('script','style','svg','nav','footer','noscript'):
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag == 'meta' and a.get('name') == 'description':
            self.description = a.get('content') or ''
        if tag == 'a' and a.get('href'):
            self.links.append(a['href'])
        if tag in ('p','div','h1','h2','h3','li','br','tr','pre'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()
        if not self.hidden and tag in ('p','li','div','pre','h1','h2','h3'):
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def fetch(url, refresh=False):
    path = CACHE / (hashlib.sha256(url.encode()).hexdigest()+'.json')
    if path.exists() and not refresh:
        page = read(path)
        if hashlib.sha256(page['text'].encode()).hexdigest() == page['text_sha256']:
            return page
    req = urllib.request.Request(public(url), headers={'User-Agent':'AppResearchAgent/1.0 (public developer documentation)'})
    for attempt in range(2):
        try:
            with urllib.request.build_opener(Redirect()).open(req, timeout=9) as res:
                raw = res.read(MAX_BYTES + 1)
                mime, final = res.headers.get_content_type(), res.url
                if mime not in ('text/html','text/plain','text/markdown','application/xhtml+xml'):
                    raise ValueError('Unsupported document type '+mime)
            break
        except urllib.error.HTTPError as exc:
            if attempt or exc.code not in (429,502,503,504):
                raise
            time.sleep(1)
    source = raw[:MAX_BYTES].decode('utf8','replace')
    doc = Document()
    if 'html' in mime:
        doc.feed(source)
        source = ''.join(doc.parts)
    lines = [' '.join(line.split()) for line in source.splitlines()]
    content = '\n'.join(line for line in lines if line)
    links = set()
    for href in doc.links:
        dst = urljoin(final,href).split('#')[0]
        if urlsplit(dst).hostname == urlsplit(final).hostname and dst != final and '?' not in dst:
            if re.search(r'/(?:[^/?]*/){0,6}(?:authentication|authorization|api-reference|rest-api|developer-api|mcp-server)/?$',dst,re.I):
                links.add(dst)
    page = dict(url=final, requested=url, text=content, description=doc.description, links=sorted(links,key=lambda x:(len(x),x))[:8],
                retrieved_at=datetime.now(timezone.utc).isoformat(), text_sha256=hashlib.sha256(content.encode()).hexdigest(), truncated=len(raw)>MAX_BYTES)
    save(path,page)
    return page


def collect(app, refresh=False):
    seeds = list(dict.fromkeys(filter(None,app['source_urls'].split('|'))))
    pages, errors, seen = [], [], set()
    for turn in range(2):
        for url in seeds:
            if url in seen:
                continue
            seen.add(url)
            try:
                pages.append(fetch(url,refresh))
            except (OSError,ValueError,urllib.error.URLError) as exc:
                errors.append({'url':url,'error':str(exc)[:240]})
        seeds = list(dict.fromkeys(link for page in pages for link in page['links'] if link not in seen))[:2]
    return pages,errors


def roster():
    with (ROOT/'apps.csv').open(encoding='utf8') as f:
        rows=list(csv.DictReader(f))
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate roster IDs')
    return rows
