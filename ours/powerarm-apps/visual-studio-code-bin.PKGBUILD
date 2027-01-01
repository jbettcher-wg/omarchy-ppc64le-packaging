# VS Code's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Microsoft's licence does not let
# anyone else share the app, so it is never on our servers. Adapted from
# Omarchy's recipe (MIT). sync-omarchy.py sets pkgver and _sum from it.

pkgname=visual-studio-code-bin
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgver=1.151.1
pkgrel=1
_sum=16d0eb1e2c41cb04c049dfb140017bc4123321b2408388ef57f3ef1f384945ee
pkgdesc='Visual Studio Code (official arm64 build, run by POWERarm)'
arch=('powerpc64le')
url='https://code.visualstudio.com/'
license=('LicenseRef-VSCode')
provides=('code' 'vscode')
conflicts=('code')
depends=('bash' 'gnupg' 'lsof' 'powerarm-desktop-libs' 'shared-mime-info' 'xdg-utils')
optdepends=('org.freedesktop.secrets: Needed for settings sync')
# Stripping breaks the signatures on extensions
options=('!strip' '!debug')
source=("code_${pkgver}_arm64.deb::https://update.code.visualstudio.com/${pkgver}/linux-deb-arm64/stable"
        'visual-studio-code-bin.sh')
sha256sums=("$_sum"
            '489ffbdeae8f654602779d8ee14efbd1292e228926b462147040ace193e6f129')

package() {
  bsdtar --no-same-owner -xf data.tar.xz -C "$pkgdir"
  chmod -R go-w "$pkgdir"

  # The launcher, and the menu entries that start it
  install -Dm755 visual-studio-code-bin.sh "$pkgdir/usr/bin/code"
  sed -i 's/^\(Exec=\)[^ ]*/\1code/' "$pkgdir"/usr/share/applications/*.desktop

  install -d "$pkgdir/usr/share/licenses/$pkgname"
  ln -s /usr/share/code/resources/app/LICENSE.rtf "$pkgdir/usr/share/licenses/$pkgname/LICENSE.rtf"
  chmod u-s "$pkgdir/usr/share/code/chrome-sandbox"
}
