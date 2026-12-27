# Site chezgani.ch : consignes pour Claude

Ce dépôt est public : n'y mettre que ce que tout le monde peut lire. Aucun code, mot de passe, adresse e-mail personnelle, nom d'employé.

## Faire une modification

1. Modifier seulement `site/`. Tout est dans `site/index.html` (HTML, styles et script), les images et polices dans `site/assets/`.
2. `python3 tests/test_site.py` doit finir par « AUCUN ÉCHEC » (et `python3 tests/test_maj.py` si `installation/` ou `outils/` changent).
3. Regarder la page sur téléphone (320 et 390 px) et sur ordinateur. Pour un changement qui se voit beaucoup, montrer un aperçu avant de mettre en ligne.
4. Pousser sur `main` met en ligne : seulement ce que le restaurant a demandé.
5. Lire le résultat : `git fetch -q origin etat && git show FETCH_HEAD:etat.json`. Attendre que `commit` soit celui qui vient d'être poussé.
   - `en_ligne` : la nouvelle version est affichée, vérifiée fichier par fichier. Le dire seulement dans ce cas.
   - `sans_certificat` : installée, mais le certificat SSL du site n'est pas valable. Le restaurant doit l'installer dans le Manager Infomaniak (gratuit).
   - `pas_relie` : `maj.php` n'est pas sur l'hébergement, ou l'hébergement n'a pas PHP (offre Starter). « site affiché » dit si la version envoyée à la main est la bonne.
   - `erreur` : voir `message` et `reponse`. Le site d'avant reste en ligne, sauf si le message dit autre chose.

Pour refaire la vérification sans rien changer au site : noter la date et l'heure dans `outils/verifier.txt`, puis pousser.

## Où se trouve quoi

- Horaires : le tableau `#horaires` et `openingHoursSpecification` dans le bloc `application/ld+json` (Google). Toujours changer les deux.
- Vacances : `<p id="avis" data-fin="…">` sous l'en-tête, caché tout seul à la date `data-fin`, et `specialOpeningHoursSpecification` dans le bloc Google.
- Carte et prix : sections `#menu`, `#sandwich`, `#tacos`, `#assiettes`, `#salade`, `#supplements`, `#pizzas`, `#froides`. Les prix des photos (`#plats` et la photo du haut) sont écrits à part.
  Ne changer un produit, un prix ou une composition que si le restaurant le demande. La même carte existe dans le système de commande et sur les supports imprimés : le signaler.
- Une image ou une police remplacée prend un nouveau nom de fichier : les navigateurs gardent l'ancienne sous le même nom.
- QR codes de table (autocollants A7, décembre 2026) : `/?t=12#menu` pour les tables 1 à 50, `/?t#menu` sans numéro (un premier fichier avait `/?table#menu`). Ces adresses doivent toujours marcher. Quand la commande à table sera en ligne, renvoyer `?t=12` vers https://commande.chezgani.ch/t/12, `?t` et `?table` vers https://commande.chezgani.ch/.

## Style

Orange #E9711C, bleu #1B4F9C, bleu nuit #13294B, bleu clair #EAF1FA, polices Inter Display Black et Inter, fond blanc.
Logo toujours sur deux lignes et sur fond blanc, sans slogan. Rester très simple : pas de texte explicatif ni de formule comme « Sauces faites maison ». Textes en français.

## Mise en ligne

- `installation/maj.php` ne se remplace pas tout seul : s'il change, le restaurant doit le renvoyer par Web FTP. À éviter.
- Il n'installe que des fichiers de site (liste `TYPES`), jamais de PHP ni de `.htaccess`, et n'efface rien : un fichier retiré de `site/` reste en ligne.
- Infomaniak désactive `set_time_limit`, `exec` et d'autres fonctions de PHP : ne pas les appeler sans vérifier qu'elles existent.
- Ne jamais demander ni accepter de mot de passe FTP : ce système n'en a pas besoin.
