"""Optional second retrieval for a flagged URL from the curated roster.
Install Playwright and its Chromium binary before running this optional command.
"""
import argparse
import hashlib
from datetime import datetime,timezone
from urllib.parse import urlsplit
from .sources import ROOT, public,roster,save

def main():
    from playwright.sync_api import sync_playwright
    p=argparse.ArgumentParser()
    p.add_argument('app_id')
    p.add_argument('url')
    p.add_argument('--quote',required=True)
    a=p.parse_args()
    app=next((r for r in roster() if r['id']==a.app_id),None)
    if not app or a.url not in app['source_urls'].split('|') or not a.quote.strip():
        p.error('Choose a roster seed URL and nonempty quote')
    target=public(a.url)
    origin=urlsplit(target).hostname
    with sync_playwright() as pw:
        browser=pw.chromium.launch(chromium_sandbox=True)
        context=browser.new_context(accept_downloads=False,service_workers='block')
        def allow(route):
            try:
                u=public(route.request.url)
                if urlsplit(u).hostname==origin and route.request.method=='GET':
                    route.continue_()
                    return
            except (OSError,ValueError):
                pass
            route.abort()
        context.route('**/*',allow)
        tab=context.new_page()
        response=tab.goto(target,wait_until='domcontentloaded',timeout=20000)
        if not response or not response.ok:
            raise ValueError('Page did not load successfully')
        try:
            tab.get_by_text(a.quote,exact=False).first.wait_for(timeout=5000)
        except Exception:
            pass
        text=' '.join(tab.locator('body').inner_text().split())
        item={'id':a.app_id,'url':tab.url,'quote':a.quote,'found':' '.join(a.quote.split()) in text,
              'timestamp':datetime.now(timezone.utc).isoformat(),'text_sha256':hashlib.sha256(text.encode()).hexdigest()}
        browser.close()
    out=ROOT/'eval'/'browser'/(hashlib.sha256((a.url+a.quote).encode()).hexdigest()+'.json')
    save(out,item)
    print(out,'matched' if item['found'] else 'not found')

if __name__=='__main__':
    main()
