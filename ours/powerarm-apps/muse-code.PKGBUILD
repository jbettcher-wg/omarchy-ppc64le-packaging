# Muse Code's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Meta's terms forbid redistributing
# it, so it is never on our servers. Adapted from Omarchy's recipe (MIT; a copy
# is in omarchy/). The binary is static (measured 2026-12-09: 1.4.28-R10562.1
# prints its version under POWERarm). On POWER, mise stays the manager for
# agent CLIs; this is the system package for anyone who asks for muse-code by
# name. It sits in /usr/lib/muse-code behind a wrapper that adds
# POWERARM_HOSTSHELL, where Omarchy installs it as /usr/bin/muse directly.
pkgname=muse-code
pkgver=1.4.28.r10562.1
pkgrel=1
epoch=1   # keeps yay from replacing this with an AUR package of the same name
pkgdesc="Muse Code, Meta's terminal coding agent (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://dev.meta.ai"
license=('LicenseRef-Meta-Model-API')
depends=('powerarm' 'ca-certificates')
optdepends=('git: work with repositories')
# Arch's unrelated MusE sequencer also installs /usr/bin/muse.
conflicts=('muse')
options=('!strip' '!debug')
_upstream_ver="${pkgver/.r/-R}"
_download="https://lookaside.facebook.com/lookaside/muse/download/?channel=muse&version=${_upstream_ver}"
source=('Meta-Model-API-Terms'
        "muse-${pkgver}-aarch64::${_download}&file=muse-aarch64-linux")
sha256sums=('80a40dd28069cbf4a8527e820a1282e4e3af04d5ed6be50584093684a2e2ea97'
            '393b3b966506ea0d6576ac3e7dc0327873d1c1fb2845561033061a631b708246')

package() {
  install -Dm755 "${srcdir}/muse-${pkgver}-aarch64" "${pkgdir}/usr/lib/${pkgname}/muse"
  install -dm755 "${pkgdir}/usr/bin"
  cat >"${pkgdir}/usr/bin/muse" <<'WRAPPER'
#!/bin/sh
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/muse-code/muse "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/muse"
  install -Dm644 Meta-Model-API-Terms "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE"
}
