# Cursor's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Cursor's terms do not let anyone
# else share the app, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT). sync-omarchy.py sets pkgver, _commit and _sum from it. _commit
# is part of the download link. It is not always the commit the app reports.

pkgname=cursor-bin
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgver=3.37.9
pkgrel=1
_commit=7dd8d6c50e5b31703f6680c0f888041fe403ee92
_sum=38921e9979cfff431d8de980875531f587320e66147262b00cd0b41e3339840ad4dcba248e9e8a01f75407218ff2a8d5e9ab751716e6d9b1ff159a9956453d45
pkgdesc='Grok Build, the AI code editor formerly called Cursor (official arm64 build, run by POWERarm)'
arch=('powerpc64le')
url='https://grok.com/product/build'
license=('LicenseRef-Cursor_EULA')
depends=('bash' 'hicolor-icon-theme' 'powerarm-desktop-libs' 'which' 'xdg-utils')
# Stripping breaks the signatures on extensions
options=('!strip' '!debug')
source=("https://downloads.cursor.com/production/${_commit}/linux/arm64/deb/arm64/deb/cursor_${pkgver}_arm64.deb"
        'cursor.sh')
sha512sums=("$_sum"
            'e3a932b668365afbd95df09b6c2ec4f62a7f77925586c01e86a1b79c8442f53caa85bc98adfae0745726c5c8053a60f24083a11900411227ca1a95fbee191159')

package() {
  # Without Debian's AppArmor and sysctl settings
  bsdtar --no-same-owner --exclude './etc' -xf data.tar.xz -C "$pkgdir"
  mv "$pkgdir"/usr/share/zsh/{vendor-completions,site-functions}

  # Updates come from powerarm-app, so turn off Cursor's own updater, as
  # Omarchy does
  sed -i '/^[[:space:]]*"\(backupUpdateUrl\|updateUrl\)":/d' \
    "$pkgdir/usr/share/cursor/resources/app/product.json"

  # The launcher, and the menu entries that start the app itself
  install -Dm755 cursor.sh "$pkgdir/usr/bin/cursor"
  # Cursor's new name for the same command. The package's link skips the launcher.
  ln -sfn cursor "$pkgdir/usr/bin/grok-build"
  sed -i -E 's|^Exec=/usr/share/cursor/[^ ]+|Exec=/usr/bin/cursor|' \
    "$pkgdir"/usr/share/applications/cursor*.desktop
  if grep -q '^Exec=/usr/share/cursor/' "$pkgdir"/usr/share/applications/cursor*.desktop; then
    echo "a menu entry still starts Cursor without /usr/bin/cursor" >&2
    false
  fi
  chmod 0755 "$pkgdir/usr/share/cursor/chrome-sandbox"
}
