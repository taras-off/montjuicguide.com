"""Numbers the Master Editorial Brief asks for. Usage: python3 tools/brief_check.py [en|es|...]   (default: en)"""
import re, glob, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ui_i18n import QUICK, FAQ_H
BAN = ['hidden gem', 'must-see', 'must see', 'breathtaking', 'rich history', 'iconic', 'vibrant', 'ultimate guide', 'something for everyone', 'nestled', 'boasts', 'coming soon']
TIPS = ('tips', 'совет', 'consejos', 'tipps', 'consigli', 'wskazówki'); MIS = ('mistake', 'ошибк', 'errores', 'fehler', 'errori', 'błędy')
W = lambda t: len(re.findall(r"[^\W_][\w’'.,€-]*", re.sub(r'\]\([^)]*\)', ']', t)))
for l in sys.argv[1:] or ['en']:
    for f in sorted(glob.glob(f'content/{l}/*.md')):
        b = open(f, encoding='utf-8').read().split('---\n', 2)[2]; secs = re.split(r'\n## ', b)
        q = re.search(r'\*\*' + re.escape(QUICK[l]) + r'\*\*(.*)', b); intro = secs[0].split(q.group(0))[-1] if q else secs[0]
        sec = lambda keys: next((x for x in reversed(secs[1:]) if any(k in x.split('\n')[0].lower() for k in keys)), '')
        li = lambda t: len(re.findall(r'^- ', t, re.M)); v = dict(words=W(b), quick=W(q.group(1)) if q else 0, intro=W(intro),
            tables=len(re.findall(r'^\|[-| :]+\|$', b, re.M)), tips=li(sec(TIPS)), mistakes=li(sec(MIS)), faq=len(re.findall(r'^\*\*.*\?\*\*', b, re.M)), audio=b.count('(#audio)'))
        lim = dict(words=(1800, 3500) if l == 'en' else (1300, 3600), quick=(38, 66), intro=(120, 270), tables=(3, 99), tips=(8, 12), mistakes=(4, 6), faq=(5, 8), audio=(1, 3))
        bad = [f'{k}={v[k]}' for k, (a, z) in lim.items() if not a <= v[k] <= z] + [x for x in BAN if x in b.lower()]
        print(os.path.basename(f), v, 'CHECK ' + ', '.join(bad) if bad else 'OK')
