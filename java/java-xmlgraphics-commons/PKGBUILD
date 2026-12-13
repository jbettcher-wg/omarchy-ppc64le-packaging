# Maintainer: Filipe Laíns (FFY00) <lains@archlinux.org>
# Contributor: Lukas Fleischer <lfleischer@archlinux.org>
# Contributor: Stefan Husmann <stefan-husmann@t-online.de>
# Contributor: Simon Lipp <sloonz+aur@gmail.com>

pkgname=java-xmlgraphics-commons
pkgver=2.12
pkgrel=1
pkgdesc='Common components between FOP and Batik'
arch=('any')
url='https://xmlgraphics.apache.org/commons/'
license=('Apache')
depends=('java-runtime>=9')
source=("https://www.apache.org/dist/xmlgraphics/commons/binaries/xmlgraphics-commons-$pkgver-bin.tar.gz"{,.asc})
sha512sums=('c032ca207ea8a00a2ca92236e6b0d5576143b1e25cc189d40dd9bbe93a320df85286e0898a7e84ed4af75be9b37b3c2874b46ae82f0c36d58791aaf0df4216d7'
            'SKIP')
validpgpkeys=('5C9A30FF22B2C02F30261C305B93F1DF7CDB6DEA') # Simon Steiner

package() {
  install -Dm 644 "$srcdir"/xmlgraphics-commons-$pkgver/build/xmlgraphics-commons-$pkgver.jar "$pkgdir"/usr/share/java/xmlgraphics-commons/xmlgraphics-commons.jar
}
