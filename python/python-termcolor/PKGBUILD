# Maintainer: Sergej Pupykin <pupykin.s+arch@gmail.com>
# Maintainer: Tim Hatch <tim@timhatch.com>

pkgname=python-termcolor
pkgver=3.4.0
pkgrel=1
pkgdesc="ANSI Color formatting for output in terminal"
arch=('any')
license=('MIT')
url="https://github.com/termcolor/termcolor"
depends=('python')
makedepends=('git' 'python-build' 'python-installer' 'python-hatch-vcs')
checkdepends=('python-pytest' 'python-pytest-benchmark' 'python-coverage')
source=("git+https://github.com/termcolor/termcolor.git#tag=$pkgver")
sha256sums=('de1deee185f28fbcd0e44ea28b9696686a52e0ea8a3991fab1ab85e693d822fb')

build() {
  cd termcolor
  python -m build --no-isolation --wheel
}

check() {
  cd termcolor
  PYTHONPATH="$PWD/src" pytest
}

package() {
  cd termcolor
  python -m installer --destdir="$pkgdir" dist/*.whl
  install -Dm644 COPYING.txt -t "$pkgdir"/usr/share/licenses/$pkgname/
}
