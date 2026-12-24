"""Phone-width test of pages in all languages, with screenshots.
Usage: python3 -m http.server 8099 -d public &   then   python3 tools/shot.py <slug> [<slug> ...]   ("/" = home page)
Screenshots go to /tmp/shots."""
import sys, os, glob
from playwright.sync_api import sync_playwright
langs = sorted(os.path.basename(p) for p in glob.glob('content/*'))
os.makedirs('/tmp/shots', exist_ok=True)
with sync_playwright() as p:
    exe = '/usr/bin/google-chrome'
    b = p.chromium.launch(args=['--no-sandbox'], **({'executable_path': exe} if os.path.exists(exe) else {}))
    for slug in sys.argv[1:] or ['/']:
        s = slug.strip('/')
        for l in langs:
            u = ('/' if l == 'en' else f'/{l}/') + (s + '/' if s else '')
            for name, w in (('phone', 390), ('desktop', 1200)):
                pg = b.new_page(viewport={'width': w, 'height': 844}); er = []; pg.on('pageerror', lambda e: er.append(str(e)[:100]))
                pg.goto('http://localhost:8099' + u, wait_until='load')
                ov = pg.evaluate('document.documentElement.scrollWidth-innerWidth')
                print(u, name, 'OK' if ov <= 0 and not er else f'overflow {ov} {er}')
                if l in ('en', 'de'): pg.screenshot(path=f'/tmp/shots/{s or "home"}_{l}_{name}.jpg', type='jpeg', quality=55, full_page=True)
                pg.close()
