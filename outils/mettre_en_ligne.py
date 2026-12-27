#!/usr/bin/env python3
"""Après chaque modification du site : demande à l'hébergement de prendre la nouvelle version (chezgani.ch/maj.php), puis vérifie ce que voient les visiteurs.

Lancé par GitHub (.github/workflows/mise-en-ligne.yml). Aucun mot de passe : c'est l'hébergement qui vient chercher les fichiers (installation/maj.php).
Le résultat est écrit dans etat.json, que le workflow pose sur la branche « etat » : Claude le lit là."""
import html, json, os, re, subprocess, sys, tempfile, time, urllib.parse
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE, ETAT = os.environ.get('SITE') or RACINE + '/site', os.environ.get('ETAT') or RACINE + '/etat.json'
ADRESSE, COMMIT = os.environ.get('ADRESSE') or 'https://chezgani.ch/', os.environ.get('GITHUB_SHA', '')
ESSAIS, PAUSE = int(os.environ.get('ESSAIS', 30)), float(os.environ.get('PAUSE', 16)); debut = time.time()


def finir(quoi, message, code=0, **plus):   # quoi : en_ligne, pas_relie ou erreur
    r = {'commit': COMMIT[:7], 'etat': quoi, 'message': message, 'le': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'secondes': round(time.time() - debut), **plus}
    open(ETAT, 'w', encoding='utf-8').write(json.dumps(r, ensure_ascii=False, indent=1) + '\n')
    if os.environ.get('GITHUB_STEP_SUMMARY'): open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8').write(('✅ ' if quoi == 'en_ligne' else '⚠️ ') + message + '\n')
    print(('::error::' if code else '::notice::') + message if os.environ.get('GITHUB_ACTIONS') else message); sys.exit(code)


def curl(*args):
    r = subprocess.run(['curl', '-q', '-sS', '--connect-timeout', '20', '--max-time', '120', '-A', 'chezgani.ch', *args], capture_output=True)
    return r.returncode, r.stdout, r.stderr.decode('utf-8', 'replace').strip()[:300]


def controler():
    """Tout ce que la page utilise est dans site/."""
    l = sorted(os.path.relpath(os.path.join(d, n), SITE).replace(os.sep, '/') for d, _, ns in os.walk(SITE) for n in ns); page = open(SITE + '/index.html', encoding='utf-8').read()
    refs = set(re.findall(r'(?:src|href)="([^"]+)"', page)) | {x.split()[0] for s in re.findall(r'srcset="([^"]+)"', page) for x in s.split(',') if x.strip()} | set(re.findall(r'url\(["\']?([^"\')]+)', page)) | {x for x in re.findall(r'["(]https://chezgani\.ch/([^"\')]+)', page)}
    manque = sorted(r for r in {html.unescape(x).split('?')[0].split('#')[0] for x in refs} if r and not re.match(r'[a-z]+:|//', r) and r.lstrip('./') and r.lstrip('./') not in l)
    if manque or 'Chez Gani' not in page or '</html>' not in page: finir('erreur', 'La page est incomplète ou utilise des fichiers qui manquent : rien n\'a été mis en ligne.', 1, manque=manque[:20])
    return l


def installer():
    """maj.php répond avec le numéro de la version installée : on attend que ce soit la nôtre."""
    vu, refus = '', 0
    for essai in range(ESSAIS):
        code, out, err = curl('-H', 'Accept: application/json', '-w', '\n%{http_code}', ADRESSE + 'maj.php'); corps, _, http = out.decode('utf-8', 'replace').rpartition('\n')
        if http == '404': finir('pas_relie', 'chezgani.ch n\'est pas encore relié : maj.php n\'est pas sur l\'hébergement.')
        if '<?php' in corps: finir('erreur', 'PHP n\'est pas actif sur l\'hébergement : maj.php ne peut pas travailler.', 1)
        try: r = json.loads(corps)
        except ValueError: r = {}
        if COMMIT and r.get('commit') == COMMIT: return r
        vu = f"{http} {r.get('etat', '')} {r.get('message', '')} {r.get('technique', '')} {str(r.get('commit', ''))[:7]}".strip() if r else f'{http} {err} {corps[:200]}'.strip()
        refus = refus + 1 if r.get('etat') == 'erreur' and http in ('422', '500') else 0   # une seule fois peut être l'échec d'avant, que maj.php répète pendant 15 s
        if refus == 3: break
        if essai < ESSAIS - 1: time.sleep(PAUSE)
    finir('erreur', 'L\'hébergement n\'a pas pris la nouvelle version.', 1, reponse=vu)


def verifier(l):
    voulu = open(SITE + '/index.html', 'rb').read(); net = lambda b: re.sub(rb'\s+', b'', b); f = tempfile.mktemp()
    for essai in range(5):
        code, out, err = curl('-L', '-H', 'Cache-Control: no-cache', '-o', f, '-w', '%{http_code}', f'{ADRESSE}?v={int(time.time())}'); page = open(f, 'rb').read() if os.path.exists(f) else b''
        if out == b'200' and net(page) == net(voulu): break
        if essai < 4: time.sleep(PAUSE)
    else:
        t = re.search(rb'<title>(.*?)</title>', page, re.S); finir('erreur', 'La nouvelle version est installée, mais chezgani.ch montre autre chose.', 1, reponse=out.decode() + ' ' + err, titre=t.group(1).decode('utf-8', 'replace').strip()[:120] if t else '', taille=[len(page), len(voulu)])
    autres = [x for x in l if x != 'index.html']; code, out, err = curl('-w', '%{http_code} %{size_download}\\n', *[y for x in autres for y in ('-o', os.devnull, ADRESSE + urllib.parse.quote(x))])
    faux = [x + ' : ' + v for x, v in zip(autres, out.decode().split('\n')) if v != f"200 {os.path.getsize(SITE + '/' + x)}"]
    if faux or code: finir('erreur', 'La nouvelle page est en ligne, mais des images ou polices ne s\'affichent pas.', 1, fichiers=faux[:20], technique=err)


if __name__ == '__main__':
    l = controler(); r = installer(); verifier(l); finir('en_ligne', 'La nouvelle version est en ligne sur chezgani.ch.', fichiers=len(l), changes=r.get('changes'))
