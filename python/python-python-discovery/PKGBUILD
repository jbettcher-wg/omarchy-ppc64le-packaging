# Maintainer: George Rawlinson <grawlinson@archlinux.org>

pkgname=python-python-discovery
pkgver=1.9.12
pkgrel=1
pkgdesc='Python interpreter discovery'
arch=(any)
url='https://python-discovery.readthedocs.io'
license=(MIT)
depends=(
  python
  python-filelock
)
makedepends=(
  git
  python-build
  python-installer
  python-hatchling
  python-hatch-vcs
  python-hatch-fancy-pypi-readme
  python-python-sbom
)
checkdepends=(
  python-pytest
  python-pytest-mock
  python-setuptools
)
source=(
  "$pkgname::git+https://github.com/tox-dev/python-discovery#tag=$pkgver"
  no-vermin.patch
)
sha512sums=('d931406f02c0f43a2ddf14345600f80a4073d1666b9235ccd820eac1ac3b1547c85f4b1f2fd63681844c2793047dfd2357422423969d029bfb275bc90e3615eb'
            '068c7ae0cd754733fbfa2dc79c418bd53e8260e029e59d399ad5751466efa091aee81c74bb6802fc39574f49c65002bd9dca8b30f825e23fb47479043d386152')
b2sums=('dae7e048ceb71b63968ad3d1a337c84dc82b69079b20238115f450a7507c56d074ef01650a903f40fc5b5492579f461485852ee0ed8cfa9b61b314d084960106'
        '629feb031a435c2e80047ba3c42cdec099f2b446810d4bab99867a0b017828730b78bdc4341eb70407cbbf30aaa7d1cabb6dbbbb399b9488827c7b1904ae2573')

prepare() {
  cd "$pkgname"

  # we don't want to detect old python versions
  patch -p1 -i "$srcdir/no-vermin.patch"
}

build() {
  cd "$pkgname"

  SETUPTOOLS_SCM_PRETEND_VERSION="$pkgver" python -m build --wheel --no-isolation
}

check() {
  cd "$pkgname"

  # temporary install
  python -m installer --destdir="$(pwd)/tmp" dist/*.whl
  local site_packages=$(python -c "import site; print(site.getsitepackages()[0])")
  export PYTHONPATH="$(pwd)/tmp/$site_packages"

  pytest -v
}

package() {
  cd "$pkgname"

  python -m installer --destdir="$pkgdir" dist/*.whl

  # license
  install -vDm644 -t "$pkgdir/usr/share/licenses/$pkgname" LICENSE
}
