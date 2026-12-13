# Cursor's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Cursor's terms do not let anyone
# else share the app, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT). sync-omarchy.py sets pkgver, _commit and _sum from it. _commit
# is part of the download link. It is not always the commit the app reports.

pkgname=cursor-bin
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgver=3.34.14
pkgrel=1
_commit=7150af14776f93fecc5aa6e07b0ad37930f6e921
_sum=8134c1b40fbec9e56ce65c55f6c33c7e76ea8f41abe289c7b3a1368ae5974e05a6082b4f6851ad727e8f7e6f1a3deed0c1f9b45d6eb59feee61bb76895abfd81
pkgdesc='Grok Build, the AI code editor formerly called Cursor (official arm64 build, run by POWERarm)'
arch=('powerpc64le')
url='https://grok.com/product/build'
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
  # 3.33 renamed the program to grokbuild (cursor a link to it); 3.34 renamed
  # it back to cursor. Both names stay matched.
  sed -i 's#^Exec=/usr/share/cursor/\(cursor\|grokbuild\) #Exec=powerarm-desktop-run /usr/share/cursor/\1 #' \
    "$pkgdir"/usr/share/applications/*.desktop
  if grep -q '^Exec=/' "$pkgdir"/usr/share/applications/*.desktop; then
    echo "a menu entry still starts Cursor without powerarm-desktop-run" >&2
    false
  fi
  chmod 0755 "$pkgdir/usr/share/cursor/chrome-sandbox"
}
