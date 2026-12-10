# Devin for Terminal's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Cognition's terms forbid copying
# it, so it is never on our servers. Adapted from Omarchy's recipe (MIT; a copy
# is in omarchy/). The binary is static (measured 2026-12-09: 3000.16.16
# prints its version under POWERarm). On POWER, mise stays the manager for
# agent CLIs; this is the system package for anyone who asks for devin-cli by
# name. /usr/bin/devin is a wrapper that adds POWERARM_HOSTSHELL, where
# Omarchy links the binary directly.
pkgname=devin-cli
pkgver=3000.16.16
pkgrel=1
epoch=1   # keeps yay from replacing this with an AUR package of the same name
pkgdesc="Devin for Terminal, Cognition's coding agent CLI (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://docs.devin.ai/cli"
license=('LicenseRef-Cognition')
depends=('powerarm')
optdepends=('git: work with repositories')
options=('!strip' '!debug')
source=('Cognition-Platform-Terms'
        "devin-${pkgver}-aarch64.tar.gz::https://static.devin.ai/cli/${pkgver}/devin-${pkgver}-aarch64-unknown-linux.tar.gz")
sha256sums=('de69acad53d40805405affe8bcdd80c0c2c8fe60a2389ac2ebb6b402fb9e1a4b'
            'bfec88bd4d63fc91531b56f18567d07bf6553e57685b24ee26a48457e0040939')
noextract=("devin-${pkgver}-aarch64.tar.gz")

package() {
  # Devin reads its bundled docs from share/devin beside bin/.
  install -dm755 "${pkgdir}/usr/lib/${pkgname}" "${pkgdir}/usr/bin" "${pkgdir}/usr/share"
  bsdtar --no-same-owner -xf "${srcdir}/devin-${pkgver}-aarch64.tar.gz" -C "${pkgdir}/usr/lib/${pkgname}"
  mv "${pkgdir}/usr/lib/${pkgname}/share/man" "${pkgdir}/usr/share/man"
  cat >"${pkgdir}/usr/bin/devin" <<'WRAPPER'
#!/bin/sh
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/devin-cli/bin/devin "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/devin"
  install -Dm644 Cognition-Platform-Terms "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE"
}
