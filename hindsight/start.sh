#!/bin/bash
set -eu
nginx -c /etc/hindsight-ingress.conf -t
nginx -c /etc/hindsight-ingress.conf -g 'daemon off;' &
proxy=$!
/app/start-all.sh &
app=$!
shutdown() {
    trap - TERM INT
    kill -TERM "$proxy" "$app" 2>/dev/null || true
    wait "$app" || true
    wait "$proxy" || true
}
trap 'shutdown; exit 0' TERM INT
wait -n || true
shutdown
exit 1
