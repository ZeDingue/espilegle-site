# Espilègle — site officiel

Site statique bilingue (FR/EN) du jeu **Espilègle**, développé par YazDou.
Aucun cookie, aucun traceur, aucune ressource chargée depuis un domaine tiers.

Page du jeu : https://yazdou.itch.io/haunted-sacred-update

## Contenu du dossier

| Fichier | Rôle |
|---|---|
| `index.html`, `confidentialite.html` | pages françaises |
| `en/index.html`, `en/privacy.html` | pages anglaises |
| `404.html` | page d'erreur, servie par nginx via `error_page` |
| `assets/site.css` | feuille de style unique, 5,9 Ko |
| `assets/images/` | captures en WebP (plusieurs largeurs) + l'image de partage social |
| `robots.txt`, `sitemap.xml`, `llms.txt` | indexation, dont `Content-Signal` |
| `default.conf` | configuration nginx |
| `Dockerfile` | image servie par Coolify (2 étapes) |
| `build.py` | étape de build : inline le CSS, calcule la CSP |
| `verify_site.py` | contrôle avant mise en ligne |

## Tester en local

```bash
python -m http.server 8080
```

Puis `http://localhost:8080`.

## Contrôler avant de publier

```bash
python verify_site.py
```

Vérifie que les fichiers attendus sont présents, que chaque lien interne
résout, et qu'il y a exactement un `<h1>` par page.

## Mettre en ligne

Déposer le contenu du dossier à la racine du site, et servir `default.conf`
(adapter `root`). Derrière le proxy Coolify, le TLS est terminé en amont :
le bloc `listen 80` suffit.

## Si le nom de domaine change

L'URL est écrite en dur dans les pages, le sitemap, le robots.txt et le
llms.txt — il n'y a plus de script de configuration. Pour la changer :

```bash
grep -rl "espilegle.fr" . | xargs sed -i 's|espilegle\.fr|nouveau-domaine.fr|g'
python verify_site.py
```

## Ménage effectué

- **7 images retirées (417 Ko)** : cinq variantes « -small » / « -760 » dont la
  source faisait déjà moins de 760 px — le `srcset` déclarait deux candidats à
  la *même* largeur, donc le navigateur n'avait aucun critère de choix — et les
  deux captures « météores », remplacées en V3 et plus référencées.
- `configure.py` supprimé : l'URL définitive est écrite dans les fichiers.
- `_headers` supprimé : format Netlify, sans effet sur nginx. Les en-têtes sont
  reprises dans `nginx.conf`.
- `error_page 404` ajouté à la configuration nginx : sans lui, la page 404 du
  site n'était jamais servie.

## Ce que le build fait (et pourquoi)

`build.py` ne tourne que dans Docker, jamais sur le PC. Il fait deux choses :

1. **Il inline `assets/site.css` dans les 5 pages** et retire le fichier du
   paquet. Le navigateur n'a plus d'aller-retour réseau à faire avant de
   peindre la page — c'est la « requête de blocage du rendu » signalée par
   PageSpeed (~300 ms sur mobile 4G). La feuille reste **un seul fichier**
   dans le dépôt : on ne maintient jamais 5 copies à la main.

2. **Il calcule les empreintes SHA-256 des blocs en ligne** et écrit la CSP
   dans `security-headers.conf`. C'est ce qui permet de retirer
   `'unsafe-inline'` de `script-src`. Comme les empreintes sont recalculées à
   chaque build, elles ne peuvent pas se désynchroniser du contenu.

Si `build.py` échoue, le build échoue et Coolify **garde le conteneur
précédent** en production. Une erreur ici ne peut pas mettre le site hors ligne.

## Règle à connaître : renommer une image qui change

Les images sont servies avec `Cache-Control: max-age=31536000, immutable` :
un visiteur déjà venu ne les redemande plus pendant un an.

Donc **une capture qui change, c'est un nouveau nom de fichier**
(`secrets-2.webp`, `world-hiver.webp`…). Remplacer un fichier en gardant son
nom laisserait l'ancienne image chez les visiteurs déjà venus.

## Images — correction de septembre 2026

La note précédente concluait que les images étaient « déjà au bon niveau »
parce que les réencoder à qualité 90 ne gagnait presque rien. C'était exact
sur la **qualité**, et à côté du vrai sujet : les **dimensions**.

- `.shot img` et `.hero-media img` sont en `object-fit: cover` avec un
  `aspect-ratio: 16/10`. `secrets.webp` (923×806) et `world.webp` (757×765)
  étaient donc livrés avec 30 à 40 % de hauteur que le navigateur **découpait
  sans jamais l'afficher**. Ils sont maintenant recadrés à la source au même
  16/10, centré : le rendu est identique au pixel près, le poids baisse.
- `contrasted-zones.webp` faisait 1298 px de large pour une vignette de
  galerie affichée à 383 px. Une variante 764 px a été ajoutée.
- `secrets` et `world` ont désormais un `srcset` à plusieurs largeurs, et les
  attributs `sizes` déclarent la largeur réelle d'affichage (48 vw pour les
  captures, 32 vw pour la galerie) au lieu d'un 56 vw surévalué qui poussait
  le navigateur à choisir un fichier trop grand.
- Le pixel art (`radioactivity`, `wooden-city`, `floating-fortress`) n'a
  **pas** été rééchantillonné : seulement réencodé en qualité 88.

Résultat : environ **128 Ko de moins** téléchargés à l'affichage de la page
d'accueil, sans différence visible — comparaison faite à la taille réelle
d'affichage, pas à 100 %.

## Correction nginx : les en-têtes de sécurité qui disparaissaient

`add_header` ne s'hérite pas : dès qu'un bloc `location` en déclare un seul,
**tous** ceux du niveau `server` sont ignorés pour ce bloc.

`confidentialite.html`, `en/privacy.html` et toutes les images étaient donc
servies **sans CSP, sans X-Frame-Options et sans Referrer-Policy**. La page
d'accueil, elle, passait par `location /` et gardait les siennes — c'est
pourquoi PageSpeed n'a rien vu : il n'avait testé que `/`.

Les en-têtes sont maintenant dans un fichier inclus au niveau `server` **et**
dans chaque `location` qui possède son propre `add_header`. Vérifié en
exécutant réellement nginx sur les deux configurations :
0 en-tête avant, 6 après, sur chaque page.

Au passage, `expires` et `add_header Cache-Control` étaient tous les deux
présents sur les images, ce qui envoyait **deux** `Cache-Control`
contradictoires. Il n'en reste qu'un.
