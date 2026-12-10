# Google Antigravity CLI's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Google's Antigravity terms grant no
# right to share it, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT; a copy is in omarchy/). On POWER, mise stays the manager for
# agent CLIs (agy runs from mise's arm64 install on .24); this is the system
# package for anyone who asks for antigravity-cli by name.
# Omarchy installs the binary as /usr/bin/agy itself. Here it sits in
# /usr/lib/antigravity-cli behind a wrapper that adds POWERARM_HOSTSHELL; that
# directory is not writable either, which is what keeps agy's self-update off.
pkgname=antigravity-cli
pkgver=1.5.27
pkgrel=1
epoch=1   # keeps yay from replacing this with an AUR package of the same name
pkgdesc="Google Antigravity CLI (agy), a terminal coding agent (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://github.com/google-antigravity/antigravity-cli"
license=('LicenseRef-Google-Antigravity')
depends=('powerarm')
options=('!strip' '!debug')
_dl="https://github.com/google-antigravity/antigravity-cli/releases/download/${pkgver}"
source=('antigravity-cli-TERMS'
        "agy-${pkgver}-aarch64.tar.gz::${_dl}/agy_cli_linux_arm64.tar.gz")
sha256sums=('e13239673ed0adf44fe2eeab19e3e33ebca2d8fa4851ee548f018c3d47f646f1'
            'bd48b7c4d813475221540ed0dc6e1b7bdc5403f7a7542dab0a7f420bd44ae54d')
noextract=("agy-${pkgver}-aarch64.tar.gz")

package() {
  install -d "${pkgdir}/usr/lib/${pkgname}" "${pkgdir}/usr/bin"
  bsdtar --no-same-owner -xOf "${srcdir}/agy-${pkgver}-aarch64.tar.gz" antigravity >"${pkgdir}/usr/lib/${pkgname}/agy"
  chmod 755 "${pkgdir}/usr/lib/${pkgname}/agy"
  cat >"${pkgdir}/usr/bin/agy" <<'WRAPPER'
#!/bin/sh
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/antigravity-cli/agy "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/agy"
  install -Dm644 antigravity-cli-TERMS "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE"
}
