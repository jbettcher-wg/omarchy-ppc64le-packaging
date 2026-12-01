# Cursor's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Cursor's terms do not let anyone
# else share the app, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT). sync-omarchy.py sets pkgver, _commit and _sum from it. _commit
# is part of the download link. It is not always the commit the app reports.

pkgname=cursor-bin
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgver=3.32.24
pkgrel=1
_commit=35373c21b6adbc9abeeaff77fdc78e2c008ba8a2
_sum=d5583448e47803e5e085dc2a8d99d88fb88d0ea80c5325ed85590ec0dcede027201e6536c8fd62f8e71cbcd68297adbe4bd5c5653b939d24cd317af467348c0a
pkgdesc='AI-first coding environment (official arm64 build, run by POWERarm)'
arch=('powerpc64le')
url='https://www.cursor.com'
license=('LicenseRef-Cursor_EULA')
depends=('bash' 'hicolor-icon-theme' 'powerarm-desktop-libs' 'which' 'xdg-utils')
# Stripping breaks the signatures on extensions
options=('!strip' '!debug')
source=("https://downloads.cursor.com/production/${_commit}/linux/arm64/deb/arm64/deb/cursor_${pkgver}_arm64.deb")
sha512sums=("$_sum")

package() {
  # Without Debian's AppArmor and sysctl settings
  bsdtar --no-same-owner --exclude './etc' -xf data.tar.xz -C "$pkgdir"
  mv "$pkgdir"/usr/share/zsh/{vendor-completions,site-functions}

  # Updates come from powerarm-app, so turn off Cursor's own updater, as
  # Omarchy does
  sed -i '/^[[:space:]]*"\(backupUpdateUrl\|updateUrl\)":/d' \
    "$pkgdir/usr/share/cursor/resources/app/product.json"

  # The launcher, and the menu entries that start the app itself
  install -d "$pkgdir/usr/bin"
  printf '%s\n' '#!/bin/bash' 'exec powerarm-desktop-run /usr/share/cursor/bin/cursor "$@"' > "$pkgdir/usr/bin/cursor"
  chmod 755 "$pkgdir/usr/bin/cursor"
  # Cursor's new name for the same command. The package's link skips the launcher.
  ln -sfn cursor "$pkgdir/usr/bin/grok-build"
  sed -i 's|^Exec=/usr/share/cursor/cursor|Exec=powerarm-desktop-run /usr/share/cursor/cursor|' \
    "$pkgdir"/usr/share/applications/*.desktop
  chmod 0755 "$pkgdir/usr/share/cursor/chrome-sandbox"
}
