# Cursor Agent's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Cursor's terms forbid reproducing
# it, so it is never on our servers. Adapted from Omarchy's recipe (MIT; a
# copy is in omarchy/). The CLI is a bash launcher for its own arm64 node and
# closed native modules, so all of it runs under POWERarm (measured
# 2026-12-09: 2026.12.04-3564be9 prints its version). On POWER, mise stays the
# manager for agent CLIs; this is the system package for anyone who asks for
# cursor-cli by name. Omarchy pins b2sums; the build check here reads sha256,
# so these are the sha256 of the same files.
pkgname=cursor-cli
pkgver=2026.12.04.1.3564be9
_upstream_ver="${pkgver%.*}"
_upstream_ver="${_upstream_ver%.*}-${pkgver##*.}"
pkgrel=1
epoch=1   # Omarchy's own epoch, from its 2025 version scheme change
pkgdesc="Cursor Agent, the terminal coding agent from Cursor (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://cursor.com/cli"
license=('LicenseRef-Cursor')
depends=('powerarm' 'git')
# Upstream bundles its own node, ripgrep and native modules; leave them as built.
options=('!strip' '!debug')
source=('Cursor-TOS'
        "cursor-cli-${_upstream_ver}-aarch64.tar.gz::https://downloads.cursor.com/lab/${_upstream_ver}/linux/arm64/agent-cli-package.tar.gz")
sha256sums=('0370f1ff6f87ce67f688ca59ab8906890e0b4406f09abeef5d7aa6b7add8ded3'
            '53792978c23e6fdd50f7153908a3e0a4afa41d861026c16fd745959eaaf5ee44')

package() {
  install -dm755 "${pkgdir}/usr/lib" "${pkgdir}/usr/bin"
  cp -r --no-preserve=ownership "${srcdir}/dist-package" "${pkgdir}/usr/lib/cursor-cli"
  install -Dm644 Cursor-TOS "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE"
  cat >"${pkgdir}/usr/bin/cursor-agent" <<'WRAPPER'
#!/bin/bash
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/cursor-cli/cursor-agent --disable-auto-update "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/cursor-agent"
}
