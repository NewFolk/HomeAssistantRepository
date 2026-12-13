FROM ghcr.io/wealthfolio/wealthfolio:3.13.1@sha256:a51bf08440ec3c517b728e4d5a7d9134cc564e1749eec45bd4f0b7f39573336e

ARG BUILD_VERSION="0.1.0"
ARG BUILD_ARCH

USER root
RUN apk upgrade --no-cache && apk add --no-cache jq openssl su-exec tini

COPY --chmod=0755 run.sh /usr/local/bin/wealthfolio-ha
COPY options.jq /usr/local/share/wealthfolio-ha/options.jq
COPY LICENSE NOTICE.md /usr/local/share/wealthfolio-ha/

LABEL \
    io.hass.version="$BUILD_VERSION" \
    io.hass.type="app" \
    io.hass.arch="$BUILD_ARCH" \
    org.opencontainers.image.title="Wealthfolio for Home Assistant" \
    org.opencontainers.image.source="https://github.com/NewFolk/HomeAssistantRepository" \
    org.opencontainers.image.licenses="AGPL-3.0-only"

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s \
    CMD ["wget", "-q", "-T", "4", "-O", "/dev/null", "http://127.0.0.1:8088/api/v1/readyz"]

ENTRYPOINT ["/usr/local/bin/wealthfolio-ha"]
CMD ["/usr/local/bin/wealthfolio-server"]
