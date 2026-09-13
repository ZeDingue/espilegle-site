#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Etape de build du site Espilegle. Tourne dans l'image Docker, jamais sur le PC.

Elle fait deux choses, et les deux servent le meme but : supprimer la requete
bloquante signalee par PageSpeed sans affaiblir la politique de securite.

  1. Elle remplace <link rel="stylesheet" href=".../site.css"> par le contenu
     du CSS dans un <style>. Le navigateur n'a plus d'aller-retour reseau a
     faire avant de peindre la page (~300 ms sur mobile 4G).

     La feuille reste UN SEUL fichier dans le depot : c'est le build qui la
     recopie dans les 5 pages. On ne maintient donc jamais 5 copies a la main.

  2. Elle calcule les empreintes SHA-256 de tous les blocs <style> et <script>
     en ligne, et ecrit la CSP correspondante dans security-headers.conf.

     C'est ce qui permet de retirer 'unsafe-inline' de script-src -- le point
     "Garantir l'efficacite de la CSP contre les attaques XSS" du rapport.
     Comme les empreintes sont CALCULEES a chaque build et non recopiees a la
     main, elles ne peuvent pas se desynchroniser du contenu : modifier le CSS
     ou le JSON-LD met la CSP a jour toute seule.

Si cette etape echoue, le build echoue et Coolify garde le conteneur precedent
en production. Une erreur ici ne peut donc pas mettre le site hors ligne.
"""

import base64
import hashlib
import pathlib
import re
import sys

RACINE = pathlib.Path("public")
CSS = RACINE / "assets" / "site.css"

# Tolerant a l'ordre des attributs : les 5 pages ne l'ecrivent pas pareil
# (href avant rel dans les unes, apres dans les autres, chemin relatif ou absolu).
LIEN_CSS = re.compile(
    r'<link\b(?=[^>]*\brel="stylesheet")(?=[^>]*\bhref="[^"]*site\.css")[^>]*>', re.I)
STYLE = re.compile(r"<style\b[^>]*>(.*?)</style>", re.I | re.S)
SCRIPT = re.compile(r"<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>", re.I | re.S)


def empreinte(contenu):
    """Empreinte CSP d'un bloc en ligne : SHA-256 des octets EXACTS situes
    entre les balises, sans rien normaliser -- un espace en plus change la
    valeur, c'est le principe."""
    h = hashlib.sha256(contenu.encode("utf-8")).digest()
    return "'sha256-%s'" % base64.b64encode(h).decode("ascii")


def main():
    if not CSS.exists():
        sys.exit("build : %s introuvable" % CSS)
    css = CSS.read_text(encoding="utf-8")

    pages = sorted(RACINE.rglob("*.html"))
    if not pages:
        sys.exit("build : aucune page HTML dans %s" % RACINE)

    styles, scripts, inlinees = set(), set(), 0
    for page in pages:
        html = page.read_text(encoding="utf-8")

        html, n = LIEN_CSS.subn("<style>%s</style>" % css, html)
        if n:
            inlinees += 1
        elif "site.css" in html:
            # Un lien vers le CSS qu'on n'a pas su reconnaitre : on s'arrete
            # plutot que de livrer une page sans style.
            sys.exit("build : lien CSS non reconnu dans %s" % page)

        page.write_text(html, encoding="utf-8")
        styles.update(empreinte(m.group(1)) for m in STYLE.finditer(html))
        scripts.update(empreinte(m.group(1)) for m in SCRIPT.finditer(html))

    if inlinees != len(pages):
        sys.exit("build : %d pages sur %d seulement ont recu le CSS"
                 % (inlinees, len(pages)))

    # Plus personne ne reference site.css : on ne le publie pas.
    CSS.unlink()

    csp = "; ".join([
        "default-src 'self'",
        "style-src 'self' " + " ".join(sorted(styles)),
        # Pas de 'unsafe-inline' : chaque bloc en ligne est autorise nommement.
        "script-src 'self' " + " ".join(sorted(scripts)),
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "form-action 'none'",
        "frame-ancestors 'self'",
        "base-uri 'self'",
        "object-src 'none'",
    ])

    entetes = """# Genere par build.py -- ne pas modifier a la main.
#
# Inclus a la fois au niveau server ET dans chaque bloc location qui declare
# son propre add_header. C'est obligatoire : des qu'un location possede un
# add_header, nginx cesse d'heriter de ceux du niveau superieur. Sans cette
# repetition, confidentialite.html partait sans CSP ni X-Frame-Options.

add_header X-Content-Type-Options   "nosniff"                                  always;
add_header X-Frame-Options          "SAMEORIGIN"                               always;
add_header Referrer-Policy          "strict-origin-when-cross-origin"          always;
add_header Permissions-Policy       "geolocation=(), microphone=(), camera=()" always;
add_header Cross-Origin-Opener-Policy "same-origin"                            always;

# Le TLS est termine par Traefik ; cet en-tete traverse le proxy et n'est pris
# en compte par le navigateur que sur la reponse HTTPS. Volontairement SANS
# "preload" : l'inscription sur la liste preload des navigateurs est difficile
# a annuler, et n'a pas d'interet pour ce site.
add_header Strict-Transport-Security "max-age=31536000; includeSubDomains"     always;

add_header Content-Security-Policy "%s" always;
""" % csp

    pathlib.Path("security-headers.conf").write_text(entetes, encoding="utf-8")

    print("build : CSS inline dans %d pages, site.css retire du paquet" % inlinees)
    print("build : %d empreinte(s) de style, %d de script"
          % (len(styles), len(scripts)))
    for h in sorted(styles) + sorted(scripts):
        print("        %s" % h)


if __name__ == "__main__":
    main()
