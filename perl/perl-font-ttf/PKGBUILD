# Maintainer:
# Contributor:  Chris Severance aur.severach aATt spamgourmet dott com
# Contributor: Jason St. John <jstjohn .. purdue . edu>
# Contributor: Gerardo Exequiel Pozzi <vmlinuz386@yahoo.com.ar>
# Contributor: Francois Charette <firmicus@gmx.net>

_perlmod='Font-TTF'
pkgname="perl-${_perlmod,,}"
pkgver=1.07
pkgrel=1
pkgdesc="${_perlmod//-/::} - Perl module for TrueType font hacking"
arch=(any)
url="https://search.cpan.org/dist/${_perlmod}"
license=('Artistic-2.0')
depends=(perl-class-tiny perl-clone perl-io-string)
checkdepends=(noto-fonts-cjk otf-ipaexfont)
options=(!emptydirs)
source=("https://www.cpan.org/authors/id/B/BH/BHALLISSY/${_perlmod}-${pkgver}.tar.gz")
sha256sums=('7556b1419cd9586cedb2e415e00efa7349a2f52b50d7a5905c869b12ed3d9d30')

prepare() {
  cd "${_perlmod}-${pkgver}"

  # Use Arch's font paths so the CFF and Unicode variation tests run.
  sed -i 's|/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",.*|/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",|' t/cff.t
  sed -i 's|/usr/share/fonts/opentype/ipaexfont-gothic/ipaexg.ttf",.*|/usr/share/fonts/OTF/ipaexg.ttf",|' t/uvs.t
}

build() {
  cd "${_perlmod}-${pkgver}"

  # Install module in vendor directories.
  PERL_MM_USE_DEFAULT=1 perl 'Makefile.PL' INSTALLDIRS='vendor'
  make
}

check() {
  cd "${_perlmod}-${pkgver}"
  make test
}

package() {
  cd "${_perlmod}-${pkgver}"
  make install DESTDIR="${pkgdir}"
  rm -r "$pkgdir"/usr/lib
}
