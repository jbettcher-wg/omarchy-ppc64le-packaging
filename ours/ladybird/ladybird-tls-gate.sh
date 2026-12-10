#!/bin/bash
# ladybird-tls-gate.sh LADYBIRD MODE
#
# Fetches a page over HTTPS from a throwaway server on 127.0.0.1 with
# `Ladybird --headless=text`, the helper sandbox on unless MODE says otherwise.
# Exit 0 when the outcome is the one MODE expects, 1 when not, 2 on setup error.
#
# Why: on Arch Linux the trust store is symlinks. /etc/ssl/certs/
# ca-certificates.crt and /etc/ssl/cert.pem point into
# /etc/ca-certificates/extracted, and so do the hashed links in /etc/ssl/certs.
# RequestServer's Landlock sandbox granted /etc/ssl and the directory of each
# --certificate, not what the links resolve to, so every HTTPS request failed
# with curl error 77 and the packaged browser loaded no site at all
# (ladybird 0.20260905-1, measured 2026-12-10).
#
# MODE (what it runs -> what passes):
#   symlink    --certificate is a symlink into another directory  -> page loads
#   real       --certificate is the CA file itself                -> page loads
#   nosandbox  as symlink, plus --disable-sandbox                 -> page loads
#              (the server and the certificates work at all)
#   wrongca    --certificate is a CA that did not sign the server -> page does
#              not load (verification is real, not bypassed)
#   default    no --certificate: the system trust store, which does not know
#              the throwaway CA -> page does not load, and RequestServer must
#              not report curl error 77 (it could not read the trust store)
set -uo pipefail

usage() { echo "usage: $0 LADYBIRD symlink|real|nosandbox|wrongca|default" >&2; exit 2; }
(( $# == 2 )) || usage
lb=$1 mode=$2
case $mode in symlink|real|nosandbox|wrongca|default) ;; *) usage ;; esac
[[ -x $lb ]] || { echo "tls-gate: $lb is not executable" >&2; exit 2; }
for t in openssl python3 timeout; do
  command -v "$t" >/dev/null || { echo "tls-gate: missing $t" >&2; exit 2; }
done

work=$(mktemp -d "${TMPDIR:-/tmp}/lbtls.XXXXXX") || exit 2
server_pid=
cleanup() {
  [[ -n $server_pid ]] && kill "$server_pid" 2>/dev/null && wait "$server_pid" 2>/dev/null
  rm -rf "$work"
}
trap cleanup EXIT
cd "$work" || exit 2
mkdir -p ca other links www home rt
chmod 700 rt

ssl() { openssl "$@" >/dev/null 2>&1 || { echo "tls-gate: openssl $1 failed" >&2; exit 2; }; }
ssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=Ladybird gate CA" \
  -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' \
  -keyout ca/ca.key -out ca/ca.pem
ssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=Ladybird gate other CA" \
  -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' \
  -keyout other/ca.key -out other/ca.pem
ssl req -newkey rsa:2048 -nodes -subj "/CN=127.0.0.1" -keyout server.key -out server.csr
printf 'subjectAltName=IP:127.0.0.1\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\nkeyUsage=digitalSignature,keyEncipherment\n' > server.ext
ssl x509 -req -in server.csr -CA ca/ca.pem -CAkey ca/ca.key -CAcreateserial -days 2 \
  -extfile server.ext -out server.pem
# The link lives in a different directory from its target, so a grant on the
# link's directory does not cover the file.
ln -s ../ca/ca.pem links/ca.pem

marker='LBTLS page fetched over TLS'
printf '<!doctype html><html><body><p>%s</p></body></html>\n' "$marker" > www/index.html

python3 - "$work" > server.log 2>&1 <<'PY' &
import functools, http.server, ssl, sys
work = sys.argv[1]
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=f"{work}/www")
httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(f"{work}/server.pem", f"{work}/server.key")
httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
with open(f"{work}/port.tmp", "w") as f:
    f.write(str(httpd.server_address[1]))
import os; os.rename(f"{work}/port.tmp", f"{work}/port")
httpd.serve_forever()
PY
server_pid=$!
for _ in $(seq 100); do [[ -s port ]] && break; sleep 0.1; done
[[ -s port ]] || { echo "tls-gate: the HTTPS server did not start" >&2; cat server.log >&2; exit 2; }
url="https://127.0.0.1:$(cat port)/"

args=(--headless=text --temporary-profile)
case $mode in
  symlink)   args+=("--certificate=$work/links/ca.pem") ;;
  real)      args+=("--certificate=$work/ca/ca.pem") ;;
  nosandbox) args+=("--certificate=$work/links/ca.pem" --disable-sandbox) ;;
  wrongca)   args+=("--certificate=$work/other/ca.pem") ;;
  default)   ;;
esac

out=$(env -u DISPLAY -u WAYLAND_DISPLAY -u DBUS_SESSION_BUS_ADDRESS \
  HOME="$work/home" XDG_CONFIG_HOME="$work/home/config" XDG_DATA_HOME="$work/home/data" \
  XDG_CACHE_HOME="$work/home/cache" XDG_RUNTIME_DIR="$work/rt" QT_QPA_PLATFORM=offscreen \
  timeout 120 "$lb" "${args[@]}" "$url" 2> ladybird.log)
rc=$?
loaded=0
grep -qF "$marker" <<< "$out" && loaded=1
ca77=0
sed 's/\x1b\[[0-9;]*m//g' ladybird.log | grep -q 'Unable to map error (77)' && ca77=1
echo "tls-gate: $mode: exit $rc, page loaded=$loaded, curl error 77 reported=$ca77"

case $mode in
  symlink|real|nosandbox)
    (( loaded && !ca77 )) && exit 0 ;;
  wrongca)
    (( !loaded && !ca77 )) && exit 0 ;;
  default)
    (( !loaded && !ca77 )) && exit 0 ;;
esac
sed 's/\x1b\[[0-9;]*m//g' ladybird.log | grep -E 'RequestServer|Unable to map|error' | tail -8 >&2
exit 1
