# Maintainer: George Rawlinson <grawlinson@archlinux.org>
# Contributor: Felix Yan <felixonmars@archlinux.org>
# Contributor: Tobias Roettger <toroettg@gmail.com>

pkgname=python-platformdirs
pkgver=4.14.9
pkgrel=1
pkgdesc='A library to determine platform-specific system directories'
arch=(any)
url='https://github.com/tox-dev/platformdirs'
license=(MIT)
depends=(python)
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
  python-appdirs
  python-coverage
)
source=("$pkgname::git+$url#tag=$pkgver")
sha512sums=('b24c1ce0806e04d531abfb49af004b504545b48874484174c67658017979e8010268ced2e53b3c2dca1da90286ce3bfca6bea167058c8e893a0d28c49d09ed48')
b2sums=('8dd04521ec0fb4d518541077e01fc931dfc89867acf39828eb4892e032a77588d55687e36f235e35dc41be7715ee4392e6b6c6dc4f5498cf72b6ecad91bd532e')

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

  local pytest_options=(
    -vv
    --deselect tests/checkers.py
  )
  pytest "${pytest_options[@]}"
}

package() {
  cd "$pkgname"

  python -m installer --destdir="$pkgdir" dist/*.whl

  # license
  install -vDm644 -t "$pkgdir/usr/share/licenses/$pkgname" LICENSE
}
