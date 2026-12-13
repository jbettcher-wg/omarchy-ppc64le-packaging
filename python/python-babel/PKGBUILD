# Maintainer: Morten Linderud <foxboron@archlinux.no>
# Maintainer: Sergej Pupykin <pupykin.s+arch@gmail.com>
# Contributor : Giedrius Slavinskas <giedrius25@gmail.com>

pkgname=python-babel
pkgver=2.19.0
# See the number here
# https://github.com/python-babel/babel/blob/master/scripts/download_import_cldr.py#L13
_core=46
pkgrel=1
pkgdesc="A collection of tools for internationalizing Python applications"
url="http://babel.pocoo.org/"
license=("BSD-3-Clause")
arch=('any')
depends=('python' 'python-pytz')
makedepends=('python-build' 'python-installer' 'python-setuptools' 'python-wheel' 'python-hatchling')
checkdepends=('python-pytest' 'python-freezegun')
noextract=("cldr-core-$_core.zip")
source=("$pkgname-$pkgver.tar.gz::https://github.com/python-babel/babel/archive/v$pkgver.tar.gz"
        "babel-hatchling-version.patch::https://github.com/python-babel/babel/commit/b778b94e19ddda2d63717855e368ccf3127c6b5d.patch"
        "cldr-core-$_core.zip::http://unicode.org/Public/cldr/$_core/core.zip"
        "cldr-common-$_core.0.zip::http://unicode.org/Public/cldr/$_core/cldr-common-$_core.0.zip")
sha256sums=('68f863ec6d7335f6df133f4aa94e0fd284489224c1b5f600d64fde403079c2df'
            'c70122a5f16d97a7eddea021c537e6f1d9d4e03617ca82a19baf6b076b17e3c7'
            'fbce9c2275862ad26668fb34783fe6c339f3d92ddfeb5a10a1775fb58181a15d'
            'fbce9c2275862ad26668fb34783fe6c339f3d92ddfeb5a10a1775fb58181a15d')

prepare() {
  cp "$srcdir"/cldr-core-$_core.zip babel-$pkgver/cldr/cldr-core-$_core.zip
  cp "$srcdir"/cldr-common-$_core.0.zip babel-$pkgver/cldr/cldr-common-$_core.0.zip

  cd babel-$pkgver
  patch -Np1 -i ../babel-hatchling-version.patch
}

build(){
  cd "babel-$pkgver"
  make import-cldr
  python -m build --wheel --no-isolation
}

check(){
  cd "babel-$pkgver"
  # the tests fail if running in the wrong timezone:
  # https://github.com/python-babel/babel/issues/757
  TZ=UTC pytest -k 'not test_setuptools_commands'
}

package_python-babel() {
  cd "babel-$pkgver"
  python -m installer --destdir="$pkgdir" dist/*.whl
  install -D -m0644 LICENSE "$pkgdir"/usr/share/licenses/$pkgname/LICENSE
}
