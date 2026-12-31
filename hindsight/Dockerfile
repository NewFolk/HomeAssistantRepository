FROM images.hindsight.ai/hindsight:1.4.1-slim@sha256:3a5bb2e759240270e4ee789cdefe452d0207a13be58cc14eaf93dbed3a58e679

ARG BUILD_VERSION="0.1.2"
ARG BUILD_ARCH
USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx \
    && rm -rf /var/lib/apt/lists/* \
    && usermod -d /data/hindsight hindsight

COPY ingress.conf /etc/hindsight-ingress.conf
COPY --chmod=0755 start.sh /usr/local/bin/hindsight-ha
COPY run.py /usr/local/lib/hindsight-ha/run.py
COPY LICENSE NOTICE.md /usr/local/share/hindsight-ha/

ENV HOME=/data/hindsight \
    HINDSIGHT_API_DATABASE_URL="pg0?listen_addresses=127.0.0.1&max_parallel_maintenance_workers=0" \
    HINDSIGHT_API_WORKER_ID=hindsight \
    HINDSIGHT_API_WORKER_MAX_SLOTS=3 \
    HINDSIGHT_API_DB_POOL_MIN_SIZE=2 \
    HINDSIGHT_API_DB_POOL_MAX_SIZE=20 \
    HINDSIGHT_API_LLM_MAX_CONCURRENT=4 \
    HINDSIGHT_API_KB_EMBEDDINGS_PROVIDER=text \
    HINDSIGHT_API_TEXT_SEARCH_EXTENSION=native \
    HINDSIGHT_API_TEXT_SEARCH_EXTENSION_NATIVE_LANGUAGE=simple \
    HINDSIGHT_API_TENANT_EXTENSION=hindsight_api.extensions.builtin.tenant:ApiKeyTenantExtension \
    HINDSIGHT_CP_DATAPLANE_API_URL=http://127.0.0.1:8888

LABEL io.hass.version="$BUILD_VERSION" \
    io.hass.type="app" \
    io.hass.arch="$BUILD_ARCH" \
    org.opencontainers.image.title="Hindsight for Home Assistant" \
    org.opencontainers.image.source="https://github.com/NewFolk/HomeAssistantRepository"

HEALTHCHECK --interval=30s --timeout=10s --start-period=150s \
    CMD python3 -m hindsight_api.http_probe http://127.0.0.1:8888/health/ready 4 \
    && python3 -m hindsight_api.http_probe http://127.0.0.1:9999/api/health 4

ENTRYPOINT ["/usr/local/bin/python3", "-I", "/usr/local/lib/hindsight-ha/run.py"]
