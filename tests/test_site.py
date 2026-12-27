"""Essai du site (dossier site/), servi comme chez un hébergeur : textes, annonce, horaires, données pour Google, neuf tailles d'écran.
Usage : python3 tests/test_site.py [dossier-vues]"""
import sys, re, json, threading, http.server, socketserver, functools, datetime, os
from playwright.sync_api import sync_playwright
VUES = sys.argv[1] if len(sys.argv) > 1 else None; D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'site'); bad = 0
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=D)); U = 'http://127.0.0.1:%d/' % srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
def check(c, m):
    global bad; bad += not c; print(('ok     ' if c else 'ÉCHEC  ') + m)
check(os.path.exists(D + '/index.html') and os.path.exists(D + '/assets/fonts/InterDisplay-Black.woff'), 'index.html et assets dans site/')
types = re.search(r"const TYPES = '([^']+)'", open(os.path.join(os.path.dirname(D), 'installation', 'maj.php'), encoding='utf-8').read()).group(1)   # le même filtre que l'hébergement
noms = [os.path.relpath(os.path.join(a, x), D).replace(os.sep, '/') for a, _, f in os.walk(D) for x in f]; refuses = [n for n in noms if '.ph' in n.lower() or not re.fullmatch(r'(?:[A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*\.(?:' + types + ')', n)]
check(not refuses, f"{len(noms)} noms de fichiers acceptés par l'hébergement (lettres sans accent, chiffres, . _ -) {refuses or ''}")
with sync_playwright() as p:
    b = p.chromium.launch()
    def ouvrir(w, h, quand='2026-12-27T14:00:00+01:00', js=True):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 700 else 1, reduced_motion='reduce', java_script_enabled=js); pg = c.new_page(); pg.err = []
        pg.on('pageerror', lambda e: pg.err.append(str(e))); pg.on('console', lambda m: pg.err.append(m.text) if m.type == 'error' and 'favicon.ico' not in str(m.location) else None); pg.on('response', lambda r: pg.err.append('%s %s' % (r.status, r.url)) if r.status >= 400 and 'favicon.ico' not in r.url else None)
        if js: pg.clock.set_fixed_time(datetime.datetime.fromisoformat(quand))
        pg.goto(U, wait_until='networkidle')
        if js: pg.evaluate('document.fonts.ready')
        pg.wait_for_timeout(250); return pg
    net = lambda t: ' '.join(t.replace('\u00a0', ' ').split())
    pg = ouvrir(390, 844)
    check(net(pg.inner_text('#avis')) == 'Vacances du 31 décembre au 6 janvier. Réouverture le jeudi 7 janvier à 11h.', 'annonce : ' + net(pg.inner_text('#avis')))
    check(datetime.date(2027, 1, 7).weekday() == 3, 'le 7 janvier 2027 est bien un jeudi')
    check(pg.evaluate("document.getElementById('avis').getBoundingClientRect().bottom") < 200, 'annonce visible tout en haut, sans défiler')
    print('       horaires : ' + ' | '.join(net(x) for x in pg.locator('#horaires tbody tr').all_inner_texts()))
    for q, vis in (('2027-01-06T23:59:00+01:00', True), ('2027-01-07T10:59:00+01:00', True), ('2027-01-07T11:00:00+01:00', False), ('2027-06-01T12:00:00+02:00', False)):
        x = ouvrir(390, 844, q); check((x.locator('#avis').count() == 1) == vis, f'{q[:16]} : annonce ' + ('affichée' if vis else 'retirée toute seule')); x.context.close()
    x = ouvrir(390, 844, js=False); check(x.locator('#avis').is_visible() and x.locator('#horaires').is_visible(), 'sans JavaScript : annonce et horaires affichés'); x.context.close()
    t = net(pg.inner_text('#carte')).lower()
    check('kebab, durum, hamburger, tacos ou falafel + frites + boisson en canette' in t, 'offre menu : falafel ajouté'); check('mozzarella viande (kebab, durum) 3.–' in t and 'supplément viande (assiette kebab) 3.–' in t and 'supplément viande 3.– kebab, durum, assiette kebab' in t, 'supplément viande à 3.– : sandwichs, assiettes et suppléments')
    ld = json.loads(pg.locator('script[type="application/ld+json"]').text_content()); check(len(ld['openingHoursSpecification']) == 5 and len(ld['specialOpeningHoursSpecification']) == 3 and ld['hasMenu']['hasMenuSection'][5]['hasMenuItem'][1]['name'] == 'Supplément viande', 'données pour Google : horaires, vacances et supplément')
    ids = pg.evaluate("[...document.querySelectorAll('[id]')].map(e=>e.id)"); check(len(ids) == len(set(ids)), 'aucun identifiant en double')
    morts = pg.evaluate("[...document.querySelectorAll('a[href^=\"#\"]')].map(a=>a.getAttribute('href').slice(1)).filter(i=>!document.getElementById(i))"); check(not morts, 'liens internes valables ' + str(morts))
    check(not pg.err, 'aucune erreur, aucun fichier manquant ' + str(pg.err[:3]))
    if VUES: os.makedirs(VUES, exist_ok=True); pg.screenshot(path=VUES + '/tel-haut.png'); pg.locator('#horaires').scroll_into_view_if_needed(); pg.locator('#horaires').screenshot(path=VUES + '/tel-horaires.png'); [pg.locator('#' + i).screenshot(path=f'{VUES}/tel-{i}.png') for i in ('menu', 'sandwich', 'assiettes', 'supplements')]
    for w, h in ((320, 568), (360, 740), (390, 844), (459, 900), (460, 900), (768, 1024), (1024, 768), (1280, 900), (1600, 1000)):
        x = ouvrir(w, h); r = x.evaluate("""() => { const W=document.documentElement.clientWidth, m=[]; for (const e of document.querySelectorAll('.avis *, .heures, .heures *, .menu *')) { const b=e.getBoundingClientRect(); if (b.width && !e.closest('.vh') && !e.classList.contains('vh') && (b.right>W+.5||b.left<-.5)) m.push(e.tagName+' '+e.textContent.slice(0,20)); } return {m:[...new Set(m)].slice(0,4), sw:document.documentElement.scrollWidth<=W}; }""")
        check(not r['m'] and r['sw'] and not x.err, f'{w} × {h} : rien ne déborde {r["m"]}')
        if VUES and w in (768, 1280): x.screenshot(path=f'{VUES}/ecran-{w}.png')
        x.context.close()
    b.close()
print('---', 'AUCUN ÉCHEC' if not bad else f'{bad} ÉCHEC(S)'); sys.exit(1 if bad else 0)
