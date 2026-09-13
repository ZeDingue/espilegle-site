# Espilègle — site statique servi par nginx.
#
# Versions épinglées : un déploiement doit produire le même résultat
# aujourd'hui et dans six mois. On fait monter la version en modifiant ces
# lignes, pas en subissant une mise à jour silencieuse de `latest`.

# ---------------------------------------------------------------------
# Étape 1 — préparation
#
# Cette étape n'existe QUE pendant le build. Elle inline le CSS dans les
# pages (suppression de la requête bloquante vue par PageSpeed) et calcule
# les empreintes CSP des blocs en ligne. Python ne part pas en production :
# l'image finale reste un nginx alpine nu.
#
# Si build.py échoue, le build échoue — et Coolify laisse tourner le
# conteneur précédent. Une erreur ici ne peut pas mettre le site hors ligne.
# ---------------------------------------------------------------------
FROM python:3.12-alpine AS build
WORKDIR /src
COPY public/ ./public/
COPY build.py ./
RUN python build.py

# ---------------------------------------------------------------------
# Étape 2 — image servie
# ---------------------------------------------------------------------
FROM nginx:1.27-alpine

COPY default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /src/security-headers.conf /etc/nginx/snippets/security-headers.conf
COPY --from=build /src/public/ /usr/share/nginx/html/

# Le build ne doit jamais produire une configuration invalide : on le vérifie
# ici plutôt que de le découvrir au démarrage du conteneur en production.
RUN nginx -t

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1/health || exit 1
