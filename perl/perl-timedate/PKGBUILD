# Maintainer: Felix Yan <felixonmars@gmail.com>
# Contributor: Kevin Piche <kevin@archlinux.org>
# Contributor: Manolis Tzanidakis

pkgname=perl-timedate
pkgver=2.36
pkgrel=1
pkgdesc="Date formating subroutines"
arch=('any')
license=('GPL-1.0-or-later' 'Artistic-1.0-Perl')
url="https://search.cpan.org/dist/TimeDate/"
depends=('perl')
replaces=('timedate')
provides=('timedate')
options=('!emptydirs')
source=("https://cpan.metacpan.org/authors/id/A/AT/ATOOMIC/TimeDate-$pkgver.tar.gz")
sha512sums=('083d616ee3cd45e6276f81076361817f23c4b4b9e6839010d01674adc9c018d18851044c8953258d9e713201fc58a833f96146b0dd5006d8c8fe1932e0ad71e0')

build() {
  cd TimeDate-$pkgver
  perl Makefile.PL INSTALLDIRS=vendor
  make
}

check() {
  cd TimeDate-$pkgver
  make test
}

package() {
  cd TimeDate-$pkgver
  make install DESTDIR="$pkgdir"
}
