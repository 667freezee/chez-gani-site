<?php
/* Mise à jour de chezgani.ch, sans mot de passe.
   GitHub ouvre cette page après chaque modification du site ; on peut aussi l'ouvrir soi-même : https://chezgani.ch/maj.php
   Elle télécharge la dernière version du dossier site/ du dépôt GitHub ci-dessous et la copie à côté d'elle.

   Sans danger si un inconnu l'ouvre : elle ne reçoit aucun réglage, ne prend que ce dépôt-là, en https, et n'écrit que des fichiers de site
   (jamais de PHP ni de .htaccess). Une fois toutes les 15 secondes au plus. La page d'accueil est remplacée en dernier et d'un seul coup.
   Rien n'est effacé. Ce fichier ne se remplace pas tout seul : pour le changer, il faut l'envoyer par Web FTP. */
const ARCHIVE = 'https://codeload.github.com/667freezee/chez-gani-site/zip/refs/heads/main';
const DOSSIER = 'site/';        // dans le dépôt
const SIGNE = 'Chez Gani';      // ce que la page d'accueil doit contenir
const TYPES = 'html|css|js|json|txt|xml|svg|png|jpe?g|webp|avif|ico|woff2?|pdf|webmanifest';
const PAUSE = 15, TAILLE_MAX = 40000000;

foreach ([['ini_set', 'display_errors', '0'], ['set_time_limit', 120], ['ignore_user_abort', true]] as $f) if (function_exists($f[0])) @call_user_func_array($f[0], array_slice($f, 1));   // certains hébergements les désactivent
header('Cache-Control: no-store'); header('X-Robots-Tag: noindex'); header('X-Content-Type-Options: nosniff');

function finir(int $code, string $etat, string $message, array $plus = []) {   // en JSON pour GitHub, en clair pour quelqu'un
    http_response_code($code);
    $r = ['etat' => $etat, 'message' => $message] + $plus;
    if (strpos((string) ($_SERVER['HTTP_ACCEPT'] ?? ''), 'text/html') === false) {
        header('Content-Type: application/json; charset=utf-8'); echo json_encode($r, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_PARTIAL_OUTPUT_ON_ERROR); exit;
    }
    header('Content-Type: text/html; charset=utf-8'); $h = function ($x) { return htmlspecialchars((string) $x, ENT_QUOTES, 'UTF-8'); };
    $quand = isset($r['le']) ? (new DateTime('@' . (int) $r['le']))->setTimezone(new DateTimeZone('Europe/Zurich'))->format('d.m.Y à H:i') : '';
    echo '<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mise à jour du site</title>',
        '<style>body{margin:0;min-height:100vh;display:grid;place-content:center;gap:14px;padding:24px;box-sizing:border-box;font:600 18px/1.45 Inter,system-ui,sans-serif;color:#13294B;text-align:center}h1{margin:0;font-size:28px;line-height:1.2}p{margin:0;max-width:34ch}a{justify-self:center;margin-top:8px;padding:14px 22px;border-radius:12px;background:#1B4F9C;color:#fff;text-decoration:none}</style>',
        '<h1>', $h(['erreur' => 'La mise à jour n\'a pas marché', 'vide' => 'Presque prêt', 'occupe' => 'Mise à jour en cours'][$etat] ?? 'Le site est à jour'), '</h1><p>', $h($message), '</p>',
        $quand ? '<p>Dernière mise à jour :<br>' . $h($quand) . '</p>' : '', '<a href="./">Voir le site</a></html>';
    exit;
}

$fiche = @fopen(__DIR__ . '/maj.json', 'c+');   // la fiche : dernière vérification, version en place, dernier échec
if (!$fiche) finir(500, 'erreur', 'Le dossier du site refuse l\'écriture.');
$pris = 0; if (function_exists('flock') && !flock($fiche, LOCK_EX | LOCK_NB, $pris) && $pris) finir(429, 'occupe', 'Une mise à jour est déjà en cours.');
$avant = json_decode((string) stream_get_contents($fiche), true); $avant = is_array($avant) ? $avant : [];
if (time() - (int) ($avant['vu'] ?? 0) < PAUSE) {   // rouverte trop vite : même réponse que la dernière fois
    if (isset($avant['echec'])) finir((int) $avant['echec'][0], (string) $avant['echec'][1], (string) $avant['echec'][2]);
    finir(200, 'a_jour', 'Le site vient d\'être vérifié.', ['commit' => $avant['commit'] ?? '', 'le' => $avant['le'] ?? null]);
}
function noter(array $x) { global $fiche; ftruncate($fiche, 0); rewind($fiche); fwrite($fiche, json_encode($x, JSON_PARTIAL_OUTPUT_ON_ERROR)); fflush($fiche); }
function echec(int $code, string $etat, string $message, array $plus = []) { global $avant; noter(['vu' => time(), 'echec' => [$code, $etat, $message]] + $avant); finir($code, $etat, $message, $plus); }
noter(['vu' => time(), 'echec' => [500, 'erreur', 'La mise à jour ne s\'est pas terminée.']] + $avant);   // effacé à la fin si tout va bien

if (!function_exists('curl_init') || !class_exists('ZipArchive')) echec(500, 'erreur', 'Il manque une extension PHP (curl ou zip).');
$zip = (is_writable(sys_get_temp_dir()) ? sys_get_temp_dir() : __DIR__) . '/maj-' . bin2hex(random_bytes(8)) . '.zip'; $h = @fopen($zip, 'xb'); if (!$h) echec(500, 'erreur', 'Pas de place pour le fichier provisoire : le site n\'a pas changé.'); register_shutdown_function(function () use ($zip) { @unlink($zip); });
$c = curl_init(ARCHIVE);
curl_setopt_array($c, [CURLOPT_FILE => $h, CURLOPT_FAILONERROR => true, CURLOPT_FOLLOWLOCATION => false, CURLOPT_PROTOCOLS => CURLPROTO_HTTPS, CURLOPT_CONNECTTIMEOUT => 10, CURLOPT_TIMEOUT => 60,
    CURLOPT_USERAGENT => 'chezgani.ch', CURLOPT_NOPROGRESS => false, CURLOPT_PROGRESSFUNCTION => function ($c, $total, $recu) { return $recu > TAILLE_MAX ? 1 : 0; }]);
$ok = curl_exec($c); $faute = curl_error($c); $http = curl_getinfo($c, CURLINFO_RESPONSE_CODE); fclose($h);
if ($http === 404) echec(503, 'vide', 'Ce fichier est bien installé. Le site n\'est pas encore sur GitHub.');
if (!$ok) echec(502, 'erreur', 'GitHub ne répond pas : le site n\'a pas changé.', ['technique' => $faute]);

$z = new ZipArchive();
if ($z->open($zip) !== true) echec(502, 'erreur', 'Archive illisible : le site n\'a pas changé.');
$commit = (string) $z->getArchiveComment(); $neufs = []; $total = 0;
for ($i = 0; $i < $z->numFiles; $i++) {
    $s = $z->statIndex($i); $nom = substr($s['name'], (int) strpos($s['name'], '/') + 1);   // sans le premier dossier, « chez-gani-site-main/ »
    if (strpos($nom, DOSSIER) !== 0 || substr($nom, -1) === '/') continue;
    $nom = substr($nom, strlen(DOSSIER)); $total += $s['size'];
    if (!preg_match('~^(?:[A-Za-z0-9_-][A-Za-z0-9._-]*/)*[A-Za-z0-9_-][A-Za-z0-9._-]*\.(?:' . TYPES . ')\z~', $nom) || stripos($nom, '.ph') !== false) echec(422, 'erreur', 'Fichier refusé (' . $nom . ') : le site n\'a pas changé.');
    if ($total > TAILLE_MAX) echec(422, 'erreur', 'Le site est trop lourd : il n\'a pas changé.');
    $d = $z->getFromIndex($i); if ($d === false || strlen($d) !== $s['size']) echec(502, 'erreur', 'Archive abîmée : le site n\'a pas changé.');
    $neufs[$nom] = $d;
}
$page = $neufs['index.html'] ?? '';
if (!preg_match('/^[0-9a-f]{40}$/', $commit) || strpos($page, SIGNE) === false || strpos($page, '</html>') === false) echec(422, 'erreur', 'La page d\'accueil manque ou est abîmée : le site n\'a pas changé.');
unset($neufs['index.html']); $neufs['index.html'] = $page;   // en dernier

$racine = realpath(__DIR__); $changes = 0;
foreach ($neufs as $nom => $d) {
    $f = $racine . '/' . $nom; $dossier = dirname($f);
    if (is_file($f) && filesize($f) === strlen($d) && hash_file('sha256', $f) === hash('sha256', $d)) continue;
    if ((!is_dir($dossier) && !@mkdir($dossier, 0755, true)) || strpos(realpath($dossier) . '/', $racine . '/') !== 0
        || @file_put_contents($f . '.nouveau', $d) !== strlen($d) || !@rename($f . '.nouveau', $f)) { @unlink($f . '.nouveau'); echec(500, 'erreur', 'Écriture refusée (' . $nom . '), la page d\'accueil n\'a pas changé.'); }
    if (function_exists('chmod')) @chmod($f, 0644);
    $changes++;
}
$le = $changes || !isset($avant['le']) || ($avant['commit'] ?? '') !== $commit ? time() : $avant['le'];
noter(['vu' => time(), 'commit' => $commit, 'le' => $le]);
finir(200, $changes ? 'mis_a_jour' : 'a_jour', $changes ? 'Nouvelle version installée.' : 'Rien de nouveau.', ['commit' => $commit, 'le' => $le, 'fichiers' => count($neufs), 'changes' => $changes]);
