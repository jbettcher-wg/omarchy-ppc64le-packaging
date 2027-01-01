# The ChatGPT desktop app's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. OpenAI's terms do not let anyone
# else share the app, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT). sync-omarchy.py sets pkgver and _sum from it.

pkgname=openai-codex-desktop
epoch=1   # keeps yay from replacing this with an AUR package of the same name
pkgver=26.1218.102019
pkgrel=1
_sum=d4ff99652f15abe1568dbf296e83f65ed5098fdb70950005725a44de2df73965
pkgdesc='ChatGPT desktop app with Codex (official arm64 build, run by POWERarm)'
arch=('powerpc64le')
url='https://chatgpt.com/codex/'
license=('custom')
depends=('bash' 'powerarm-desktop-libs' 'xdg-utils')
optdepends=('git: version control integration')
provides=('chatgpt')
conflicts=('chatgpt')
options=('!strip' '!debug')
source=("https://persistent.oaistatic.com/codex-app-prod/linux/deb/pool/main/c/chatgpt/chatgpt_${pkgver}_arm64.deb"
        'chatgpt-launcher.sh')
sha256sums=("$_sum"
            '928784eafbf480af570d8009876867cbd54775a43de5b63c8df5774084dd78a2')

package() {
  bsdtar --no-same-owner -xf data.tar.xz -C "$pkgdir"

  rm "$pkgdir/usr/bin/chatgpt"
  install -Dm755 chatgpt-launcher.sh "$pkgdir/usr/bin/chatgpt"
  ln -s chatgpt "$pkgdir/usr/bin/codex-desktop"

  install -Dm644 "$pkgdir/usr/share/doc/chatgpt/copyright" \
    "$pkgdir/usr/share/licenses/$pkgname/copyright"
  rm -rf "$pkgdir/usr/share/doc" "$pkgdir/usr/share/lintian"
  find "$pkgdir" -name chrome-sandbox -exec chmod u-s {} +
}
