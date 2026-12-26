FROM nginxinc/nginx-unprivileged:stable-alpine

LABEL maintainer="DevOps Platform Team"
LABEL application="Enterprise DevSecOps Dashboard"
LABEL version="1.0.0"

WORKDIR /usr/share/nginx/html

COPY --chown=101:101 index.html /usr/share/nginx/html/index.html

USER 101

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1
