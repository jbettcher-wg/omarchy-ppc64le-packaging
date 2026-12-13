# Maintainer: Jelle van der Waa <jelle@archlinux.org>
# Maintainer: Carl Smedstad <carsme@archlinux.org>
# Contributor: Sergej Pupykin <pupykin.s+arch@gmail.com>
# Contributor: Mathijs Kadijk <maccain13@gmail.com>

pkgname=python-dnspython
pkgver=2.9.2
pkgrel=1
epoch=1
pkgdesc="A DNS toolkit for Python"
arch=('any')
url="http://www.dnspython.org"
license=('ISC')
depends=('python')
makedepends=(
  'python-build'
  'python-uv-build'
  'python-installer'
  'python-wheel'
)
checkdepends=(
  'python-cryptography'
  'python-idna'
  'python-pytest'
  'python-trio'
)
optdepends=(
  'python-cryptography: DNSSEC support'
  'python-httpx2: DoH support'
  'python-aioquic: DNS-over-QUIC support'
  'python-idna: support for updated IDNA 2008'
  'python-curio: async support'
  'python-trio: async support'
  'python-sniffio: async support'
)
source=("https://github.com/rthalley/dnspython/archive/v$pkgver/dnspython-$pkgver.tar.gz")
sha256sums=('6b187bdd3e4838ea0920a7c6580040f707004cdb94a500c76bfaa471bd91b78f')

build() {
  cd ${pkgname#python-}-$pkgver
  python -m build --wheel --no-isolation
}

check() {
  cd ${pkgname#python-}-$pkgver

  # Disable tests which depends on external DNS servers
  local pytest_options=(
    --deselect tests/test_async.py::AsyncTests::testQueryUDPFallback
    --deselect tests/test_async.py::TrioAsyncTests::testQueryUDPFallback
    --deselect tests/test_query.py::QueryTests::testQueryUDPFallback
    --deselect tests/test_query.py::QueryTests::testQueryUDPFallbackWithSocket
  )

  pytest "${pytest_options[@]}"
}

package() {
  cd ${pkgname#python-}-${pkgver}
  python -m installer --destdir="$pkgdir" dist/*.whl
  install -vDm644 LICENSE -t "$pkgdir/usr/share/licenses/$pkgname"
}
