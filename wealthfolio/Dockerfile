FROM ghcr.io/wealthfolio/wealthfolio:3.14.1@sha256:083fc9542e855fa9f9ef67e3c67ab330bdea4ef8ff17e59f43ec722bff9c2530

ARG BUILD_VERSION="0.1.2"
ARG BUILD_ARCH
ARG ALPINE_BRANCH="3.24"
ARG BUSYBOX_MIN_VERSION="1.37.0-r35"

USER root
RUN test "$(cut -d. -f1,2 /etc/alpine-release)" = "$ALPINE_BRANCH" \
    && apk upgrade --no-cache \
    && apk add --no-cache "busybox>=$BUSYBOX_MIN_VERSION" \
       "busybox-binsh>=$BUSYBOX_MIN_VERSION" "ssl_client>=$BUSYBOX_MIN_VERSION" \
       jq openssl su-exec tini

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
