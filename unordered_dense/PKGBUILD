# Maintainer: Lukas Fleischer <lfleischer@archlinux.org>
# Contributor: Fabio 'Lolix' Loli <fabio.loli@disroot.org> -> https://github.com/FabioLolix

pkgname=unordered_dense
pkgver=5.4.0
pkgrel=1
pkgdesc="A fast and densely stored hashmap and hashset"
arch=(any)
url="https://github.com/martinus/unordered_dense"
license=(MIT)
makedepends=(cmake git)
source=("git+https://github.com/martinus/unordered_dense.git#tag=v${pkgver}")
sha256sums=('2d6fc29409292e555420afcadb127ba4101f7cc35d24725b4281554c58994203')

build() {
	cmake \
		-B build \
		-S unordered_dense \
		-W no-author \
		-D CMAKE_BUILD_TYPE=None \
		-D CMAKE_INSTALL_PREFIX=/usr
	cmake --build build
}

package() {
	DESTDIR="${pkgdir}" cmake --install build
	install -Dm644 unordered_dense/LICENSE -t "${pkgdir}/usr/share/licenses/${pkgname}/"
}
