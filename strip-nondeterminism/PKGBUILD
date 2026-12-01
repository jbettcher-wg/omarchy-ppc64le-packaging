# Maintainer: Levente Polyak <anthraxx[at]archlinux[dot]org>
# Maintainer: Robin Candau <antiz@archlinux.org>

pkgname=strip-nondeterminism
pkgver=1.16.0
pkgrel=1
pkgdesc="Tool for stripping bits of non-deterministic information from files"
url="https://salsa.debian.org/reproducible-builds/strip-nondeterminism"
arch=('any')
license=('GPL-3.0-or-later')
depends=('perl' 'perl-archive-zip' 'perl-archive-cpio' 'perl-sub-override')
makedepends=('git')
options=('!emptydirs')
source=("${url}/-/archive/${pkgver}/${pkgname}-${pkgver}.tar.bz2"
        "https://salsa.debian.org/reproducible-builds/reproducible-lfs/raw/master/releases/${pkgname}/${pkgname}-${pkgver}.tar.bz2.asc")
sha256sums=('b8eac8930701cc7a975ac69e6d74ffe58d6521ee58a2f8789299c236476fc20d'
            'SKIP')
b2sums=('e8b1aa108ee3b9e807e724c2c8b75330b6c19db31fb595aba4a67033b65407e0497838710ebb77234c11dbe6395b00795805bfbfb9407874fa72085c50f5aeeb'
        'SKIP')
validpgpkeys=('C2FE4BD271C139B86C533E461E953E27D4311E58'  # Chris Lamb <lamby@debian.org>
              'EF5D84C1838F2EB6D8968C0410378EFC2080080C'  # Andrew Ayer <agwa@andrewayer.name>
              '2F5DAF3FC1F793D94F3D900CA721DA055374AA4F'  # Reiner Herrmann <reiner@reiner-h.de>
              'B8BF54137B09D35CF026FE9D091AB856069AAA1C'  # Holger Levsen <holger@layer-acht.org>
              '66AE2B4AFCCF3F52DA184D184B043FCDB9444540') # Mattia Rizzolo <mattia@debian.org>

prepare() {
	cd "${pkgname}-${pkgver}"
	sed -r 's|bin/dh_strip_nondeterminism ||g' -i Makefile.PL
}

build() {
	cd "${pkgname}-${pkgver}"
	PERL_MM_USE_DEFAULT=1 perl Makefile.PL INSTALLDIRS=vendor
	make
}

check() {
	cd "${pkgname}-${pkgver}"
	make test
}

package() {
	cd "${pkgname}-${pkgver}"
	make DESTDIR="${pkgdir}" install
	install -Dm 644 README "${pkgdir}/usr/share/doc/${pkgname}/README"
	# Don't install the internal handler documentation generated from pod documents
	# https://salsa.debian.org/reproducible-builds/strip-nondeterminism/-/commit/b9b84287c654bd14d6489282475868977dec50c6
	rm -r "${pkgdir}/usr/share/man/man3"
}
