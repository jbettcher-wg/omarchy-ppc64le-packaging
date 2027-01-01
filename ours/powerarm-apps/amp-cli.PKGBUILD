# Amp's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Amp's licence is non-transferable
# and non-sublicensable, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT; a copy is in omarchy/). Measured 2026-12-09: the arm64
# 0.0.1796817645-g356eb0 build prints its version under POWERarm. On POWER,
# mise stays the manager for agent CLIs; this is the system package for anyone
# who asks for amp-cli by name.
pkgname=amp-cli
pkgver=0.0.1798761652
pkgrel=1
epoch=1   # keeps yay from replacing this with an AUR package of the same name
_hash=g8d5bf2
pkgdesc="Amp, the frontier coding agent, in your terminal (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://ampcode.com"
license=('LicenseRef-Amp')
depends=('powerarm')
# The binary is a Bun executable with its JavaScript appended; stripping breaks it.
options=('!strip' '!debug')
_dl="https://static.ampcode.com/cli/${pkgver}-${_hash}"
source=('amp-cli-TERMS'
        "amp-${pkgver}-aarch64::${_dl}/amp-linux-arm64")
sha256sums=('a5bae9130f30271361735d96f731733f3fe0a5a666df72f1456e4ab823c4de66'
            '019dbbcd9d2b9fb7590bc322fbabc2f67e93a2f861507b006d99b02fa866323d')

package() {
  install -Dm755 "${srcdir}/amp-${pkgver}-aarch64" "${pkgdir}/usr/lib/amp-cli/amp"
  install -Dm644 amp-cli-TERMS "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE"
  install -dm755 "${pkgdir}/usr/bin"
  cat >"${pkgdir}/usr/bin/amp" <<'WRAPPER'
#!/bin/sh
export AMP_SKIP_UPDATE_CHECK=1
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/amp-cli/amp "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/amp"
}
