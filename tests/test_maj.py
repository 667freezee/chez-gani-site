"""Essai de la mise à jour automatique, sans rien envoyer sur Internet : vrai PHP pour l'hébergement, faux GitHub, vrai script de mise en ligne.
Usage : python3 tests/test_maj.py [dossier-vues]   (demande php avec curl et zip)"""
import http.client, http.server, io, json, os, re, shutil, socket, socketserver, ssl, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T = tempfile.mkdtemp(prefix='essai-maj-'); VUES = sys.argv[1] if len(sys.argv) > 1 else None; echecs = 0
def check(c, m):
    global echecs; echecs += not c; print(('ok     ' if c else 'ÉCHEC  ') + m, flush=True)
LOCAL = {os.path.relpath(os.path.join(a, x), R + '/site').replace(os.sep, '/'): open(os.path.join(a, x), 'rb').read() for a, _, b in os.walk(R + '/site') for x in b}
def archive(fichiers, commit, tronque=0):   # comme GitHub : tout dans « chez-gani-site-main/ », numéro de version en commentaire
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('chez-gani-site-main/README.md', 'x'); z.writestr('chez-gani-site-main/installation/maj.php', '<?php echo 1;')
        for n, d in fichiers.items(): z.writestr('chez-gani-site-main/site/' + n, d)
        z.comment = commit.encode()
    return b.getvalue()[:-tronque or None]
GH = {'zip': b'', 'code': 200, 'demandes': 0, 'attente': 0}
class GitHub(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        GH['demandes'] += 1; time.sleep(GH['attente'])
        try: self.send_response(GH['code']); self.end_headers(); self.wfile.write(GH['zip'])
        except OSError: pass   # maj.php raccroche dès qu'il voit une erreur
gh = socketserver.ThreadingTCPServer(('127.0.0.1', 0), GitHub); gh.daemon_threads = True; threading.Thread(target=gh.serve_forever, daemon=True).start()
def port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
PROCS = []
def hebergement(nom, pause=0, maj=True, php=()):   # une ancienne version du site, et maj.php (dirigé vers le faux GitHub)
    d = f'{T}/{nom}'; os.makedirs(d + '/assets/img'); open(d + '/index.html', 'w', encoding='utf-8').write('<title>Chez Gani</title>ancienne</html>'); open(d + '/perso.txt', 'w').write('à garder')
    if maj:
        s = open(R + '/installation/maj.php', encoding='utf-8').read()
        for a, b in ((re.search(r"const ARCHIVE = '([^']+)'", s).group(1), f'http://127.0.0.1:{gh.server_address[1]}/zip'), ('CURLPROTO_HTTPS', 'CURLPROTO_HTTP'), ('const PAUSE = 15', f'const PAUSE = {pause}')): assert s.count(a) == 1, a; s = s.replace(a, b)
        open(d + '/maj.php', 'w', encoding='utf-8').write(s)
    return d, servir(d, php)
def servir(d, php=()):
    p = port(); PROCS.append(subprocess.Popen(['php', *php, '-S', f'127.0.0.1:{p}', '-t', d], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
    for _ in range(50):
        try: urllib.request.urlopen(f'http://127.0.0.1:{p}/perso.txt', timeout=1); break
        except Exception: time.sleep(.05)
    return f'http://127.0.0.1:{p}/'
def maj(u, suite='', accept='application/json'):
    try:
        with urllib.request.urlopen(urllib.request.Request(u + 'maj.php' + suite, headers={'Accept': accept}), timeout=30) as r: c, t = r.status, r.read().decode()
    except urllib.error.HTTPError as e: c, t = e.code, e.read().decode()
    return c, (json.loads(t) if accept == 'application/json' else t)
lire = lambda f: open(f, 'rb').read(); C1, C2, C3 = 'a' * 40, 'b' * 40, 'c' * 40
meme = lambda d, l=LOCAL: all(os.path.exists(f'{d}/{n}') and lire(f'{d}/{n}') == x for n, x in l.items())
try:
    s = open(R + '/installation/maj.php', encoding='utf-8').read()
    check("'https://codeload.github.com/667freezee/chez-gani-site/zip/refs/heads/main'" in s and 'CURLPROTO_HTTPS' in s and not re.search(r'\$_(GET|POST|REQUEST|COOKIE|FILES)|php://input|eval|exec\(|system\(|SSL_VERIFY', s.replace('curl_exec(', '')), 'maj.php : une seule source, en https, aucun réglage reçu des visiteurs')
    # ---- première mise à jour, puis rien de neuf, puis un seul fichier changé
    d, u = hebergement('a'); GH['zip'] = archive(LOCAL, C1); c, r = maj(u)
    check(c == 200 and r['etat'] == 'mis_a_jour' and r['commit'] == C1 and r['fichiers'] == r['changes'] == len(LOCAL) and meme(d), f"première mise à jour : {r['changes']} fichiers installés")
    check(lire(d + '/perso.txt').decode() == 'à garder' and 'const ARCHIVE' in lire(d + '/maj.php').decode() and not [x for _, _, f in os.walk(d) for x in f if 'nouveau' in x], 'les autres fichiers restent, maj.php ne se remplace pas, rien ne traîne')
    c, r = maj(u); check(c == 200 and r['etat'] == 'a_jour' and r['changes'] == 0, 'rien de neuf : rien n\'est réécrit')
    neuf = {**LOCAL, 'index.html': LOCAL['index.html'].replace(b'</html>', b'<!-- neuf --></html>'), 'assets/img/nouveau/plat-1.webp': b'RIFFx'}; GH['zip'] = archive(neuf, C2); c, r = maj(u)
    check(c == 200 and r['changes'] == 2 and meme(d, neuf) and r['commit'] == C2, 'version suivante : seulement les 2 fichiers changés, nouveau dossier créé')
    c, t = maj(u, accept='text/html,*/*'); check(c == 200 and 'Le site est à jour' in t and 'Dernière mise à jour' in t, 'ouverte dans un navigateur : « Le site est à jour », avec la date')
    avant = GH['demandes']; c, r = maj(u, '?depot=mechant/depot&url=http://exemple.test/x.zip&commit=' + C3); check(r['commit'] == C2 and meme(d, neuf) and GH['demandes'] == avant + 1, 'des réglages ajoutés à l\'adresse : ignorés')
    # ---- ce qui doit être refusé
    page = lire(d + '/index.html')
    for nom in ('../dehors.html', 'x.php', 'x.php.html', 'assets/.htaccess', '.htaccess', 'assets/../../y.css', 'a b.html', 'x.phtml', 'x.PHP5.txt', 'sans-extension'):
        GH['zip'] = archive({**neuf, nom: b'mechant', 'index.html': LOCAL['index.html'] + b'<!-- 3 -->'}, C3); c, r = maj(u); ok = c == 422 and lire(d + '/index.html') == page and not os.path.exists(os.path.normpath(d + '/' + nom)); check(ok, f'fichier refusé : {nom}') if not ok else None
    check(True, 'dix noms de fichiers dangereux : tous refusés, site inchangé') if lire(d + '/index.html') == page else None
    for quoi, z, k in (('page d\'accueil abîmée', archive({**neuf, 'index.html': b'<title>Chez Gani</title> coup'}, C3), 200), ('page d\'un autre site', archive({**neuf, 'index.html': b'<title>Autre</title></html>'}, C3), 200), ('sans page d\'accueil', archive({k: v for k, v in neuf.items() if k != 'index.html'}, C3), 200),
                       ('archive coupée', archive(neuf, C3, 3000), 200), ('GitHub en panne', b'oups', 500), ('réponse qui n\'est pas une archive', b'<html>', 200), ('sans numéro de version', archive(neuf, 'x'), 200)):
        GH.update(zip=z, code=k); c, r = maj(u); check(c in (422, 502) and r['etat'] == 'erreur' and lire(d + '/index.html') == page and 'pas changé' in r['message'], f'{quoi} : {r["message"]}')
    GH.update(zip=b'404: Not Found', code=404); c, r = maj(u); c2, t = maj(u, accept='text/html'); check(c == c2 == 503 and r['etat'] == 'vide' and 'Presque prêt' in t and lire(d + '/index.html') == page, 'dépôt pas encore créé ou vide : « Presque prêt », ' + r['message'])
    GH['code'] = 200
    d6, u6 = hebergement('f', pause=3); GH.update(zip=b'', code=404); a = [maj(u6) for _ in range(2)]; n = GH['demandes']; b = maj(u6); GH.update(zip=archive(LOCAL, C1), code=200); time.sleep(3.2); e = maj(u6); f = maj(u6)
    check([x[1]['etat'] for x in (*a, b, e, f)] == ['vide', 'vide', 'vide', 'mis_a_jour', 'a_jour'] and b[0] == 503 and GH['demandes'] == n + 1 and meme(d6), 'page rouverte tout de suite après un échec : même réponse, jamais « à jour » à tort')
    # ---- hébergement qui désactive des fonctions de PHP, ou sans dossier provisoire
    d5, u5 = hebergement('e', php=('-d', 'disable_functions=set_time_limit,ini_set,ignore_user_abort,flock,chmod,tempnam,exec,shell_exec,system,passthru,proc_open,popen,mail', '-d', 'sys_temp_dir=/n-existe-pas')); GH['zip'] = archive(LOCAL, C1); c, r = maj(u5)
    check(c == 200 and r['etat'] == 'mis_a_jour' and meme(d5) and not [x for x in os.listdir(d5) if x.endswith('.zip')], 'hébergement plus strict (fonctions désactivées, pas de dossier provisoire) : la mise à jour passe quand même')
    # ---- deux demandes en même temps ; demandes trop rapprochées ; dossier protégé
    trois, bons = [u, servir(d), servir(d)], 0; GH['attente'] = .4   # un serveur par demande : celui de PHP peut faire attendre deux demandes l'une derrière l'autre
    for k in range(10):
        GH['zip'] = archive({**LOCAL, 'essai.txt': b'%d' % k}, C1); rep = []; n = GH['demandes']; fils = [threading.Thread(target=lambda x=x: rep.append(maj(x)[0])) for x in trois]; [f.start() for f in fils]; [f.join() for f in fils]
        bons += sorted(rep) == [200, 429, 429] and GH['demandes'] == n + 1 and meme(d) and lire(d + '/essai.txt') == b'%d' % k
    GH['attente'] = 0; check(bons == 10, f'trois demandes en même temps : une travaille, les autres attendent leur tour ({bons} fois sur 10)')
    d2, u2 = hebergement('b', pause=15); maj(u2); n = GH['demandes']; r = [maj(u2) for _ in range(5)]; check(GH['demandes'] == n and all(c == 200 and x['commit'] == C1 for c, x in r), 'demandes répétées : au plus une vérification toutes les 15 secondes')
    # ---- le script lancé par GitHub, de bout en bout
    def deployer(u, commit, **env):
        e = tempfile.mktemp(dir=T); r = subprocess.run([sys.executable, R + '/outils/mettre_en_ligne.py'], env={'PATH': os.environ['PATH'], 'ADRESSE': u, 'GITHUB_SHA': commit, 'ETAT': e, 'ESSAIS': '6', 'PAUSE': '.4', 'NO_PROXY': '127.0.0.1', **env}, capture_output=True, text=True); return r.returncode, json.load(open(e, encoding='utf-8')), r.stdout + r.stderr
    d3, u3 = hebergement('c'); GH['zip'] = archive(LOCAL, C1); c, s, o = deployer(u3, C1); check(c == 0 and s['etat'] == 'en_ligne' and meme(d3), f"mise en ligne complète : {s['message']} ({s['fichiers']} fichiers)")
    GH['zip'] = archive(LOCAL, C2); threading.Timer(1, lambda: GH.update(zip=archive(LOCAL, C3))).start(); c, s, o = deployer(u3, C3); check(c == 0 and s['etat'] == 'en_ligne', 'GitHub donne d\'abord l\'ancienne version : on attend la bonne')
    d4, u4 = hebergement('d', maj=False); c, s, o = deployer(u4, C1); check(c == 0 and s['etat'] == 'pas_relie', 'maj.php pas encore envoyé : ' + s['message'])
    open(d4 + '/maj.php', 'w').write('<?php http_response_code(200); echo "<" . "?php const ARCHIVE";'); c, s, o = deployer(u4, C1); check(c == 0 and s['etat'] == 'pas_relie' and 'PHP n\'est pas actif' in s['message'] and s['site affiché'].startswith('différent'), 'hébergement sans PHP : ' + s['message'])
    shutil.copytree(R + '/site', d4, dirs_exist_ok=True); c, s, o = deployer(u4, C1); check(c == 0 and s['etat'] == 'pas_relie' and s['site affiché'].startswith('identique'), 'hébergement sans PHP, site envoyé à la main : site affiché ' + s['site affiché'])
    os.remove(d4 + '/assets/img/kebab-640.webp'); c, s, o = deployer(u4, C1); check(s['site affiché'].startswith('différent') and s['fichiers'][0].startswith('assets/img/kebab-640.webp : 404'), 'une image manque dans l\'envoi à la main : ' + s['fichiers'][0])
    GH['zip'] = archive({**LOCAL, 'index.html': b'<title>Autre</title>'}, C1); c, s, o = deployer(u3, C1); check(c == 1 and 'page d\'accueil' in s['reponse'], 'version refusée par l\'hébergement : ' + s['reponse'])
    GH['zip'] = archive({**LOCAL, 'index.html': LOCAL['index.html'] + b'<p>autre'}, C2); c, s, o = deployer(u3, C2); check(c == 1 and 'montre autre chose' in s['message'], 'le site montre autre chose : ' + s['message'])
    x = T + '/casse'; shutil.copytree(R + '/site', x); os.remove(x + '/assets/img/kebab-640.webp'); n = GH['demandes']; c, s, o = deployer(u3, C1, SITE=x); check(c == 1 and s['manque'] == ['assets/img/kebab-640.webp'] and GH['demandes'] == n, 'image oubliée : ' + s['message'])
    # ---- certificat du site : pas valable (cas d'un site neuf), puis valable
    pem = T + '/site.pem'; subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=127.0.0.1', '-addext', 'subjectAltName=IP:127.0.0.1', '-keyout', pem + '.cle', '-out', pem], check=True, capture_output=True)
    d7, u7 = hebergement('g'); vers = {'p': int(u7.split(':')[2].strip('/')), 'renvoi': False}
    class Https(http.server.BaseHTTPRequestHandler):   # la porte https du même site
        def log_message(self, *a): pass
        def do_GET(self):
            c = http.client.HTTPConnection('127.0.0.1', vers['p']); c.request('GET', self.path, headers={'Accept': self.headers.get('Accept', '*/*')}); x = c.getresponse(); b = x.read(); self.send_response(x.status); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    class Renvoi(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): self.send_response(301); self.send_header('Location', 'https://127.0.0.1/'); self.send_header('Content-Length', '0'); self.end_headers()
    sec = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Https); sec.daemon_threads = True; sec.handle_error = lambda *a: None; ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(pem, pem + '.cle'); sec.socket = ctx.wrap_socket(sec.socket, server_side=True, do_handshake_on_connect=False); threading.Thread(target=sec.serve_forever, daemon=True).start()
    ren = socketserver.ThreadingTCPServer(('127.0.0.1', 0), Renvoi); ren.daemon_threads = True; threading.Thread(target=ren.serve_forever, daemon=True).start(); us = f'https://127.0.0.1:{sec.server_address[1]}/'
    GH['zip'] = archive(LOCAL, C1); c, s, o = deployer(us, C1, ADRESSE_HTTP=u7); check(c == 0 and s['etat'] == 'sans_certificat' and meme(d7) and 'self-signed' in s['diagnostic']['certificat'] and any('127.0.0.1' in x for x in s['diagnostic']['certificat présenté']), 'certificat pas valable : le site est installé, et le souci est signalé — ' + s['message'])
    c, s, o = deployer(us, C1, ADRESSE_HTTP=f'http://127.0.0.1:{ren.server_address[1]}/'); check(c == 1 and 'impose https' in s['message'] and s['secondes'] < 5, 'certificat pas valable et https imposé : ' + s['message'])
    GH['zip'] = archive(LOCAL, C2); c, s, o = deployer(us, C2, CURL_CA_BUNDLE=pem); check(c == 0 and s['etat'] == 'en_ligne' and 'diagnostic' not in s, 'certificat valable : ' + s['message'])
    if VUES:
        from playwright.sync_api import sync_playwright
        os.makedirs(VUES, exist_ok=True); GH['zip'] = archive(LOCAL, C1)
        with sync_playwright() as p:
            b = p.chromium.launch(); g = b.new_page(viewport={'width': 390, 'height': 700}, device_scale_factor=2); g.goto(u3 + 'maj.php'); g.screenshot(path=VUES + '/maj-ok.png'); GH['code'] = 500; g.goto(u3 + 'maj.php'); g.screenshot(path=VUES + '/maj-panne.png'); GH['code'] = 404; g.goto(u3 + 'maj.php'); g.screenshot(path=VUES + '/maj-vide.png'); b.close()
finally: [p.terminate() for p in PROCS]
print('---', 'AUCUN ÉCHEC' if not echecs else f'{echecs} ÉCHEC(S)'); os._exit(1 if echecs else 0)
