# Maintainer: George Rawlinson <grawlinson@archlinux.org>

pkgname=python-versioneer
pkgver=0.30
pkgrel=1
pkgdesc='A tool for managing a recorded version number in setuptools-based python projects'
arch=(any)
url='https://github.com/python-versioneer/python-versioneer'
license=(Unlicense)
depends=(python python-setuptools)
makedepends=(
  git
  python-build
  python-installer
  python-wheel
)
source=("$pkgname::git+$url#tag=$pkgver")
sha512sums=('5c1b75aacdf718ff3ed8d716f56467a3a1527c54017314ceec2c1557f06f59ae75597f0f07932a1df2d3b722fa87024a98c1748abe7f0da74b87fd38cc6cd33f')
b2sums=('3b360f3250fc2401860e90c000535120136d0568d4d06d816d18380917f1c5381b41c37a45d7a112acd89333a499444de11cd514331935a76ccb26efbf6039fd')

build() {
  cd "$pkgname"

  python -m build --wheel --no-isolation
}

check() {
  cd "$pkgname"

  # temporary install
  python -m installer --destdir="$(pwd)/tmp" dist/*.whl
  local site_packages=$(python -c "import site; print(site.getsitepackages()[0])")
  export PYTHONPATH="$(pwd)/tmp/$site_packages"

  python -m unittest discover test
}

package() {
  cd "$pkgname"

  python -m installer --destdir="$pkgdir" dist/*.whl

  # license
  install -vDm644 -t "$pkgdir/usr/share/licenses/$pkgname" LICENSE
}
