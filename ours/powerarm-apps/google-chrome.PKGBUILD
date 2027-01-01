# Google Chrome's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Google's terms do not let anyone
# else share the app, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT). sync-omarchy.py sets pkgver and _sum from it.

pkgname=google-chrome
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgver=159.0.8154.112
pkgrel=1
_sum=f1be0a5b4284734cee7552997b852ba8e74b25670a16f8eaa0cc15a43c5cf3226f0887f772196147d0663106c1e1a8f819f9beeff638a6746eaef7cf392ae302
pkgdesc='Google Chrome, stable channel (official arm64 build, run by POWERarm)'
arch=('powerpc64le')
url='https://www.google.com/chrome'
license=('custom:chrome')
depends=('bash' 'powerarm-desktop-libs' 'ttf-liberation' 'xdg-utils')
optdepends=('pipewire: WebRTC desktop sharing under Wayland'
            'gnome-keyring: for storing passwords in GNOME keyring')
options=('!emptydirs' '!strip' '!debug')
source=("https://dl.google.com/linux/chrome/deb/pool/main/g/google-chrome-stable/google-chrome-stable_${pkgver}-1_arm64.deb"
        'google-chrome-stable.sh'
        'eula_text.html')
sha512sums=("$_sum"
            'fc9e933d9ad3b70206bc26446133979fc654fd92c6594d00d5e984dcfb95b8b43df870513ea5491a9ac0e89c3bed119ffdefe8b421914e563a11a5a1712690c5'
            'a225555c06b7c32f9f2657004558e3f996c981481dbb0d3cd79b1d59fa3f05d591af88399422d3ab29d9446c103e98d567aeafe061d9550817ab6e7eb0498396')

package() {
  bsdtar --no-same-owner -xf data.tar.xz -C "$pkgdir"

  # Chrome's menu entries already start this. The package's link skips the
  # user's flags file.
  rm "$pkgdir/usr/bin/google-chrome-stable"
  install -Dm755 google-chrome-stable.sh "$pkgdir/usr/bin/google-chrome-stable"

  local i
  for i in 16 24 32 48 64 128 256; do
    install -Dm644 "$pkgdir/opt/google/chrome/product_logo_$i.png" \
      "$pkgdir/usr/share/icons/hicolor/${i}x$i/apps/google-chrome.png"
  done

  install -Dm644 eula_text.html "$pkgdir/usr/share/licenses/$pkgname/eula_text.html"
  install -Dm644 "$pkgdir/opt/google/chrome/WidevineCdm/LICENSE" \
    "$pkgdir/usr/share/licenses/$pkgname/WidevineCdm-LICENSE.txt"

  sed -i \
    -e '/Exec=/i\StartupWMClass=Google-chrome' \
    -e 's/x-scheme-handler\/ftp;\?//g' \
    "$pkgdir/usr/share/applications/google-chrome.desktop"

  # Debian's daily job, which adds Google's apt repository, and spare logos
  rm -r "$pkgdir/etc/cron.daily" "$pkgdir/opt/google/chrome/cron"
  rm "$pkgdir"/opt/google/chrome/product_logo_*.png
  # Unused with --no-sandbox, and nothing under POWERarm should run as root
  chmod u-s "$pkgdir/opt/google/chrome/chrome-sandbox"
}
