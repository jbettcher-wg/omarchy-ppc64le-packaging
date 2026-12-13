# Maintainer: Felix Yan <felixonmars@archlinux.org>
# Contributor: AUR Perl <aurperl@juster.info>
# Generator  : CPANPLUS::Dist::Arch 1.15

pkgname=perl-yaml-tiny
pkgver=1.78
pkgrel=1
pkgdesc="Read/Write YAML files with as little code as possible"
arch=('any')
license=('Artistic-1.0-Perl' 'GPL-1.0-or-later')
options=('!emptydirs')
depends=('perl')
checkdepends=('perl-pod-coverage')
url='https://search.cpan.org/dist/YAML-Tiny'
source=("https://search.cpan.org/CPAN/authors/id/E/ET/ETHER/YAML-Tiny-$pkgver.tar.gz")
sha512sums=('3afef6528e66fbdea6e4f8d68ff647a5f431864272a1cea6f8863baec1def4b6e8e613b0a7e8e19088766af6eeee4360c905008b9db4f942e5be09db382e91b6')

build() {
  cd "${srcdir}/YAML-Tiny-${pkgver}"

  PERL_MM_USE_DEFAULT=1 perl Makefile.PL INSTALLDIRS=vendor
}

check() {
  cd "${srcdir}/YAML-Tiny-${pkgver}"
  make test
}

package() {
  cd "${srcdir}/YAML-Tiny-${pkgver}"
  make install DESTDIR="${pkgdir}"
}

# vim:set ts=2 sw=2 et:
