#!/usr/bin/env python3
"""Static site generator for montjuicguide.com (template: asakusatour.com).

Sources:  content/<lang>/NN-slug.md   (front matter + Markdown, EN master + localizations)
Output:   public/                     (Cloudflare build output directory)
Rebuild:  python3 build.py
Only languages present in content/ are published; the switcher, hreflang and sitemap list only those.

Product: [text](#audio) -> barcelonat3 (Montjuïc), Bókun experience 884618, sold through the site's own channel.
Cross-sell: Gothic Quarter (barcelonat1, 791418) and Gaudí (barcelonat4, 1191260) open the same Bókun window.
A guide that does not exist in the page language gets no card.
"""
import re, os, json, glob, html, datetime, sys
import markdown
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(ROOT, 'public')
BASE = 'https://montjuicguide.com'
CHANNEL = os.environ.get('BOKUN_CHANNEL') or open(os.path.join(ROOT, 'bokun_channel.txt')).read().strip()
PRODUCT = '884618'                                  # barcelonat3
SKU = 'barcelonat3'
TODAY = '2026-12-23'
SITE_NAME = 'Montjuïc Guide'
HERO = ('palace-sunset-768.webp', 'palace-sunset-1600.webp')
PRODUCT_IMG = 'traveller-towers.webp'

ALL_LANGS = ['en', 'es', 'de', 'it', 'pl', 'ru']   # the languages of the guide (ID codes sheet, 23 Dec 2026); no FR, no PT
LANGS = [l for l in ALL_LANGS if os.path.isdir(os.path.join(ROOT, 'content', l))]
LANG_NAME = {'en': 'English', 'es': 'Español', 'de': 'Deutsch', 'it': 'Italiano', 'pl': 'Polski', 'ru': 'Русский'}

TQ = '?partner=touringbee_limited-180893&amp;tq_campaign=montjuicguide'
TQ_CABLE = 'https://www.tiqets.com/en/barcelona-attractions-c66342/tickets-for-montjuic-cable-car-p974032/' + TQ
TQ_MIRO = 'https://www.tiqets.com/en/barcelona-attractions-c66342/tickets-for-fundacio-joan-miro-skip-the-line-p973973/' + TQ
BKG_HOTELS = 'https://www.booking.com/district/es/barcelona/poblesec.html?aid=1437498&amp;label=montjuicguide'
GOTHIC, GAUDI = '791418', '1191260'   # Bókun experiences; Gothic Quarter: EN ES FR DE IT PL RU, Gaudí: EN ES DE RU

# ---------------------------------------------------------------- UI strings
from ui_i18n import UI
T = {l: dict(d) for l, d in UI.items()}
for _l, _d in T.items():
    _d['trips_url'] = TQ_CABLE
    _d['d'] = [(img, a, b) for img, (a, b) in zip(['magic-fountain-night-card.webp', 'four-columns-card.webp', 'calatrava-tower-card.webp', 'miro-foundation-card.webp', 'teatre-grec-card.webp', 'montjuic-castle-card.webp'], _d['d'])]
    _d['pa'] = [(lab, h, m, u, img, b) for (lab, u, img), (h, m, b) in zip([('Tiqets', TQ_CABLE, 'cable-car-card.webp'), ('Tiqets', TQ_MIRO, 'miro-foundation-card.webp'), ('Booking.com', BKG_HOTELS, 'tapas-card.webp')], _d['pa'])]
from ui_i18n import ALT, MENU_LABEL, GUIDE_NOTE, QUICK, FAQ_H

def _img(fn):
    w, h = Image.open(os.path.join(PUB, 'img', fn)).size
    return (fn, w, h)
IMG = {k: _img(v + '.webp') for k, v in {
 'sunset': 'palace-sunset', 'palace': 'palace-fountains', 'rainbow': 'magic-fountain-day', 'traveller': 'traveller-towers', 'columns': 'four-columns',
 'espanya': 'placa-espanya', 'terrace': 'palace-terrace-view', 'palms': 'montjuic-gardens', 'calatrava': 'calatrava-tower', 'stadium': 'olympic-stadium',
 'miro': 'miro-foundation', 'ramparts': 'castle-ramparts', 'castle': 'montjuic-castle', 'fountain': 'magic-fountain-night', 'towers': 'venetian-towers',
 'mies': 'mies-pavilion', 'cable': 'cable-car', 'grec': 'teatre-grec', 'devil': 'satan-fountain', 'sculpt': 'sculpture-garden', 'tapas': 'tapas'}.items()}
PLACE = {
 '':  [(2, 'terrace'), (4, 'castle'), (6, 'fountain'), (10, 'espanya')],   # pillar: why, tickets, when, where to stay
 'montjuic-self-guided-walking-tour': [(2, 'columns'), (5, 'towers'), (6, 'sculpt')],
 'montjuic-castle-tickets-opening-hours': [(1, 'castle'), (3, 'cable'), (6, 'rainbow')],
 'how-to-visit-montjuic': [(1, 'terrace'), (3, 'palms'), (7, 'tapas')],
 'things-to-see-on-montjuic': [],
 'montjuic-guided-vs-self-guided-tour': [(2, 'ramparts'), (4, 'traveller')],
 'best-time-to-visit-montjuic': [(2, 'sunset'), (3, 'fountain'), (7, 'grec')],
 'how-to-get-to-montjuic': [(4, 'cable'), (5, 'palace')],
}
SEE_SLUG = 'things-to-see-on-montjuic'
SEE_PHOTOS = (('1', 'towers'), ('2', 'fountain'), ('3', 'columns'), ('4', 'mies'), ('6', 'terrace'), ('8', 'calatrava'), ('9', 'miro'), ('10', 'devil'), ('13', 'castle'))
SELF_SLUG = 'montjuic-self-guided-walking-tour'
DISC_NUMS = ('2', '3', '8', '9', '10', '13')


# ---------------------------------------------------------------- helpers
def path_for(lang, slug):
    s = f'{slug}/' if slug else ''
    return f'/{s}' if lang == 'en' else f'/{lang}/{s}'

def bokun(lang, cls='btn bokunButton', text=None, campaign='article', product=None):
    product = product or PRODUCT
    q = f'?lang={lang}' if lang != 'en' else ''
    src = f'https://widgets.bokun.io/online-sales/{CHANNEL}/experience/{product}?partialView=1' + (f'&amp;lang={lang}' if lang != 'en' else '')
    href = f'https://widgets.bokun.io/online-sales/{CHANNEL}/experience/{product}{q}'
    return f'<a class="{cls}" href="{href}" data-src="{src}">{text or T[lang]["buy"]}</a>'

def parse(fn):
    s = open(fn, encoding='utf-8').read()
    fm, body = re.match(r'---\n(.*?)\n---\n(.*)', s, re.S).groups()
    meta = {}
    for line in fm.splitlines():
        m = re.match(r'(\w+):\s*"(.*?)"', line)
        if m: meta[m.group(1)] = m.group(2)
        else:
            m = re.match(r'(\w+):\s*(\S.*)$', line)
            if m: meta.setdefault(m.group(1), m.group(2).split('#')[0].strip().strip('"'))
    body = re.split(r'\n### (PRODUCTION NOTES|ЗАМЕТКИ ДЛЯ РЕДАКТОРА)', body)[0]
    body = re.sub(r'\n---\s*$', '\n', body.rstrip()) + '\n'
    slug = meta['slug'].strip('/')
    slug = re.sub(r'^(?:ru|es|de|it|pl)(?:/|$)', '', slug)
    meta['slug'] = slug
    return meta, body

def slugify(t):
    t = re.sub(r'<[^>]+>', '', t).lower()
    tr = str.maketrans({'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'c','ч':'ch','ш':'sh','щ':'sch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya'})
    t = t.translate(tr).replace('ł', 'l').replace('ß', 'ss')
    import unicodedata
    t = unicodedata.normalize('NFKD', t)
    if re.search(r'[\u1100-\u11ff]', t):   # Korean headings keep Hangul ids
        t = unicodedata.normalize('NFC', t); return re.sub(r'[^a-z0-9\uac00-\ud7a3]+', '-', t).strip('-')[:60]
    t = t.encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')[:60]

def text_of(h):
    return html.unescape(re.sub(r'<[^>]+>', '', h)).strip()

def fig_html(key, lang):
    fn, w, hh = IMG[key]
    cls = ' class="tall"' if hh > w else ''
    return f'<figure{cls}><img src="/img/{fn}" width="{w}" height="{hh}" loading="lazy" decoding="async" alt="{ALT[lang][key]}"></figure>\n'

# ---------------------------------------------------------------- map of the hill (places only, never the guide's route)
# Coordinates: OpenStreetMap, 23 Dec 2026. Level 1-4 as in the article "How to visit".
MAP_PLACES = [
 (41.37533, 2.14944, 1, "Plaça d'Espanya", 'Площадь Испании'), (41.37116, 2.15174, 1, 'Magic Fountain', 'Волшебный фонтан'),
 (41.37056, 2.14996, 1, 'Mies van der Rohe Pavilion', 'Павильон Миса ван дер Роэ'), (41.36860, 2.15346, 2, 'Museu Nacional (MNAC)', 'Национальный музей (MNAC)'),
 (41.36955, 2.14676, 2, 'Poble Espanyol', 'Испанская деревня'), (41.36699, 2.15213, 2, 'Historic Botanical Garden', 'Исторический ботанический сад'),
 (41.36472, 2.15565, 3, 'Olympic Stadium', 'Олимпийский стадион'), (41.36864, 2.16008, 3, 'Fundació Joan Miró', 'Фонд Жоана Миро'),
 (41.36951, 2.15965, 3, 'Teatre Grec', 'Греческий театр'), (41.36874, 2.16347, 3, 'Funicular and Montjuïc Cable Car', 'Фуникулёр и канатка Монжуика'),
 (41.37090, 2.17221, 3, 'Port Cable Car (Miramar)', 'Портовая канатка (Мирамар)'), (41.36710, 2.17145, 3, 'Cactus garden', 'Сад кактусов'),
 (41.36668, 2.16946, 4, "Mirador de l'Alcalde", 'Мирадор-дель-Алькальде'), (41.36338, 2.16614, 4, 'Montjuïc Castle', 'Замок Монжуик')]
MAP_T = {'en': ('Show the map of the hill', '14 places · the map loads from OpenStreetMap when you tap', ['The foot', 'The palace', 'The middle', 'The top'], 'Map of Montjuïc with the main places'),
         'ru': ('Показать карту горы', '14 мест · карта загрузится с OpenStreetMap, когда вы нажмёте', ['Подножие', 'Дворец', 'Середина', 'Вершина'], 'Карта Монжуика с главными местами'),
         'es': ('Mostrar el mapa de la montaña', '14 lugares · el mapa se carga desde OpenStreetMap cuando lo tocas', ['Al pie', 'El palacio', 'La zona media', 'La cima'], 'Mapa de Montjuic con los lugares principales'),
         'de': ('Karte des Bergs anzeigen', '14 Orte · die Karte wird erst beim Antippen von OpenStreetMap geladen', ['Am Fuß', 'Der Palast', 'Die Mitte', 'Der Gipfel'], 'Karte des Montjuïc mit den wichtigsten Orten'),
         'it': ('Mostra la mappa della collina', '14 luoghi · la mappa si carica da OpenStreetMap quando la tocchi', ['Ai piedi', 'Il palazzo', 'La fascia centrale', 'La cima'], 'Mappa del Montjuïc con i luoghi principali'),
         'pl': ('Pokaż mapę wzgórza', '14 miejsc · mapa wczyta się z OpenStreetMap po dotknięciu', ['Podnóże', 'Pałac', 'Środek', 'Szczyt'], 'Mapa Montjuïc z najważniejszymi miejscami')}
MAP_NAMES = {   # same order as MAP_PLACES
 'es': ['Plaza de España', 'Fuente Mágica', 'Pabellón Mies van der Rohe', 'Museu Nacional (MNAC)', 'Poble Espanyol', 'Jardín Botánico Histórico', 'Estadio Olímpico', 'Fundació Joan Miró', 'Teatre Grec', 'Funicular y teleférico de Montjuic', 'Teleférico del Puerto (Miramar)', 'Jardín de cactus', 'Mirador del Alcalde', 'Castillo de Montjuic'],
 'de': ["Plaça d'Espanya", 'Magischer Brunnen', 'Mies-van-der-Rohe-Pavillon', 'Museu Nacional (MNAC)', 'Poble Espanyol', 'Historischer Botanischer Garten', 'Olympiastadion', 'Fundació Joan Miró', 'Teatre Grec', 'Standseilbahn und Montjuïc-Seilbahn', 'Hafenseilbahn (Miramar)', 'Kakteengarten', "Mirador de l'Alcalde", 'Castell de Montjuïc'],
 'it': ["Plaça d'Espanya", 'Fontana Magica', 'Padiglione Mies van der Rohe', 'Museu Nacional (MNAC)', 'Poble Espanyol', 'Giardino botanico storico', 'Stadio Olimpico', 'Fundació Joan Miró', 'Teatre Grec', 'Funicolare e funivia del Montjuïc', 'Funivia del porto (Miramar)', 'Giardino dei cactus', "Mirador de l'Alcalde", 'Castello di Montjuïc'],
 'pl': ["Plaça d'Espanya", 'Magiczna Fontanna', 'Pawilon Miesa van der Rohe', 'Museu Nacional (MNAC)', 'Poble Espanyol', 'Historyczny Ogród Botaniczny', 'Stadion Olimpijski', 'Fundació Joan Miró', 'Teatre Grec', 'Funikular i kolejka na Montjuïc', 'Kolejka portowa (Miramar)', 'Ogród kaktusów', "Mirador de l'Alcalde", 'Zamek Montjuïc']}
MAP_COL = ['#0b69b0', '#b3541e', '#2e7d4f', '#7a3e9d']
def map_html(lang):
    btn, note, lv, aria = MAP_T[lang]
    nm = MAP_NAMES.get(lang)
    pts = json.dumps([[a, b, l, nm[i] if nm else ru if lang == 'ru' else e] for i, (a, b, l, e, ru) in enumerate(MAP_PLACES)], ensure_ascii=False)
    leg = ''.join(f'<span><i style="background:{c}"></i>{html.escape(x)}</span>' for c, x in zip(MAP_COL, lv))
    return f'''<div class="mapbox"><div id="hillmap" role="region" aria-label="{aria}"><button type="button" class="btn" id="mapbtn">{btn}</button><span class="small">{note}</span></div><div class="maplegend">{leg}</div></div>
<script>document.getElementById("mapbtn").addEventListener("click",function(){{var b=document.getElementById("hillmap"),P={pts},C={json.dumps(MAP_COL)};this.disabled=true;
var c=document.createElement("link");c.rel="stylesheet";c.href="/lib/leaflet.css";document.head.appendChild(c);
var s=document.createElement("script");s.src="/lib/leaflet.js";s.onload=function(){{b.innerHTML="";b.className="on";var m=L.map(b,{{scrollWheelZoom:false}});
L.tileLayer("https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png",{{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}}).addTo(m);
var g=L.featureGroup(P.map(function(p){{return L.circleMarker([p[0],p[1]],{{radius:9,color:"#fff",weight:2,fillColor:C[p[2]-1],fillOpacity:1}}).bindPopup(p[3]).bindTooltip(p[3])}})).addTo(m);m.fitBounds(g.getBounds(),{{padding:[24,24]}})}};document.head.appendChild(s)}});</script>
'''

# ---------------------------------------------------------------- body transform
def transform(body_md, lang, slug):
    h = markdown.markdown(body_md, extensions=['tables', 'sane_lists'])
    # H1 comes out of the hero, remove it from the body
    m = re.search(r'<h1>(.*?)</h1>', h, re.S); h1 = text_of(m.group(1)) if m else ''
    h = re.sub(r'<h1>.*?</h1>\s*', '', h, count=1, flags=re.S)
    h = h.replace('<hr />', '')
    # audio-guide links -> Bókun openers (inline) ; CTA-only paragraphs -> button
    def cta(m):
        txt = m.group(1)
        return f'<p class="ctawrap">{bokun(lang, "btn bokunButton", txt)}</p>'
    h = re.sub(r'<p><a href="#audio">(.*?)</a></p>', cta, h)
    h = re.sub(r'<a href="#audio">(.*?)</a>',
               lambda m: bokun(lang, 'bokunButton inlinebuy', m.group(1)).replace('<a ', '<a target="_blank" rel="noopener" ', 1), h)
    # internal links: localize
    if lang != 'en':
        h = re.sub(r'href="/(?!' + lang + r'/)', f'href="/{lang}/', h)
    # external links
    def ext(m):
        url = m.group(1)
        if 'bokun.io' in url: return m.group(0)
        sponsored = any(k in url for k in ('tiqets.com', 'getyourguide.com', 'booking.com', 'headout.com'))
        url = localize_ota(url, lang)
        if lang != 'en': url = re.sub(r'^https://carcassonnetour\.com/$', f'https://carcassonnetour.com/{lang}/', url)
        rel = 'noopener sponsored' if sponsored else 'noopener'
        return f'<a href="{url}" target="_blank" rel="{rel}"'
    h = re.sub(r'<a href="(https?://[^"]+)"', ext, h)
    # tables
    h = h.replace('<table>', '<div class="tablewrap"><table class="cmp">').replace('</table>', '</table></div>')
    h = re.sub(r'<thead>\s*<tr>\s*(<th>\s*</th>\s*)+</tr>\s*</thead>', '', h)   # empty header rows (key/value tables)
    # quick answer box: first paragraph starting with bold "Quick answer:"/"Коротко:"
    h = re.sub(r'<p><strong>(' + re.escape(QUICK[lang]) + r')</strong>(.*?)</p>',
               r'<div class="quick"><p><strong>\1</strong>\2</p></div>', h, count=1, flags=re.S)
    # H2 ids + ToC + FAQ
    toc = []
    def hid(m):
        t = m.group(1); i = slugify(t)
        toc.append((i, text_of(t)))
        return f'<h2 id="{i}">{t}</h2>'
    h = re.sub(r'<h2>(.*?)</h2>', hid, h)
    # FAQ: paragraphs "<strong>Q?</strong>\nA" inside the FAQ section
    faq = []
    fm = re.search(r'(<h2 id="[^"]+">(' + re.escape(FAQ_H[lang]) + r')</h2>)(.*?)(?=<h2 )', h, re.S)
    if fm:
        block = fm.group(3); items = []
        for q, a in re.findall(r'<p><strong>(.*?)</strong>\s*(.*?)</p>', block, re.S):
            faq.append((text_of(q), text_of(a)))
            items.append(f'<details class="faq"><summary>{q}</summary><p>{a.strip()}</p></details>')
        h = h.replace(fm.group(0), fm.group(1) + '\n' + '\n'.join(items) + '\n')
    # images after the n-th H2 section (before the next H2)
    places = PLACE.get(slug, [])
    if slug == SEE_SLUG:
        places = []
    parts = re.split(r'(?=<h2 id=)', h)
    for idx, key in sorted(places, reverse=True):
        if idx < len(parts):
            parts[idx] += fig_html(key, lang)
    h = ''.join(parts)
    h = h.replace('<!--MAP-->', map_html(lang)) if '<!--MAP-->' in h else h
    if slug == SEE_SLUG:
        # put photos beside the sections they show (after the section heading's text, before the next H2)
        for num, key in SEE_PHOTOS:
            mm = re.search(r'<h2 id="' + num + r'-[^"]*">', h)
            if mm:
                fig = fig_html(key, lang)
                endp = h.find('</p>', mm.end())
                if endp > 0: h = h[:endp + 4] + '\n' + fig + h[endp + 4:]
    if slug:   # articles: the audio-guide block right after the introduction
        first = re.search(r'<h2 id=', h)
        if first: h = h[:first.start()] + product_block(lang) + h[first.start():]
    return h1, h, toc, faq

ICON = {
 'off': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M2 2l20 20"/><path d="M5 12.5a11 11 0 0 1 14 0"/><path d="M8.5 16a6 6 0 0 1 7 0"/><circle cx="12" cy="19.5" r="1"/></svg>',
 'pin': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>',
 'route': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7"/></svg>',
 'globe': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></svg>',
 'phone': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="7" y="3" width="10" height="18" rx="2"/><line x1="11" y1="18" x2="13" y2="18"/></svg>',
 'clock': '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>',
}
FEAT_ICONS = ['off', 'pin', 'route', 'globe', 'phone', 'clock']
CHIP_ICONS = ['pin', 'off', 'globe', 'clock', 'phone']

def product_block(lang, uid='pc'):
    t = T[lang]
    feats = ''.join(f'<li>{ICON[i]} {f}</li>' for i, f in zip(FEAT_ICONS, t['pc_f']))
    return f'''<div class="product-card" id="product">
<img class="pc-img" width="1024" height="683" loading="lazy" decoding="async" src="/img/{PRODUCT_IMG}" alt="{t["pc_alt"]}">
<div class="pc-body">
<div class="pc-rating"><b>{t["pc_rating"]}</b> · {t["pc_users"]}</div>
<h3>{t["pc_title"]}<span class="badge">{t["pc_badge"]}</span></h3>
<div class="pc-price">{t["pc_price"]} <small>{t["pc_access"]}</small></div>
<ul class="features">{feats}</ul>
<div class="pc-btns">{bokun(lang, "btn bokunButton", t["pc_buy"])}<button type="button" class="btn outline" onclick="var a=document.getElementById('{uid}-audio');a.paused?a.play():a.pause();">{t["pc_demo"]}</button></div>
<p class="small pc-hint">{t["pc_hint"]}</p>
<audio id="{uid}-audio" preload="none" src="/audio/{SKU}_{lang}_intro.mp3"></audio>
</div></div>
''' + buy_toast(lang)

def buy_toast(lang):
    """Bókun always preselects English in the order form and has no URL parameter for it (checked 22 Dec 2026),
    so on the other language versions a note stays above the open order window."""
    msg = T[lang].get('buy_toast')
    if not msg: return ''
    return f'''<div class="buytoast" id="buytoast" role="status" hidden><span>{msg}</span><button type="button" aria-label="{T[lang]["close"]}">×</button></div>
<script>(function(){{var t=document.getElementById('buytoast'),h;function off(){{t.hidden=true;clearTimeout(h)}}t.querySelector('button').onclick=off;
document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a.bokunButton');if(!a)return;document.body.appendChild(t);t.hidden=false;clearTimeout(h);h=setTimeout(off,60000)}},true)}})();</script>
'''

def product_card(lang):
    t = T[lang]
    return f'''<div class="tbcard" id="product">
<img src="/img/four-columns-card.webp" width="132" height="96" loading="lazy" alt="" class="tbthumb">
<div><p class="tbh">{t["card_h"]}</p>
<p>{t["card_p"]}</p>
<p class="tbmeta">{t["card_meta"]}</p>
{bokun(lang, "btn bokunButton", t["buy"])}</div>
</div>
'''

# ---------------------------------------------------------------- chrome
CSS = open(os.path.join(ROOT, 'site.css'), encoding='utf-8').read()

def header(lang, slug, menu, paths=None):
    t = T[lang]; root = path_for(lang, '')
    items = '\n'.join(f'<a href="{path_for(lang, s)}">{html.escape(lbl)}</a>' for s, lbl in menu if s)
    nav = ''.join('<a%s href="%s" hreflang="%s">%s</a>' % (' class="on"' if l == lang else '', (paths[l] if paths else path_for(l, slug)), l, l.upper()) for l in LANGS)
    return f'''<a class="skip" href="#main">{t["skip"]}</a><header class="top"><div class="wrap topbar">
<a class="brand" href="{root}"><img src="/img/logo.png" width="30" height="30" alt="Montjuïc Guide logo">{t["brand_a"]}<span>{t["brand_b"]}</span></a>
<div class="navr"><details class="menu"><summary>{t["guides"]} ▾</summary><div class="dropdown">
{items}
<a class="all" href="{root}guides/">{t["all_guides"]} &rarr;</a>
</div></details>
<nav class="lang">{nav}</nav></div>
</div></header>'''

def footer(lang):
    t = T[lang]; root = path_for(lang, '')
    langs = ''.join(f'<a href="{path_for(l, "")}">{LANG_NAME[l]}</a>' for l in LANGS)
    pp = '/privacy-policy' if lang == 'en' else f'/{lang}/privacy-policy'
    ad = '/affiliate-disclosure' if lang == 'en' else f'/{lang}/affiliate-disclosure'
    return f'''<footer><div class="wrap"><div class="fcols">
<div><div class="fbrand">{t["brand_a"]}<span>{t["brand_b"]}</span></div><p class="small">{t["project"]}</p></div>
<div><h3>{t["explore"]}</h3><a href="{root}{SELF_SLUG}/">{t["app"]}</a><a href="{root}guides/">{t["all_guides"]}</a><a href="{SHOP.get(lang, SHOP["en"])}" target="_blank" rel="noopener">{t["all_tours"]}</a></div>
<div><h3>{t["legal"]}</h3><a href="{pp}">{t["privacy"]}</a><a href="https://touringbee.com/terms-and-conditions-of-use/" target="_blank" rel="noopener">{t["terms"]}{"" if lang == "en" else " (EN)"}</a><a href="{ad}">{t["disclosure"]}</a><a href="#" onclick="if(window.zaraz&&zaraz.showConsentModal){{zaraz.showConsentModal();}}return false;">{t["cookies"]}</a></div>
<div><h3>{t["contact"]}</h3><a href="mailto:info@touringbee.com">info@touringbee.com</a><a href="https://www.instagram.com/touringbeeapp" target="_blank" rel="noopener">Instagram</a></div>
<div><h3>{t["languages"]}</h3>{langs}</div>
</div>
<div class="fbottom">© 2026 {SITE_NAME} · TouringBee Limited<div class="small">{t["footer_note"]}</div></div>
</div></footer>'''

BOKUN_JS = """<script>/* Bókun engine: lazy (first interaction or 3 s), never on load; first tap on mobile is caught and replayed */
(function(){var st=0,q=null;function load(){if(st)return;st=1;var s=document.createElement('script');s.async=true;
s.src='https://widgets.bokun.io/assets/javascripts/apps/build/BokunWidgetsLoader.js?bookingChannelUUID=%s';
s.onload=function(){st=2;if(q){var el=q;q=null;setTimeout(function(){el.click();},700);}};document.body.appendChild(s);}
['mouseover','touchstart','scroll','keydown','pointerdown'].forEach(function(e){window.addEventListener(e,load,{once:true,passive:true});});setTimeout(load,3000);
document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a.bokunButton');if(!a||st===2||a.dataset.tbq)return;
e.preventDefault();a.dataset.tbq='1';q=a;load();setTimeout(function(){if(q===a){q=null;window.location.href=a.href;}},5000);},true);})();</script>""" % CHANNEL

def sticky(lang):
    t = T[lang]
    return f'''<div class="stickybuy" id="stickybuy"><div class="p">{t["sticky_title"]} <small>{t["sticky_sub"]}</small></div>{bokun(lang, "btn bokunButton", t["buy_short"])}</div>
<script>(function(){{var b=document.getElementById('stickybuy');var f=document.querySelector('footer'),fv=false;if(f&&'IntersectionObserver' in window){{new IntersectionObserver(function(e){{fv=e[0].isIntersecting;s();}}).observe(f);}}function s(){{b.classList.toggle('show',window.scrollY>700&&!fv)}}window.addEventListener('scroll',s,{{passive:true}});s();}})();</script>'''

def head(lang, slug, title, desc, jsonld, langs_avail, og_type='article', noindex=False):
    url = BASE + path_for(lang, slug)
    alts = '\n'.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{path_for(l, slug)}">' for l in langs_avail)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{path_for("en", slug)}">'
    rob = '<meta name="robots" content="noindex">\n' if noindex else ''
    return f'''<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
{rob}<link rel="canonical" href="{url}">
{alts}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/img/palace-sunset.webp">
<meta property="og:locale" content="{lang}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" href="/favicon-32.png">
<link rel="apple-touch-icon" href="/favicon-180.png">
<link rel="preload" as="image" href="/img/{HERO[0]}" media="(max-width:767px)">
<link rel="preload" as="image" href="/img/{HERO[1]}" media="(min-width:768px)">
<style>{CSS}</style>
<script type="application/ld+json">{jsonld}</script>
</head>
<body><script>try{{localStorage.setItem('_zaraz___zarazConsentLanguage','"{lang}"')}}catch(e){{}}</script>
'''

def jsonld(lang, slug, title, desc, h1, faq, crumbs, is_pillar):
    url = BASE + path_for(lang, slug)
    g = [{"@type": "Article", "@id": url + "#article", "headline": h1, "description": desc, "inLanguage": lang,
          "url": url, "mainEntityOfPage": url, "image": BASE + "/img/" + HERO[1],
          "datePublished": TODAY, "dateModified": TODAY,
          "author": {"@type": "Person", "name": "Eugene", "worksFor": {"@type": "Organization", "name": "TouringBee"}},
          "publisher": {"@type": "Organization", "name": "TouringBee", "url": "https://touringbee.com/", "logo": {"@type": "ImageObject", "url": BASE + "/favicon-180.png"}}},
         {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(crumbs)]}]
    if faq:
        g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})
    if is_pillar:
        g.append({"@type": "Product", "name": T[lang]['pc_title'],
                  "description": T[lang]['card_p'], "image": BASE + "/img/" + PRODUCT_IMG, "sku": SKU,
                  "brand": {"@type": "Brand", "name": "TouringBee"},
                  "offers": {"@type": "Offer", "price": "9.99", "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
                             "url": url}})
    return json.dumps({"@context": "https://schema.org", "@graph": g}, ensure_ascii=False)

# ---------------------------------------------------------------- pages
def landing(lang, bodyhtml, toc):
    t = T[lang]
    root = path_for(lang, '')
    chips = ''.join(f'<div>{ICON[i]} {c}</div>' for i, c in zip(CHIP_ICONS, t['chips']))
    m = re.search(r'<h2 id="[^"]+">(' + re.escape(FAQ_H[lang]) + r')</h2>', bodyhtml)
    main_part, tail = (bodyhtml[:m.start()], bodyhtml[m.start():]) if m else (bodyhtml, '')
    parts = re.split(r'(?=<h2 id=)', main_part)
    # parts: 0 intro, 1 at a glance, 2 why, 3 what to see, 4 tickets, 5 how long, 6 when, 7 before you go,
    #        8 guided vs self, 9 getting there, 10 where to stay, 11 tips, 12 mistakes
    assert len(parts) == 13, (lang, len(parts))
    # "at a glance" table -> fact tiles
    def tiles(sec):
        rows = re.findall(r'<tr>\s*<td><strong>(.*?)</strong></td>\s*<td>(.*?)</td>\s*</tr>', sec, re.S)
        if not rows: return sec
        grid = '<div class="facts">' + ''.join(f'<div class="fact"><div class="fk">{k}</div><div class="fv">{v}</div></div>' for k, v in rows) + '</div>'
        return re.sub(r'<div class="tablewrap">.*?</div>|<table>.*?</table>', grid, sec, count=1, flags=re.S)
    parts[1] = tiles(parts[1])
    tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc)
    see = root + SEE_SLUG + '/'
    disc = ''.join(f'<a class="stop" href="{see}#{SEE_ANCHOR[lang].get(n, "")}"><img width="800" height="533" loading="lazy" decoding="async" src="/img/{img}" alt=""><div class="s-body"><h3>{h}</h3><p>{p}</p></div></a>' for (img, h, p), n in zip(t['d'], DISC_NUMS))
    steps = ''.join(f'<div class="step"><h3>{a}</h3><p>{b}</p></div>' for a, b in t['how'])
    def pcard(i):
        lab, h, meta, u, img, btn = t['pa'][i]
        return f'<div class="partner inline"><img width="800" height="533" loading="lazy" src="/img/{img}" alt=""><div class="p-body"><div class="plabel">{lab} · {t["ad"]}</div><h3>{h}</h3><div class="meta">{meta}</div><a class="btn" href="{localize_ota(u, lang)}" target="_blank" rel="noopener sponsored">{btn}</a></div></div>'
    mt = [(*t['mt'][k][:2], pid, img, t['mt'][k][2]) for k, pid, img in (('gothic', GOTHIC, 'gothic-tb-800.webp'), ('gaudi', GAUDI, 'gaudi-tb-800.webp')) if k in t['mt']]
    tours = ''.join(f'<div class="tour"><img width="800" height="533" loading="lazy" src="/img/{img}" alt="{html.escape(n)}"><div class="t-body"><div class="plabel">TouringBee</div><h3>{n}</h3><p>{d_}</p><div class="meta">{t["mt_meta"]}</div>{bokun(lang, "btn bokunButton", btn, product=pid)}</div></div>' for n, d_, pid, img, btn in mt)
    au = ''.join(f'<p>{p}</p>' for p in t['au_p'])
    more = f'<section id="more-tours" class="land alt"><div class="wrap">\n<h2>{t["mt_h"]}</h2><p>{t["mt_p"]}</p>\n<div class="tours">{tours}</div>\n</div></section>\n' if mt else ''
    def prose(*xs): return '<section class="land"><div class="wrap prose">' + ''.join(xs) + '</div></section>\n'
    return f"""<div class="hero"><div class="wrap">
<div class="rating">{t["h_rating"]}</div>
<h1>{html.escape(H1_CACHE[lang])}</h1>
<p class="hsub">{t["h_sub"]}</p>
<div class="hbtns2">
{bokun(lang, "btn big bokunButton", t["h_buy"])}
<a class="btn ghost" href="#preview" onclick="var a=document.getElementById('pv-audio');if(a){{a.play();}}">{t["h_preview"]}</a>
<a class="btn ghost" href="#inside">{t["h_inside"]}</a>
</div></div></div>
<div id="preview" class="preview"><h2>{t["pv_h"]}</h2><p>{t["pv_p"]}</p><audio id="pv-audio" controls preload="none" src="/audio/{SKU}_{lang}_intro.mp3"></audio></div>
<section id="inside" class="land"><div class="wrap center">
<h2>{t["in_h"]}</h2>
<p class="lead">{t["in_p"]}</p>
<div class="hl">{chips}</div>
{product_block(lang, "home")}
</div></section>
{prose('<details class="toc"><summary>' + t["toc"] + '</summary><ol>' + tocs + '</ol></details>', parts[0], parts[1], parts[2])}<section class="land alt"><div class="wrap">
<h2>{t["d_h"]}</h2><p>{t["d_p"]}</p>
<div class="grid">{disc}</div>
<p class="center" style="margin-top:22px">{bokun(lang, "btn bokunButton", t["pc_buy"] + " — " + t["pc_price"])}</p>
</div></section>
{prose(parts[3], parts[4], pcard(0), parts[5], parts[6])}<section class="land alt"><div class="wrap prose memo">{parts[7]}</div></section>
{prose(parts[8])}<section id="how" class="land"><div class="wrap">
<h2>{t["how_h"]}</h2>
<div class="steps">{steps}</div>
<p class="center" style="margin-top:22px">{bokun(lang, "btn bokunButton", t["how_btn"])}</p>
<div class="prose" style="margin-top:28px">{pcard(1)}</div>
</div></section>
{prose(parts[9])}{more}{prose(parts[10], pcard(2), parts[11], parts[12])}{prose(tail)}<section class="land"><div class="wrap prose">
<h2>{t["au_h"]}</h2>
<div class="authorbox"><img src="/img/author-eugene.webp" width="104" height="104" loading="lazy" alt="Eugene"><div>{au}</div></div>
<p class="disc">{t["aff_line"]}</p>
</div></section>
<section class="final"><div class="wrap">
<h2>{t["fi_h"]}</h2><p>{t["fi_p"]}</p>
{bokun(lang, "btn bokunButton", t["fi_btn"])}
</div></section>
"""

H1_CACHE = {}
SHOP = {'en': 'https://touringbee.com/shop-tbee/', 'ru': 'https://touringbee.com/ru/shop-tbee-ru/', 'es': 'https://touringbee.com/es/shop-tbee-es/',
        'fr': 'https://touringbee.com/fr/shop-tbee-fr/', 'de': 'https://touringbee.com/de/shop-tbee-de/', 'pl': 'https://touringbee.com/pl/shop-tbee-pl/'}
def _see_anchors(lang):
    out = {}
    fn = os.path.join(ROOT, 'content', lang, '05-things-to-see.md')
    for line in open(fn, encoding='utf-8'):
        m = re.match(r'## (\d+)\. ', line)
        if m: out[m.group(1)] = slugify(line[3:].strip())
    return out
class _SA(dict):
    def __missing__(self, k):
        v = self[k] = _see_anchors(k); return v
SEE_ANCHOR = _SA()

def write(rel, s):
    p = os.path.join(PUB, rel.lstrip('/'))
    if p.endswith('/'): p += 'index.html'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    s = re.sub(r'(\d) (€|%|°C)', '\\1\u00a0\\2', s)   # keep "12 €" on one line
    open(p, 'w', encoding='utf-8').write(s)

def build_lang(lang, arts, menu):
    t = T[lang]
    for meta, body, langs_avail in arts:
        slug = meta['slug']; is_pillar = slug == ''
        h1, bodyhtml, toc, faq = transform(body, lang, slug)
        if is_pillar: H1_CACHE[lang] = h1
        crumbs = [(t['home'], path_for(lang, ''))] + ([] if is_pillar else [(h1, path_for(lang, slug))])
        ld = jsonld(lang, slug, meta['seo_title'], meta['meta'], h1, faq, crumbs, is_pillar)
        out = head(lang, slug, meta['seo_title'], meta['meta'], ld, langs_avail, og_type='website' if is_pillar else 'article')
        out += header(lang, slug, menu) + '\n<main id="main">\n'
        tocs = ''.join(f'<li><a href="#{i}">{html.escape(x)}</a></li>' for i, x in toc)
        if is_pillar:
            out += landing(lang, bodyhtml, toc)
            out += f'''</main>
{footer(lang)}
{sticky(lang)}
{BOKUN_JS}
</body></html>
'''
            write(path_for(lang, slug), out)
            continue
        else:
            out += f'''<div class="arthero"><div class="wrap">
<div class="crumbs"><a href="{path_for(lang, "")}">{t["home"]}</a> › {html.escape(h1)}</div>
<h1>{html.escape(h1)}</h1>
<p class="byline">{t["byline"]}</p>
<div class="hbtns">{bokun(lang, "btn bokunButton", t["buy"])}
<a class="btn outline" href="{localize_ota(t["trips_url"], lang)}" target="_blank" rel="noopener sponsored">{t["trips_btn"]}</a></div>
</div></div>
'''
        out += f'''<div class="wrap prose">
<details class="toc"><summary>{t["toc"]}</summary><ol>{tocs}</ol></details>
{bodyhtml}
<p class="disc">{t["aff_line"]}</p>
</div>
</main>
{footer(lang)}
{sticky(lang)}
{BOKUN_JS}
</body></html>
'''
        write(path_for(lang, slug), out)
    # guides index
    items = ''.join(f'<li><a href="{path_for(lang, s)}">{html.escape(l)}</a><div class="small">{html.escape(GUIDE_NOTE.get(lang, {}).get(s, ""))}</div></li>' for s, l in menu)
    ld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": t['guides_h1'], "url": BASE + path_for(lang, 'guides'), "inLanguage": lang}, ensure_ascii=False)
    out = head(lang, 'guides', t['guides_title'] + ' | TouringBee', t['guides_desc'], ld, LANGS, 'website')
    out += header(lang, 'guides', menu) + f'''<main id="main"><div class="arthero"><div class="wrap"><h1>{t["guides_h1"]}</h1><p>{t["guides_desc"]}</p></div></div>
<div class="wrap prose"><ul class="related">{items}</ul>{product_block(lang)}</div></main>{footer(lang)}{BOKUN_JS}</body></html>'''
    write(path_for(lang, 'guides'), out)

def legal_pages():
    for lang in LANGS:
        pre = '' if lang == 'en' else f'/{lang}'
        src = os.path.join(ROOT, 'legal', f'{lang}.json')
        if not os.path.exists(src): src = os.path.join(ROOT, 'legal', 'en.json')
        L = json.load(open(src, encoding='utf-8'))
        for key in ('privacy', 'disclosure'):
            page = L[key]; fn = 'privacy-policy.html' if key == 'privacy' else 'affiliate-disclosure.html'
            url = BASE + f'{pre}/{fn[:-5]}'
            lp = {l: ('' if l == 'en' else '/' + l) + '/' + fn[:-5] for l in LANGS}
            out = f'''<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page["title"])} | {SITE_NAME}</title><meta name="description" content="{html.escape(page["title"])}"><link rel="canonical" href="{url}">
{"".join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{p}">' for l, p in lp.items())}<link rel="alternate" hreflang="x-default" href="{BASE}{lp["en"]}">
<link rel="icon" href="/favicon.ico" sizes="any"><style>{CSS}</style></head><body><script>try{{localStorage.setItem('_zaraz___zarazConsentLanguage','"{lang}"')}}catch(e){{}}</script>
{header(lang, "", MENU[lang], lp)}<main id="main"><div class="arthero"><div class="wrap"><h1>{html.escape(page["title"])}</h1></div></div><div class="wrap prose">{page["html"]}</div></main>{footer(lang)}</body></html>'''
            write(f'{pre}/{fn}', out)

MENU = {}

def localize_ota(url, lang):
    """Point partner links at the reader's language version."""
    gyg = 'en-gb' if lang == 'en' else f'{lang}-{lang}'
    url = re.sub(r'(https://www\.getyourguide\.com/)(?![a-z]{2}-[a-z]{2}/)', rf'\g<1>{gyg}/', url)
    if lang in TIQETS_LANGS: url = re.sub(r'(https://www\.tiqets\.com/)en/', rf'\g<1>{lang}/', url)
    return re.sub(r'(https://www\.booking\.com/[^?"]*?)(?:\.[a-z-]{2,5})?\.html', r'\1.' + ('en-gb' if lang == 'en' else lang) + '.html', url)
TIQETS_LANGS = ('es', 'de', 'it', 'pl', 'ru')

def main():
    if not re.fullmatch(r'[0-9a-f-]{36}', CHANNEL or ''):
        raise SystemExit('Set BOKUN_CHANNEL (the montjuicguide.com Bókun booking channel UUID) before building.')
    arts_by_lang = {}
    for lang in LANGS:
        arts = []
        for fn in sorted(glob.glob(os.path.join(ROOT, 'content', lang, '*.md'))):
            meta, body = parse(fn)
            arts.append((meta, body))
        arts_by_lang[lang] = arts
    slugs_by_lang = {l: {m['slug'] for m, _ in a} for l, a in arts_by_lang.items()}
    for lang, arts in arts_by_lang.items():
        menu = []
        for meta, body in arts:
            h1 = re.search(r'^# (.+)$', body, re.M).group(1)
            short = meta.get('menu') or h1.split(':')[0] if meta['slug'] else None
            if meta['slug']: menu.append((meta['slug'], MENU_LABEL[lang].get(meta['slug'], h1)))
        MENU[lang] = menu
    for lang, arts in arts_by_lang.items():
        triples = [(m, b, [l for l in LANGS if m['slug'] in slugs_by_lang[l]]) for m, b in arts]
        build_lang(lang, triples, MENU[lang])
    legal_pages()
    # 404
    t = T['en']
    for l in LANGS:
        tl = T[l]; root = path_for(l, '')
        write(('/404.html' if l == 'en' else f'/{l}/404.html'), f'''<!DOCTYPE html><html lang="{l}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{tl["nf_title"]}</title><meta name="robots" content="noindex"><style>{CSS}</style></head><body><script>try{{localStorage.setItem('_zaraz___zarazConsentLanguage','"{l}"')}}catch(e){{}}</script>{header(l, "", MENU[l])}<main id="main"><div class="wrap prose"><h1>{tl["nf_title"]}</h1><p>{tl["nf_p"]} <a href="{root}">{SITE_NAME}</a></p></div></main>{footer(l)}</body></html>''')
    # sitemap
    urls = []
    for lang, arts in arts_by_lang.items():
        for m, _ in arts + [({'slug': 'guides'}, None)]:
            s = m['slug']
            av = [l for l in LANGS if s == 'guides' or s in slugs_by_lang[l]]
            alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{path_for(l, s)}"/>' for l in av)
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}{path_for("en", s)}"/>'
            urls.append(f'<url><loc>{BASE}{path_for(lang, s)}</loc><lastmod>{TODAY}</lastmod>{alts}</url>')
    write('/sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + '\n'.join(urls) + '\n</urlset>\n')
    write('/robots.txt', f'User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n')
    lines = ['# Montjuïc Guide', '', '> Independent guide to visiting Montjuïc in Barcelona on your own: castle tickets and free Sundays, the Montjuïc Cable Car and the Port Cable Car, bus 150 and the funicular, Magic Fountain show times, viewpoints, gardens, the Olympic Ring, the Miró and the Museu Nacional, plus the TouringBee self-guided audio walk (23 stops from Plaça d\'Espanya to the castle, about 1 hour of audio, €9.99, offline, 6 languages: EN, ES, DE, IT, PL, RU).', '']
    for lang in LANGS:
        lines.append(f'## {LANG_NAME[lang]}')
        lines.append(f'- [{T[lang]["home"]}]({BASE}{path_for(lang, "")})')
        for s, l in MENU[lang]: lines.append(f'- [{l}]({BASE}{path_for(lang, s)})')
        lines.append('')
    write('/llms.txt', '\n'.join(lines))
    print('built:', LANGS)

if __name__ == '__main__':
    main()
