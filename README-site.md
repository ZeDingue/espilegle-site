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
| `assets/images/` | 8 captures en WebP + l'image de partage social |
| `robots.txt`, `sitemap.xml`, `llms.txt` | indexation, dont `Content-Signal` |
| `nginx.conf` | configuration du serveur |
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

Déposer le contenu du dossier à la racine du site, et servir `nginx.conf`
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

Les images n'ont **pas** été recompressées : test fait, le WebP sans perte est
quatre fois plus lourd et la qualité 90 ne gagne que 6 Ko au total. L'encodage
d'origine est déjà au bon niveau. Le pixel art n'a pas été rééchantillonné.
