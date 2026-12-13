# Maintainer: George Rawlinson <grawlinson@archlinux.org>
# Contributor: Felix Yan <felixonmars@archlinux.org>
# Contributor: Tobias Roettger <toroettg@gmail.com>

pkgname=python-platformdirs
pkgver=4.14.10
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
sha512sums=('65fe37467840c47a7d71f67bbc40abb49b4a074adc55ebb04d79ab754788581953b6282f34736291bffdd97f59e82aa3789358a5c6c4c3fc551ddd03ce6460a4')
b2sums=('c26872b18f6206571a525395325466eea0b2c961e04c2bc848fcea42205a5eb63c15d31e89e88f0115f0d0bb1f66a363b614cd011e05bb493a995a4e15f2e083')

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
