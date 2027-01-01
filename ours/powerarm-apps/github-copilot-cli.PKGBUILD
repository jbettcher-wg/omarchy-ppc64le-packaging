# GitHub Copilot CLI's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. GitHub's licence lets the CLI be
# shared only as part of a larger product, never on its own, so it is not on
# our servers. Adapted from Omarchy's recipe (MIT; a copy is in omarchy/).
# On POWER this package is how Copilot is installed: mise's install of it
# failed on .24 for every release from 1.0.112 to 1.0.124 (empty install
# directories, incomplete-install markers), while this arm64 build runs under
# POWERarm (measured 2026-12-09: 1.0.124 prints its version).
# The completions are written by running the arm64 binary under POWERarm with
# a throwaway HOME; POWERarm then needs the guest root by path, since it finds
# its own settings through HOME.
pkgname=github-copilot-cli
pkgver=1.0.129
pkgrel=1
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgdesc="GitHub Copilot CLI, the Copilot coding agent in your terminal (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://github.com/github/copilot-cli"
license=('LicenseRef-GitHub-Copilot')
depends=('powerarm')
provides=('copilot')
conflicts=('github-copilot' 'github-copilot-cli-legacy')
replaces=('github-copilot')
# The program carries its JavaScript inside; stripping breaks it.
options=('!strip' '!debug')
source=("CHANGELOG-${pkgver}.md::https://raw.githubusercontent.com/github/copilot-cli/v${pkgver}/changelog.md"
        "copilot-linux-arm64-${pkgver}.tgz::https://registry.npmjs.org/@github/copilot-linux-arm64/-/copilot-linux-arm64-${pkgver}.tgz")
sha256sums=('a45c7dd8af24eb9a578bcea46b89feec3db8a01772dbf6a19ea893f63cdcf1e9'
            '1bc81a192e5f7088b878f95cd77d26c937cad449d034f970d8ee8a1ba36eb4a4')

build() {
  local guest=${POWERARM_ROOTFS:-}
  if [[ -z $guest ]]; then
    guest=$(sed -n 's/.*"RootFS"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p' \
      "${XDG_CONFIG_HOME:-$HOME/.config}/powerarm/Config.json" 2>/dev/null)
    guest=${guest:-ArchLinuxARM-vk}
  fi
  [[ $guest == /* ]] || guest=${XDG_DATA_HOME:-$HOME/.local/share}/powerarm/RootFS/$guest
  [[ -d $guest/usr ]] || { echo "POWERarm's arm64 system ($guest) is not set up yet" >&2; return 1; }
  export POWERARM_ROOTFS=$guest HOME="${srcdir}/home" COPILOT_AUTO_UPDATE=false
  mkdir -p "$HOME"
  local shell
  for shell in bash zsh fish; do
    "${srcdir}/package/copilot" completion "$shell" >"completion.${shell}"
  done
}

package() {
  install -Dm755 package/copilot "${pkgdir}/usr/lib/${pkgname}/copilot"
  install -dm755 "${pkgdir}/usr/bin"
  cat >"${pkgdir}/usr/bin/copilot" <<'WRAPPER'
#!/bin/bash
export COPILOT_AUTO_UPDATE=false
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/github-copilot-cli/copilot "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/copilot"
  install -Dm644 completion.bash "${pkgdir}/usr/share/bash-completion/completions/copilot"
  install -Dm644 completion.zsh "${pkgdir}/usr/share/zsh/site-functions/_copilot"
  install -Dm644 completion.fish "${pkgdir}/usr/share/fish/vendor_completions.d/copilot.fish"
  install -Dm644 "CHANGELOG-${pkgver}.md" "${pkgdir}/usr/share/doc/${pkgname}/CHANGELOG.md"
  install -Dm644 -t "${pkgdir}/usr/share/licenses/${pkgname}" \
    package/LICENSE.md package/*.LICENSE.txt
}
