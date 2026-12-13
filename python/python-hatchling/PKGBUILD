# Maintainer: Santiago Torres-Arias <santiago @ usualplace>
# Maintainer: Carl Smedstad <carsme@archlinux.org>
# Contributor: Kaizhao Zhang <zhangkaizhao@gmail.com>

pkgname=python-hatchling
pkgver=1.33.0
pkgrel=1
pkgdesc="Extensible, standards compliant build backend used by Hatch"
arch=('any')
url="https://github.com/pypa/hatch/tree/master/backend"
license=('MIT')
groups=(python-build-backend)
depends=(
  'python'
  'python-editables'
  'python-packaging'
  'python-pathspec'
  'python-pluggy'
  'python-tomlkit'
  'python-trove-classifiers'
)
makedepends=(
  'python-build'
  'python-installer'
)
checkdepends=(
  'libxcrypt-compat'
  'python-click'
  'python-filelock'
  'python-hatch-vcs'
  'python-pytest'
  'python-rich'
  'python-tomli-w'
  'python-uv'
)
source=("https://github.com/pypa/hatch/archive/hatchling-v$pkgver.tar.gz")
b2sums=('51390772535a9d9fbefd2a1907589c5ddde8984655c4bf315e9a3f10ba5536aaf6226f8ae8daa30ed2fcbc59242cc248308903d981f8aead8eb17f62dca99107')

build() {
  cd hatch-hatchling-v$pkgver
  python -m build --wheel --no-isolation backend
}

check() {
  cd hatch-hatchling-v$pkgver
  python -m venv --system-site-packages test-env
  test-env/bin/python -m installer backend/dist/*.whl

  # The tests for hatchling depend on hatch - build and install it to the test
  # environment.
  test-env/bin/python -m build --wheel --no-isolation --skip-dependency-check
  test-env/bin/python -m installer dist/*.whl

  SOURCE_DATE_EPOCH=1580601600 test-env/bin/python -m pytest tests/backend
}

package() {
  cd hatch-hatchling-v$pkgver
  python -m installer --destdir="$pkgdir" backend/dist/*.whl
  install -vDm644 -t "$pkgdir/usr/share/doc/$pkgname" backend/README.md
  install -vDm644 -t "$pkgdir/usr/share/licenses/$pkgname" backend/LICENSE.txt
}
