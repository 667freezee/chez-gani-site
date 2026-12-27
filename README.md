# chezgani.ch

Le site de Chez Gani, Grand Rue 22, 1530 Payerne : une seule page, hébergée chez Infomaniak.

- `site/` : ce qui est en ligne, tel quel.
- `installation/maj.php` : posé une seule fois sur l'hébergement, à côté de `index.html`. Il vient chercher ici la dernière version de `site/`.
- `outils/` et `.github/workflows/` : après chaque modification, demandent la mise à jour, puis vérifient ce que voient les visiteurs.
- `tests/` : les essais à faire avant chaque mise en ligne.

## Comment une modification arrive en ligne

1. Un changement est ajouté à la branche `main`.
2. GitHub ouvre https://chezgani.ch/maj.php : l'hébergement télécharge `site/` et remplace les fichiers changés, la page d'accueil en dernier.
3. GitHub compare le site avec `site/`, fichier par fichier, et note le résultat dans `etat.json`, sur la branche `etat`.

Aucun mot de passe n'est utilisé ni gardé. Si quelque chose ne va pas (archive incomplète, page abîmée, fichier inattendu), rien ne change en ligne.

## Première installation

1. Ce dépôt doit être public : l'hébergement le lit sans mot de passe.
2. Envoyer `installation/maj.php` dans le dossier du site avec Web FTP. Il faut un hébergement avec PHP (pas l'offre gratuite Starter).
3. Ouvrir https://chezgani.ch/maj.php : « Le site est à jour ».

## Revenir à la version d'avant

`git revert` du changement, puis `git push` : l'ancienne version revient de la même façon.
