# Espilègle — site statique servi par nginx.
#
# Même schéma que le site VitrineSolaire : version épinglée, contenu dans
# public/, configuration déposée dans conf.d. Un déploiement doit produire le
# même résultat aujourd'hui et dans six mois — on fait monter la version en
# modifiant cette ligne, pas en subissant une mise à jour silencieuse de
# `latest`.
FROM nginx:1.27-alpine

# Pas de templates/envsubst ici, contrairement au site VitrineSolaire : ce site
# n'a aucune variable à injecter au démarrage (ni webhook n8n, ni proxy Umami).
# La configuration part donc directement dans conf.d.
COPY default.conf /etc/nginx/conf.d/default.conf

COPY public/ /usr/share/nginx/html/

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- http://127.0.0.1/health || exit 1
