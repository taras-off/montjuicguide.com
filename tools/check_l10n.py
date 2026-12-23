#!/usr/bin/env python3
"""Compare a localized set with the EN masters: python3 tools/check_l10n.py fr"""
import re, sys, glob, os
def load(p):
    s = open(p, encoding='utf-8').read(); fm, b = re.match(r'---\n(.*?)\n---\n(.*)', s, re.S).groups(); return fm, b
for l in sys.argv[1:]:
    for p in sorted(glob.glob('content/en/*.md')):
        q = p.replace('/en/', f'/{l}/')
        if not os.path.exists(q): print('MISSING', q); continue
        fa, a = load(p); fb, b = load(q); err = []
        cnt = lambda rx, t: len(re.findall(rx, t, re.M))
        for name, rx in dict(h2=r'^## ', h3=r'^### ', rows=r'^\|', li=r'^- ', ol=r'^\d+\. ', faq=r'^\*\*[^*]+\?\*\*\s*$').items():
            if cnt(rx, a) != cnt(rx, b): err.append(f'{name} {cnt(rx,a)}->{cnt(rx,b)}')
        links = lambda t: sorted(re.findall(r'\]\((https?:[^)]+|/[^)]*)\)', t))
        if links(a) != links(b): err.append('links ' + str(set(links(a)) ^ set(links(b))) + f' {len(links(a))}->{len(links(b))}')
        if a.count('(#audio)') != b.count('(#audio)'): err.append(f"audio {a.count('(#audio)')}->{b.count('(#audio)')}")
        cells = lambda t: [x.count('|') for x in t.split('\n') if x.startswith('|')]
        if cells(a) != cells(b): err.append('table cells differ')
        num = lambda t: sorted(re.findall(r'\d+', re.sub(r'(?<=\d)[   .,](?=\d{3}(?!\d))', '', re.sub(r'https?:\S+', '', t))))
        from collections import Counter
        d = Counter(num(a)); e = Counter(num(b))
        miss = {k for k in d if k not in e}; new = {k for k in e if k not in d}
        if miss or new: err.append(f'numbers missing {sorted(miss)} new {sorted(new)}')
        T = re.search(r'seo_title: "(.*)"', fb).group(1); M = re.search(r'meta: "(.*)"', fb).group(1)
        H = re.search(r'h1: "(.*)"', fb).group(1)
        if len(T) > 60: err.append(f'title {len(T)}')
        if not 110 <= len(M) <= 165: err.append(f'meta {len(M)}')
        if '# ' + H + '\n' not in b: err.append('h1 mismatch')
        print(os.path.basename(q), len(a.split()), '->', len(b.split()), err or 'OK')
