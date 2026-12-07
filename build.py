"""Static site generator for ruggierorusso.com (IT + EN)."""
import json, os, re, html, sys
from PIL import Image
import forms_pages as FP
import extras as XP
import seo as SEO
import servizi as SV

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(ROOT, 'site')
DOMAIN = 'https://ruggierorusso.com'
cat = json.load(open(os.path.join(ROOT, 'catalogo.json'), encoding='utf-8'))
E = html.escape

# shrink logos once
for f, h in (('logo-r.png', 360), ('logo-full.png', 300)):
    p = os.path.join(SITE, 'assets', f); im = Image.open(p)
    if im.height > h:
        im.thumbnail((10000, h), Image.LANCZOS); im.save(p, optimize=True)

FIX = {'Gautier': 'Gaultier', 'Museuem': 'Museum', 'Gautier for Storage Museuem': 'Gaultier for Storage Museum'}
TITLE_FIX = {'4GIVENESS': '4Giveness', 'PERLAROUGE': 'Perlarouge', 'MEJEM': 'Mejem', 'MOYA': 'Moya', 'SCISCI': 'Scisci'}
FEATURED = ['dalila', 'marzia-editorial-02', 'scisci', 'dimensione-danza', 'line-of-light', 'mercii', 'dieci-terre',
            'disclaimer', 'timeless', 'hevo', 'moya', 'shop-art', 'marzia-street', 'vitamina-tu', 'dacabo']
CATS = {'FASHION': ('Fashion', 'Fashion'), 'STILL-LIFE': ('Still-life', 'Still-life'), 'ADVERTISING': ('Advertising', 'Advertising')}

def credits(lines):
    out = []
    for ln in lines:
        for a, b in FIX.items(): ln = ln.replace(a, b)
        m = re.match(r'\s*([A-Za-z &\-]+?)\s*[:;]\s*(.+)$', ln)
        if m: out.append((m.group(1).strip().upper().replace('MAKEUP', 'MAKE-UP'), m.group(2).strip()))
        elif ln.strip(): out.append(('', ln.strip()))
    return out

imgs = sorted(os.listdir(os.path.join(SITE, 'img')))
P = []
for p in cat['progetti']:
    files = [f for f in imgs if re.fullmatch(re.escape(p['s']) + r'-\d\d\.jpg', f)]
    if not files: continue
    sizes = [Image.open(os.path.join(SITE, 'img', f)).size for f in files]
    cover_i = 0
    if p.get('cv') in p['i']: cover_i = p['i'].index(p['cv'])
    P.append(dict(s=p['s'], t=TITLE_FIX.get(p['t'], p['t']), cat=p['cat'], cr=credits(p['cr']),
                  files=list(zip(files, sizes)), cover=files[min(cover_i, len(files) - 1)]))
# ---- Versioni WebP leggere (640 e 1200 px) per telefono e computer ----
_WCACHE = {}
def wv(f):
    """Ritorna [(percorso_relativo_webp, larghezza)] per img/<f>, creando i file se mancano."""
    if f in _WCACHE: return _WCACHE[f]
    src = os.path.join(SITE, 'img', f); out = []
    try:
        im = None
        W, H = Image.open(src).size
        for tw in (640, 1200):
            w_ = min(tw, W); name = f"w/{os.path.splitext(f)[0]}-{tw}.webp"; dst = os.path.join(SITE, 'img', name)
            if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
                if im is None: im = Image.open(src).convert('RGB')
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                (im if w_ == W else im.resize((w_, round(H * w_ / W)), Image.LANCZOS)).save(dst, 'WEBP', quality=80, method=4)
            if not out or out[-1][1] != w_: out.append((name, w_))
    except Exception:
        out = []
    _WCACHE[f] = out
    return out
def wsrc(f, up, size=1200):
    v = wv(f)
    if not v: return f'{up}img/{f}'
    return f'{up}img/' + (v[-1][0] if size >= 1200 else v[0][0])
def wset(f, up):
    v = wv(f)
    return ', '.join(f'{up}img/{n} {w}w' for n, w in v)
order = {s: i for i, s in enumerate(FEATURED)}
P.sort(key=lambda x: (order.get(x['s'], 100), cat['progetti'].index(next(c for c in cat['progetti'] if c['s'] == x['s']))))

# ---- Instagram (written by instagram_sync.py) ----
IG = []
igp = os.path.join(ROOT, 'instagram.json')
if os.path.exists(igp):
    IG = [x for x in json.load(open(igp, encoding='utf-8')).get('posts', []) if x.get('files')]
    IG.sort(key=lambda x: x['ts'], reverse=True)
    for post in reversed(IG):
        cap = post.get('caption') or ''
        if '#portfolio' not in cap.lower(): continue
        lines = [l.strip() for l in cap.splitlines() if l.strip()]
        title = re.sub(r'#[\w-]+', '', lines[0]).strip() if lines else ''
        title = title or 'Instagram'
        tags = {t.lower() for t in re.findall(r'#([\w-]+)', cap)}
        c = 'FASHION' if 'fashion' in tags else 'STILL-LIFE' if (tags & {'stilllife', 'still-life', 'stillife'}) else 'ADVERTISING'
        cr = credits([l for l in lines[1:] if re.match(r'\s*[A-Za-z &\-]+\s*:', l)])
        slug = (re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:40] or 'ig') + '-' + post['id'][-5:]
        files = [(f, Image.open(os.path.join(SITE, 'img', f)).size) for f in post['files']]
        P.insert(0, dict(s=slug, t=title, cat=c, cr=cr, files=files, cover=files[0][0]))
print('progetti', len(P), 'foto', sum(len(x['files']) for x in P))

T = {
 'it': dict(lang='it', works='Lavori', studio='ERRE studio', about='Chi sono', contact='Contatti', other='EN',
   tag='Fotografo · Fashion · Still-life · Advertising', avail='Disponibile per nuovi progetti',
   index='Indice lavori', all='Tutti', back='Indice lavori', prev='Progetto precedente', next='Progetto successivo',
   similar='Un progetto simile?', write='Scrivimi', photos='foto', studio_t='Lo studio di Barletta, rinnovato di recente, dove nascono campagne, editoriali e still-life. Set luce professionali e postazione di post-produzione.',
   about_t="Fotografo professionista da oltre vent'anni. Lavoro per brand, agenzie e magazine nella moda, nello still-life e nella pubblicità, in studio e in location, integrando gli strumenti di intelligenza artificiale nel mio flusso di lavoro.",
   clients='Hanno scelto il mio lavoro', project='Hai un progetto?', meta='Ruggiero Russo, fotografo fashion, still life e advertising a Barletta (Puglia): campagne, editoriali e foto prodotto per brand e agenzie.',
   notfound='Pagina non trovata', diary='Diario', diary_all='Tutto il diario', diary_p='diario.html', diary_t='Il diario di lavoro: tutti i post pubblicati su Instagram, aggiornati in automatico.', follow='Segui su Instagram', home='Torna alla home', close='Chiudi', dir='lavori', open_photo='Apri la foto'),
 'en': dict(lang='en', works='Works', studio='ERRE studio', about='About', contact='Contact', other='IT',
   tag='Photographer · Fashion · Still-life · Advertising', avail='Available for new projects',
   index='Index of works', all='All', back='Index of works', prev='Previous project', next='Next project',
   similar='A similar project?', write='Get in touch', photos='photos', studio_t='My recently renovated studio in Barletta, Italy, where campaigns, editorials and still-life are made. Professional lighting sets and a post-production suite.',
   about_t='Professional photographer for over twenty years. I work for brands, agencies and magazines in fashion, still-life and advertising, in the studio and on location, with AI tools built into my workflow.',
   clients='Clients', project='Have a project?', meta='Ruggiero Russo, fashion, still life and advertising photographer based in Barletta, Italy: campaigns, editorials and product photography for brands.',
   notfound='Page not found', diary='Diary', diary_all='Full diary', diary_p='diary.html', diary_t='A working diary: every post published on Instagram, updated automatically.', follow='Follow on Instagram', home='Back to home', close='Close', dir='works', open_photo='Open photo'),
}
# ---- Testi SEO per i progetti ----
CATW = {'it': {'FASHION': 'fotografia fashion', 'STILL-LIFE': 'fotografia still life', 'ADVERTISING': 'fotografia pubblicitaria'},
        'en': {'FASHION': 'fashion photography', 'STILL-LIFE': 'still life photography', 'ADVERTISING': 'advertising photography'}}
CATS_T = {'it': {'FASHION': 'Fashion', 'STILL-LIFE': 'Still life', 'ADVERTISING': 'Advertising'},
          'en': {'FASHION': 'Fashion', 'STILL-LIFE': 'Still life', 'ADVERTISING': 'Advertising'}}
def crv(x, *keys):
    for k, v in x['cr']:
        if k.upper().strip() in keys: return v
    return None
def seo_project(lg, x):
    it = lg == 'it'
    brand = crv(x, 'BRAND'); agency = crv(x, 'AGENCY'); loc = crv(x, 'LOCATION'); model = crv(x, 'MODEL')
    b = brand.split(' for ')[0].strip() if brand else None
    cw = CATW[lg][x['cat']]; ct = CATS_T[lg][x['cat']]
    same = b and b.lower().replace(' ', '') in x['t'].lower().replace(' ', '')
    per = (f' per {b}' if it else f' for {b}') if b and not same else ''
    title = f"{x['t']} · {ct}{per} | {'Fotografo ' if it else ''}Ruggiero Russo"
    if len(title) > 65: title = f"{x['t']} · {ct}{per} | Ruggiero Russo"
    if len(title) > 65: title = f"{x['t']} · {ct} | Ruggiero Russo"
    if it:
        frase = f"{x['t']}: progetto di {cw}" + (f" per {brand}" if brand else '') + (f", con l'agenzia {agency}" if agency else '')
        if loc: frase += ', realizzato in studio a Barletta (ERRE studio)' if 'ERRE' in loc else f', realizzato a {loc}'
        if model and x['cat'] == 'FASHION' and not brand: frase += f' con {model}'
        frase += '.'
        desc = (frase.replace(f" per {brand}", f" per {b}") if brand else frase) + ' Foto di Ruggiero Russo, Barletta.'
    else:
        frase = f"{x['t']}: {cw} project" + (f" for {brand}" if brand else '') + (f", with the agency {agency}" if agency else '')
        if loc: frase += ', shot in the studio in Barletta, Italy (ERRE studio)' if 'ERRE' in loc else f', shot at {loc}'
        if model and x['cat'] == 'FASHION' and not brand: frase += f' with {model}'
        frase += '.'
        desc = (frase.replace(f" for {brand}", f" for {b}") if brand else frase) + ' By Ruggiero Russo, Italy.'
    import html as _h
    if len(_h.unescape(desc)) > 160:
        short = re.sub(r", (con l'agenzia|with the agency) [^,.]+", '', desc)
        desc = short if len(short) <= 160 else (short[:157].rsplit(' ', 1)[0] + '…')
    extra = (' Fotografia fashion, still life e advertising in studio e in location.' if it
             else ' Fashion, still life and advertising photography in the studio and on location.')
    if len(desc) < 90 and len(_h.unescape(desc + extra)) <= 160: desc += extra
    alt_base = f"{x['t']} – {cw} {'di' if it else 'by'} Ruggiero Russo" + ((f' per {b}' if it else f' for {b}') if b and not same else '')
    return title, desc, frase, alt_base

STUDIO_URL = 'https://errestudiobarletta.it/'
MAP_Q = 'ERRE+studio,+Via+Patalini+11,+76121+Barletta+BT'
# Foto a rotazione (non più usate in home: ora c'è la mappa)
STUDIO_SLIDES = ['line-of-light-01.jpg', 'emanuele-curci-01.jpg', 'timeless-01.jpg', 'laura-biagiotti-2-02.jpg',
                 'dalila-02.jpg', 'marzia-editorial-01-02.jpg', 'affordable-02.jpg', 'diadora-kids-02.jpg']
def SL(h):
    return h.replace('ERRE studio', f'<a class="sl" href="{STUDIO_URL}" target="_blank" rel="noopener">ERRE studio</a>')

# Brand con cui Ruggiero ha lavorato. Logo: metti il file originale in site/img/clienti/<slug>.svg
# (oppure .png / .webp / .jpg, meglio con sfondo trasparente). Senza file, al suo posto compare il nome.
CLIENTS = [
    ('RED Valentino', 'red-valentino'), ('Laura Biagiotti', 'laura-biagiotti'), ('Jean Paul Gaultier', 'jean-paul-gaultier'),
    ('Blauer', 'blauer'), ('Diadora', 'diadora'), ('Umbro', 'umbro'), ('Pyrex', 'pyrex'), ('Camomilla Italia', 'camomilla-italia'),
    ('Dimensione Danza', 'dimensione-danza'), ('Disclaimer', 'disclaimer'), ('Hevò', 'hevo'),
    ('Cycle', 'cycle'),
    ('4Giveness', '4giveness'), ('Prince Tees', 'pricetees'), ('SCISCI', 'scisci'), ('Vitamina Tu', 'vitamina-tu'),
    ('Shop Art', 'shop-art'), ('EUMakers', 'eumakers'),
]
def client_logos(up):
    out = []
    for name, slug in CLIENTS:
        f = next((f'clienti/{slug}.{x}' for x in ('svg', 'png', 'webp', 'jpg') if os.path.exists(os.path.join(ROOT, 'site', 'img', 'clienti', f'{slug}.{x}'))), None)
        out.append(f'<li><img src="{up}img/{f}" alt="{E(name)}" loading="lazy"></li>' if f else f'<li class="nm"><span>{E(name)}</span></li>')
    return '<ul class="logos">' + ''.join(out) + '</ul>'


def page(lg, depth, title, desc, body, alt_href, og_img, canon):
    t = T[lg]; up = '../' * depth
    return f'''<!doctype html>
<html lang="{lg}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{DOMAIN}/{canon}">
<link rel="alternate" hreflang="it" href="{DOMAIN}/{canon if lg == 'it' else alt_href[1]}">
<link rel="alternate" hreflang="en" href="{DOMAIN}/{alt_href[1] if lg == 'it' else canon}">
<link rel="alternate" hreflang="x-default" href="{DOMAIN}/{canon if lg == 'it' else alt_href[1]}">
<meta property="og:site_name" content="Ruggiero Russo">
<meta property="og:locale" content="{'it_IT' if lg == 'it' else 'en_US'}">
<meta property="og:locale:alternate" content="{'en_US' if lg == 'it' else 'it_IT'}">
<meta property="og:url" content="{DOMAIN}/{canon}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:image" content="{DOMAIN}/img/{og_img}">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/favicon.png">
<link rel="preload" href="{up}assets/rrstencil.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>
<a class="skip" href="#main">{'Vai al contenuto' if lg == 'it' else 'Skip to content'}</a>
<header class="top">
  <a class="brand" href="{up}{'' if lg == 'it' else 'en/'}index.html"><img src="{up}assets/logo-r.png" alt="" width="37" height="44"><span>Ruggiero Russo</span></a>
  <nav aria-label="Menu">
    <a href="{up}{'' if lg == 'it' else 'en/'}index.html#lavori">{t['works']}</a>
    <a href="{up}{'' if lg == 'it' else 'en/'}index.html#servizi">{'Servizi' if lg == 'it' else 'Services'}</a>
    {f'<a href="{up}{"" if lg == "it" else "en/"}{t["diary_p"]}">{t["diary"]}</a>' if IG else ''}
    <a href="{STUDIO_URL}" target="_blank" rel="noopener">{t['studio']}</a>
    <a href="{up}{'' if lg == 'it' else 'en/'}index.html#chi-sono">{t['about']}</a>
    <a href="{up}{'' if lg == 'it' else 'en/'}index.html#contatti">{t['contact']}</a>
    <a class="mb-link" href="{up}{XP.PATH[lg]}" hidden>♡ <span data-mb-n>0</span></a>
    <a class="lang" href="{alt_href[0]}" hreflang="{'en' if lg == 'it' else 'it'}">{t['other']}</a>
  </nav>
</header>
<main id="main">
{body}
</main>
<footer class="foot">
  <img src="{up}assets/logo-full.png" alt="Ruggiero Russo Photography" width="150" height="300" loading="lazy">
  <span class="small">© 2026 Ruggiero Russo · {SL('ERRE studio')} · Barletta (BT) · P.IVA 07989340729</span>
  <span class="links"><a href="https://www.instagram.com/ruggierorussophotography/">Instagram</a><a href="https://www.facebook.com/ruggiero.russo">Facebook</a><a href="{up}{'' if lg == 'it' else 'en/'}privacy.html">Privacy</a></span>
</footer>
<div class="lb" hidden aria-modal="true" role="dialog" aria-label="Foto">
  <button class="lb-x" type="button" aria-label="{t['close']}">×</button>
  <button class="lb-p" type="button" aria-label="{t['prev']}">←</button>
  <img alt="">
  <button class="lb-n" type="button" aria-label="{t['next']}">→</button>
  <button class="lb-f fav" type="button" aria-pressed="false" aria-label="{XP.TX[lg]['save']}">♡</button>
  <span class="lb-c"></span>
</div>
<script src="{up}assets/site.js" defer></script>
</body>
</html>
'''

FORM_URL = 'https://script.google.com/macros/s/AKfycbxT6phD_UFaz6rKwhHmcnkTNMTZwkyt3n-q4cvRokuPwm-2gruuFsGlw0JRfPpGbusO/exec'
def contact_form(lg, up):
    if 'PLACEHOLDER' in FORM_URL: return ''  # form hidden until the Apps Script URL is set
    it = lg == 'it'
    L = (lambda a, b: a if it else b)
    tipi = [('Fashion','Fashion'),('Still life','Still life'),('Advertising','Advertising'),('Ritratto','Portrait'),('Altro','Other')]
    opts = ''.join(f'<label class="chip"><input type="radio" name="tipo" value="{a}"><span>{L(a, b)}</span></label>' for a, b in tipi)
    pv = f'{up}{"" if it else "en/"}privacy.html'
    return f'''<form class="cform" action="{FORM_URL}" method="post" novalidate data-ok="{L('Grazie! Messaggio inviato. Ti rispondo al più presto.', 'Thank you! Message sent. I will get back to you soon.')}" data-err="{L('Invio non riuscito. Scrivimi direttamente a info@ruggierorusso.com', 'Sending failed. Please write to info@ruggierorusso.com')}" data-inv="{L('Controlla i campi evidenziati.', 'Please check the highlighted fields.')}">
    <p class="or">{L('oppure scrivimi qui', 'or write here')}</p>
    <fieldset class="tipi"><legend>{L('Di cosa si tratta?', 'What is it about?')}</legend>{opts}</fieldset>
    <div class="row"><label class="f"><span>{L('Nome', 'Name')}</span><input name="nome" autocomplete="name" required maxlength="100"></label>
    <label class="f"><span>Email</span><input name="email" type="email" autocomplete="email" required maxlength="200"></label></div>
    <label class="f"><span>{L('Messaggio', 'Message')}</span><textarea name="messaggio" rows="5" required maxlength="5000"></textarea></label>
    <label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
    <input type="hidden" name="lingua" value="{lg}">
    <label class="pc"><input type="checkbox" name="privacy" value="si" required><span>{L(f'Ho letto l\'<a href="{pv}">informativa privacy</a> e acconsento al trattamento dei dati per ricevere una risposta.', f'I have read the <a href="{pv}">privacy policy</a> and agree to my data being used to reply to me.')}</span></label>
    <p class="fbtn"><button type="submit" class="btn red">{L('Invia messaggio', 'Send message')}</button><span class="fmsg" role="status" aria-live="polite"></span></p>
  </form>'''

def home(lg):
    t = T[lg]; up = '' if lg == 'it' else '../'; d = t['dir']
    hero = []
    for s in ('dalila', 'marzia-editorial-02', 'dimensione-danza'):
        x = next(p for p in P if p['s'] == s)
        hero.append(f'<a href="{d}/{s}.html"><span class="ph"><img src="{wsrc(x["cover"], up)}" alt="{E(x["t"])} – {CATW[lg][x["cat"]]} {"di" if lg == "it" else "by"} Ruggiero Russo" width="800" height="1200"></span><span class="cap">{E(x["t"])} · {CATS[x["cat"]][0 if lg == "it" else 1]}</span></a>')
    # Lavori che ruotano nei tre riquadri (solo copertine verticali)
    pool = []
    for x in P:
        try:
            w_, h_ = Image.open(os.path.join(SITE, 'img', x['cover'])).size
        except Exception:
            continue
        if h_ > w_ * 1.15:
            pool.append({'h': f'{d}/{x["s"]}.html', 'i': wsrc(x["cover"], up), 't': f'{x["t"]} · {CATS[x["cat"]][0 if lg == "it" else 1]}', 'a': x['t']})
    hero_pool = E(json.dumps(pool, ensure_ascii=False))
    rows = []
    for i, x in enumerate(P, 1):
        rows.append(f'<li data-cat="{x["cat"]}" data-img="{wsrc(x["cover"], up)}"><a href="{d}/{x["s"]}.html"><span class="n">{i:02d}</span><span class="t">{E(x["t"])}</span><span class="c">{CATS[x["cat"]][0]}</span></a></li>')
    chips = ''.join(f'<button type="button" data-f="{k}" aria-pressed="{"true" if k == "ALL" else "false"}">{v}</button>' for k, v in
                    [('ALL', t['all'])] + [(k, v[0]) for k, v in CATS.items()])
    first = P[0]
    diary = ''
    if IG:
        cells = ''.join(f'<a href="{E(x["permalink"])}" target="_blank" rel="noopener"><img src="{wsrc(x["files"][0], up, 640)}" alt="{E((x.get("caption") or "Instagram").splitlines()[0][:90])}" loading="lazy" width="600" height="600"></a>' for x in IG[:12])
        diary = f'<section id="diario" class="diary"><div class="bar"><h2>{t["diary"]}</h2><a class="ul" href="{t["diary_p"]}">{t["diary_all"]} ({len(IG)}) →</a></div><div class="dgrid">{cells}</div></section>'
    body = f'''<section class="intro">
  <img class="mark" src="{up}assets/logo-r.png" alt="" width="250" height="300">
  <div>
    <h1>Ruggiero<br>Russo</h1>
    <p class="meta"><span>{t['tag']}</span><span class="red">● {t['avail']}</span></p>
  </div>
</section>
<section class="hero torch" data-pool="{hero_pool}">{''.join(hero)}</section>
<section id="lavori" class="works">
  <div class="bar"><h2>{t['index']} <span class="count">({len(P)})</span></h2><div class="chips" role="group">{chips}</div></div>
  <div class="split">
    <ol class="list">{''.join(rows)}</ol>
    <figure class="preview" aria-hidden="true"><img src="{wsrc(first['cover'], up)}" alt="" width="800" height="1200"></figure>
  </div>
</section>
{diary}
<section id="servizi" class="svc-home">
  <div class="bar"><h2>{SV.TX[lg]['home_h']}</h2></div>
  <p class="svc-p">{E(SV.TX[lg]['home_t'])}</p>
  <ol class="list svc-links">{''.join(f'<li><a href="{SV.TX[lg]["dir"]}/{sv["slug"][lg]}.html"><span class="n">{k:02d}</span><span class="t">{E(sv["menu"][lg])}</span><span class="c">→</span></a></li>' for k, sv in enumerate([o for o in SV.SERVIZI if not o.get('hidden')], 1))}</ol>
</section>
<section id="studio" class="studio">
  <div class="map" data-map="https://www.google.com/maps?q={MAP_Q}&z=16&hl={lg}&output=embed">
    <span class="pin" aria-hidden="true"></span>
    <p class="maddr">Via Patalini 11<br>76121 Barletta (BT)</p>
    <p class="mbtns"><button type="button" class="btn" data-map-load>{'Mostra la mappa' if lg == 'it' else 'Show the map'}</button>
    <a class="ul" href="https://www.google.com/maps/search/?api=1&query={MAP_Q}" target="_blank" rel="noopener">{'Apri in Google Maps' if lg == 'it' else 'Open in Google Maps'} →</a></p>
    <p class="mnote">{'Caricando la mappa accetti che Google Maps possa usare cookie.' if lg == 'it' else 'Loading the map lets Google Maps use cookies.'}</p>
  </div>
  <div><h2><a href="{STUDIO_URL}" target="_blank" rel="noopener">ERRE<br>studio</a></h2><p>{t['studio_t']}</p><a class="ul" href="{STUDIO_URL}" target="_blank" rel="noopener">errestudiobarletta.it →</a></div>
</section>
<section id="chi-sono" class="about">
  <h2>{t['about']}</h2><p>{t['about_t']}</p>
</section>
<section class="clients"><p class="label">{t['clients']}</p>{client_logos(up)}</section>
<section id="contatti" class="contact">
  <p class="label">{t['project']}</p>
  <a class="mail" href="mailto:info@ruggierorusso.com">info<span class="at">@</span>ruggierorusso.com</a>
  {contact_form(lg, up)}
  <p class="addr">{SL('ERRE studio')} · Via Patalini 11, 76121 Barletta (BT), {'Italia' if lg == 'it' else 'Italy'} · <a href="tel:+393898012408">+39 389 801 2408</a></p>
</section>'''
    alt = ('en/index.html', 'en/') if lg == 'it' else ('../index.html', '')
    canon = '' if lg == 'it' else 'en/'
    return page(lg, 0 if lg == 'it' else 1, 'Ruggiero Russo · Fotografo fashion e still life · Barletta' if lg == 'it' else 'Ruggiero Russo · Fashion & still life photographer, Italy', t['meta'], body, alt, first['cover'], canon).replace('</head>', SEO.home(DOMAIN, lg, first['cover']) + '\n</head>', 1)

def project(lg, i):
    t = T[lg]; x = P[i]; d = t['dir']; depth = 1 if lg == 'it' else 2; up = '../' * depth
    s_title, s_desc, s_frase, s_alt = seo_project(lg, x); nfoto = len(x['files'])
    prv, nxt = P[i - 1], P[(i + 1) % len(P)]
    cr = ''.join(f'<div><dt>{E(k) if k else "&nbsp;"}</dt><dd>{SL(E(v))}</dd></div>' for k, v in x['cr'])
    gal = ''.join(f'<div class="gi"><a href="{up}img/{f}" data-i="{k}"><img src="{wsrc(f, up)}" srcset="{wset(f, up)}" sizes="(max-width: 700px) 100vw, 34vw" alt="{E(s_alt)} ({k + 1}/{nfoto})" width="{w}" height="{h}" loading="{"eager" if k < 2 else "lazy"}"></a>'
                  f'<button type="button" class="fav" data-src="img/{f}" data-p="{d}/{x["s"]}.html" data-t="{E(x["t"])}" aria-pressed="false" aria-label="{XP.TX[lg]["save"]}" title="{XP.TX[lg]["save"]}">♡</button></div>'
                  for k, (f, (w, h)) in enumerate(x['files']))
    body = f'''<section class="phead">
  <a class="back" href="../{'' if lg == 'it' else ''}index.html#lavori">← {t['back']}</a>
  <div class="ptitle"><h1>{E(x['t'])}</h1><span class="red">{CATS[x['cat']][0]} · {i + 1:02d} / {len(P)}</span></div>
  {f'<dl class="credits">{cr}</dl>' if cr else ''}
  <p class="pdesc">{SL(E(s_frase))}</p>
</section>
<section class="gallery" data-save="{XP.TX[lg]['save']}" data-saved="{XP.TX[lg]['saved']}">{gal}</section>
<p class="note">{len(x['files'])} {t['photos']}</p>
<nav class="pn" aria-label="{t['works']}">
  <a href="{prv['s']}.html"><span class="label">← {t['prev']}</span><span class="pt">{E(prv['t'])}</span></a>
  <a class="r" href="{nxt['s']}.html"><span class="label">{t['next']} →</span><span class="pt">{E(nxt['t'])}</span></a>
</nav>
<section class="contact small-c"><p class="label">{t['similar']}</p><a class="mail" href="mailto:info@ruggierorusso.com?subject={E(x['t'])}">info<span class="at">@</span>ruggierorusso.com</a></section>'''
    other = T['en' if lg == 'it' else 'it']['dir']
    alt = ((f'../en/{other}/{x["s"]}.html', f'en/{other}/{x["s"]}.html') if lg == 'it'
           else (f'../../{other}/{x["s"]}.html', f'{other}/{x["s"]}.html'))
    canon = f'{d}/{x["s"]}.html' if lg == 'it' else f'en/{d}/{x["s"]}.html'
    desc = s_desc
    brand = next((v.split(' for ')[0] for k, v in x['cr'] if k.upper().strip() == 'BRAND'), None)
    ld = SEO.project(DOMAIN, lg, f'{DOMAIN}/{canon}', x['t'], desc, [f'{DOMAIN}/img/{f}' for f, _ in x['files']],
                     DOMAIN + ('/' if lg == 'it' else '/en/'), t['works'], brand)
    return page(lg, depth, s_title, desc, body, alt, x['cover'], canon).replace('</head>', ld + '\n</head>', 1)

def diary(lg):
    t = T[lg]; up = '' if lg == 'it' else '../'
    cells = ''.join(f'<a href="{E(x["permalink"])}" target="_blank" rel="noopener"><img src="{wsrc(x["files"][0], up, 640)}" alt="{E((x.get("caption") or "Instagram").splitlines()[0][:90])}" loading="lazy" width="600" height="600"></a>' for x in IG)
    body = f'''<section class="phead">
  <a class="back" href="index.html">← {t['home']}</a>
  <div class="ptitle"><h1>{t['diary']}</h1><span class="red">{len(IG)} post · Instagram</span></div>
</section>
<section id="diario" class="diary"><div class="bar"><p class="addr">{t['diary_t']}</p><a class="ul" href="https://www.instagram.com/ruggierorussophotography/" target="_blank" rel="noopener">{t["follow"]} →</a></div><div class="dgrid">{cells}</div></section>'''
    o = T['en' if lg == 'it' else 'it']['diary_p']
    alt = (f'en/{o}', f'en/{o}') if lg == 'it' else (f'../{o}', o)
    canon = t['diary_p'] if lg == 'it' else f'en/{t["diary_p"]}'
    return page(lg, 0 if lg == 'it' else 1, f'{t["diary"]} · Ruggiero Russo', t['diary_t'], body, alt, IG[0]['files'][0], canon)

def w(rel, s):
    p = os.path.join(SITE, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(s)

w('index.html', home('it')); w('en/index.html', home('en'))
if IG:
    w(T['it']['diary_p'], diary('it')); w('en/' + T['en']['diary_p'], diary('en'))
for i in range(len(P)):
    w(f'lavori/{P[i]["s"]}.html', project('it', i)); w(f'en/works/{P[i]["s"]}.html', project('en', i))

def servizio(lg, i):
    t = T[lg]; sv = SV.SERVIZI[i]; tx = SV.TX[lg]; depth = 1 if lg == 'it' else 2; up = '../' * depth
    home_ = up + ('' if lg == 'it' else 'en/') + 'index.html'
    punti = ''.join(f'<li>{E(x)}</li>' for x in sv['punti'][lg])
    works = ''
    if sv['cat']:
        _no = ('olio-ta', 'dacabo', 'perlarouge', 'moya', 'dieci-terre', 'esmeralda', 'mejem', 'mercii')
        _cats = sv['cat'] if isinstance(sv['cat'], tuple) else (sv['cat'],)
        _pool = [[x for x in P if x['cat'] == c and not any(n in x['s'] for n in _no)] for c in _cats]
        sel = [x for grp in zip(*_pool) for x in grp][:6] if len(_pool) > 1 else _pool[0][:6]
        cells = ''.join(f'<a href="{up}{"" if lg == "it" else "en/"}{t["dir"]}/{x["s"]}.html"><span class="ph"><img src="{wsrc(x["cover"], up, 640)}" srcset="{wset(x["cover"], up)}" sizes="(max-width: 760px) 50vw, 33vw" alt="{E(seo_project(lg, x)[3])}" loading="lazy" width="800" height="1000"></span><span class="cap">{E(x["t"])}</span></a>' for x in sel)
        works = f'<section class="svc-works"><div class="bar"><h2>{tx["works"]}</h2><a class="ul" href="{home_}#lavori">{tx["all_works"]} →</a></div><div class="svc-grid">{cells}</div></section>'
    faq = ''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in sv['faq'][lg])
    VIS = [o for o in SV.SERVIZI if not o.get('hidden')]
    altri = ''.join(f'<li><a href="{o["slug"][lg]}.html">{E(o["menu"][lg])} →</a></li>' for o in VIS if o is not sv)
    body = f'''<section class="phead">
  <a class="back" href="{home_}#servizi">← {tx['nav']}</a>
  <div class="ptitle"><h1>{E(sv['h1'][lg])}</h1><span class="red">{tx['nav']}{f' · {VIS.index(sv) + 1:02d} / {len(VIS)}' if sv in VIS else ''}</span></div>
  <p class="pdesc svc-intro">{E(sv['intro'][lg])}</p>
</section>
<section class="svc">
  <div><p class="label">{tx['include']}</p><ul class="svc-list">{punti}</ul></div>
  <div><p class="label">{tx['studio']}</p><p class="svc-p">{SL(E(tx['studio_t']))}</p><a class="ul" href="{STUDIO_URL}" target="_blank" rel="noopener">errestudiobarletta.it →</a></div>
</section>
{works}
<section class="svc-faq"><h2>{tx['faq']}</h2>{faq}</section>
<section class="contact small-c"><p class="label">{tx['cta']}</p><a class="mail" href="mailto:info@ruggierorusso.com?subject={E(sv['menu'][lg])}">info<span class="at">@</span>ruggierorusso.com</a>
  <p class="addr">{E(tx['cta_t'])} <a href="tel:+393898012408">+39 389 801 2408</a></p></section>
{f'<nav class="svc-other" aria-label="{tx["other"]}"><p class="label">{tx["other"]}</p><ul>{altri}</ul></nav>' if altri else ''}'''
    other = 'en' if lg == 'it' else 'it'; od = SV.TX[other]['dir']
    canon = f"{tx['dir']}/{sv['slug'][lg]}.html" if lg == 'it' else f"en/{tx['dir']}/{sv['slug'][lg]}.html"
    o_path = f"en/{od}/{sv['slug'][other]}.html" if lg == 'it' else f"{od}/{sv['slug'][other]}.html"
    alt = (f'../{o_path}', o_path) if lg == 'it' else (f'../../{o_path}', o_path)
    sel_cover = next((x['cover'] for x in P if sv['cat'] and x['cat'] in (sv['cat'] if isinstance(sv['cat'], tuple) else (sv['cat'],))), P[0]['cover'])
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Service", "name": sv['h1'][lg], "description": sv['desc'][lg], "url": f"{DOMAIN}/{canon}",
         "provider": {"@id": f"{DOMAIN}/#business"}, "areaServed": ["Puglia", "Basilicata", "Italia" if lg == 'it' else "Italy"],
         "serviceType": sv['menu'][lg], "inLanguage": lg},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in sv['faq'][lg]]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ruggiero Russo", "item": DOMAIN + ('/' if lg == 'it' else '/en/')},
            {"@type": "ListItem", "position": 2, "name": tx['nav'], "item": DOMAIN + ('/' if lg == 'it' else '/en/') + '#servizi'},
            {"@type": "ListItem", "position": 3, "name": sv['h1'][lg], "item": f"{DOMAIN}/{canon}"}]}]}
    ld_s = '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>'
    h_ = page(lg, depth, sv['title'][lg], sv['desc'][lg], body, alt, sel_cover, canon).replace('</head>', ld_s + '\n</head>', 1)
    if sv.get('hidden'): h_ = h_.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">', 1)
    return h_
for _i in range(len(SV.SERVIZI)):
    w(f"servizi/{SV.SERVIZI[_i]['slug']['it']}.html", servizio('it', _i))
    w(f"en/services/{SV.SERVIZI[_i]['slug']['en']}.html", servizio('en', _i))
import privacy_text as PT
def extra_page(lg, key, body_fn):
    depth = 0 if lg == 'it' else 1; up = '../' * depth
    other = 'en' if lg == 'it' else 'it'
    alt = ((FP.PATHS[key][other], FP.PATHS[key][other]) if lg == 'it' else ('../' + FP.PATHS[key][other], FP.PATHS[key][other]))
    title = {'quote': FP.TX[lg]['quote_t'], 'book': FP.TX[lg]['book_t'], 'thanks': FP.TX[lg]['thanks_t']}[key]
    desc = {'quote': FP.TX[lg]['quote_d'], 'book': FP.TX[lg]['book_d'], 'thanks': FP.TX[lg]['thanks_d']}[key]
    html_ = page(lg, depth, title + ' · Ruggiero Russo', desc, body_fn(lg, up), alt, P[0]['cover'], FP.PATHS[key][lg])
    if key == 'thanks': html_ = html_.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">', 1)
    return html_
def moodboard(lg):
    depth = 0 if lg == 'it' else 1; up = '../' * depth
    alt = ('en/moodboard.html', 'en/moodboard.html') if lg == 'it' else ('../moodboard.html', 'moodboard.html')
    body = XP.mb_body(lg, up, None, up + ('' if lg == 'it' else 'en/') + 'index.html#lavori')
    h = page(lg, depth, XP.TX[lg]['mb_t'] + ' · Ruggiero Russo', XP.TX[lg]['mb_d'], body, alt, P[0]['cover'], XP.PATH[lg])
    return h.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">', 1)
w(XP.PATH['it'], moodboard('it')); w(XP.PATH['en'], moodboard('en'))
def privacy(lg):
    secs = ''.join(f'<h2>{h}</h2><p>{b}</p>' for h, b in PT.SECTIONS[lg])
    upd = ('Ultimo aggiornamento: ' if lg == 'it' else 'Last updated: ') + PT.UPDATED[lg]
    body = f'<section class="legal"><h1>{PT.TITLE[lg]}</h1><p class="label">{upd}</p>{secs}</section>'
    alt = ('en/privacy.html', 'en/privacy.html') if lg == 'it' else ('../privacy.html', 'privacy.html')
    canon = 'privacy.html' if lg == 'it' else 'en/privacy.html'
    return page(lg, 0 if lg == 'it' else 1, PT.TITLE[lg] + ' · Ruggiero Russo', ("Informativa privacy del sito ruggierorusso.com di Ruggiero Russo, fotografo a Barletta: quali dati trattiamo, perché e come esercitare i tuoi diritti." if lg == 'it' else "Privacy policy of ruggierorusso.com, the website of photographer Ruggiero Russo, Barletta (Italy): what data we process, why, and your rights."), body, alt, P[0]['cover'], canon)
w('privacy.html', privacy('it')); w('en/privacy.html', privacy('en'))
nf = XP.nf_body()
w('404.html', page('it', 0, '404 · Ruggiero Russo', T['it']['notfound'], nf, ('en/index.html', 'en/'), P[0]['cover'], '404.html').replace('href="assets/', 'href="/assets/').replace('src="assets/', 'src="/assets/').replace('href="privacy.html"', 'href="/privacy.html"').replace('href="moodboard.html"', 'href="/moodboard.html"').replace('href="preventivo.html"', 'href="/preventivo.html"').replace('href="index.html', 'href="/index.html').replace('href="en/', 'href="/en/'))
urls = [''] + ['en/'] + [f"servizi/{sv['slug']['it']}.html" for sv in SV.SERVIZI if not sv.get('hidden')] + [f"en/services/{sv['slug']['en']}.html" for sv in SV.SERVIZI if not sv.get('hidden')] + ['privacy.html', 'en/privacy.html', ] + ([T['it']['diary_p'], 'en/' + T['en']['diary_p']] if IG else []) + [f'lavori/{x["s"]}.html' for x in P] + [f'en/works/{x["s"]}.html' for x in P]
import datetime as _dt
_today = _dt.date.today().isoformat()
_SVP = {}
for sv in SV.SERVIZI:
    _a, _b = f"servizi/{sv['slug']['it']}.html", f"en/services/{sv['slug']['en']}.html"; _SVP[_a] = _SVP[_b] = (_a, _b)
def _pair(u):
    if u in _SVP: return _SVP[u]
    if u == '': return ('', 'en/')
    if u == 'en/': return ('', 'en/')
    if u.startswith('lavori/'): return (u, 'en/works/' + u[7:])
    if u.startswith('en/works/'): return ('lavori/' + u[9:], u)
    if u.startswith('en/'): return (u[3:].replace('diary', 'diario'), u)
    return (u, 'en/' + u.replace('diario', 'diary'))
_imgs = {}
for x in P:
    for lg_, d_ in (('it', 'lavori'), ('en', 'en/works')):
        _, _, _, a_ = seo_project(lg_, x)
        _imgs[f'{d_}/{x["s"]}.html'] = [(f, a_) for f, _ in x['files']]
_imgs[''] = [(x['cover'], f"{x['t']} – {CATW['it'][x['cat']]} di Ruggiero Russo") for x in P[:12]]
def _url(u):
    it_, en_ = _pair(u)
    alts = (f'<xhtml:link rel="alternate" hreflang="it" href="{DOMAIN}/{it_}"/>'
            f'<xhtml:link rel="alternate" hreflang="en" href="{DOMAIN}/{en_}"/>'
            f'<xhtml:link rel="alternate" hreflang="x-default" href="{DOMAIN}/{it_}"/>')
    im = ''.join(f'<image:image><image:loc>{DOMAIN}/img/{f}</image:loc><image:title>{E(a)}</image:title></image:image>' for f, a in _imgs.get(u, []))
    return f'<url><loc>{DOMAIN}/{u}</loc><lastmod>{_today}</lastmod>{alts}{im}</url>\n'
w('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n' + ''.join(_url(u) for u in urls) + '</urlset>\n')
w('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n')
def redirect(path, target):
    w(path, f'<!doctype html><meta charset="utf-8"><title>Ruggiero Russo</title><meta name="robots" content="noindex"><link rel="canonical" href="{target if target.startswith('http') else DOMAIN + target}"><meta http-equiv="refresh" content="0; url={target}"><script>location.replace("{target}")</script><a href="{target}">ruggierorusso.com</a>')
for _p, _t in [('diario.html', '/'), ('en/diary.html', '/en/'), ('preventivo.html', '/'), ('en/quote.html', '/en/'),
               ('grazie.html', '/'), ('en/thanks.html', '/en/'), ('portfolio/index.html', '/#lavori')]:
    redirect(_p, _t)
for _p, _t in [('prenota-studio.html', STUDIO_URL + 'noleggio'), ('en/book-studio.html', STUDIO_URL + 'noleggio')]:
    redirect(_p, _t)
for x in P:
    redirect(f'portfolio-item/{x["s"]}/index.html', f'/lavori/{x["s"]}.html')
w('CNAME', 'ruggierorusso.com\n')
w('.nojekyll', '')
print('ok')
