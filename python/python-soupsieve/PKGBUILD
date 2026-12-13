# Maintainer: George Rawlinson <grawlinson@archlinux.org>
# Contributor: Felix Yan <felixonmars@archlinux.org>

pkgname=python-soupsieve
pkgver=4.1.5
pkgrel=1
pkgdesc='A CSS4 selector implementation for Beautiful Soup'
arch=(any)
url='https://github.com/facelessuser/soupsieve'
license=(MIT)
depends=(python python-beautifulsoup4)
makedepends=(
  git
  python-build
  python-installer
  python-hatchling
)
checkdepends=(
  python-pytest
  python-html5lib
  python-lxml
)
source=("$pkgname::git+$url#tag=$pkgver")
sha512sums=('0425d67163e4cb19b398524685f76c737bb4fa6d0cab5739a9c7ca5be4da6b6ea5756b8bc1219cc4b8f7f66069ecce05acad6af75de89dcf6f00d6215f5fe7e8')
b2sums=('5519520e10a129ccb03e8aa837e47c7b290b1c98e6d36a680e9648277205557fa154d55d4dd9f37f96f22881680f8ccb60bdd9863229552e3974f00a186bd1ae')

build() {
  cd "$pkgname"

  python -m build --wheel --no-isolation
}

check() {
  cd "$pkgname"

  local pytest_options=(
    -vv
    # https://gitlab.gnome.org/GNOME/libxml2/-/issues/312
    --deselect tests/test_extra/test_soup_contains.py::TestSoupContains::test_contains_cdata_html
    --deselect tests/test_extra/test_soup_contains_own.py::TestSoupContainsOwn::test_contains_own_cdata_html
  )
  pytest "${pytest_options[@]}"
}

package() {
  cd "$pkgname"

  python -m installer --destdir="$pkgdir" dist/*.whl

  # license
  install -vDm644 -t "$pkgdir/usr/share/licenses/$pkgname" LICENSE.md
}
