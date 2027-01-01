# Claude Code's arm64 build for ppc64le, run by POWERarm.
#
# powerarm-app builds this on each machine. Anthropic's terms grant no right to
# share Claude Code, so it is never on our servers. Adapted from Omarchy's
# recipe (MIT; a copy is in omarchy/). On POWER, mise stays the manager for
# agent CLIs and keeps them current; this is the system package for anyone who
# asks for claude-code by name. Omarchy checks the binary against a signed
# manifest; makepkg here has no copy of Anthropic's key, so the manifest and
# the binary are pinned by the checksums Omarchy's recipe verified.
# The wrapper adds POWERARM_HOSTSHELL, so Claude's tool shells run natively.
pkgname=claude-code
pkgver=2.1.358
pkgrel=1
epoch=1   # keeps yay from replacing this with the AUR package of the same name
pkgdesc="Claude Code, Anthropic's agentic coding tool for the terminal (official arm64 build, run by POWERarm)"
arch=('powerpc64le')
url="https://code.claude.com"
license=('LicenseRef-claude-code')
depends=('powerarm')
makedepends=('jq')
optdepends=(
  'git: allow Claude to use git'
  'github-cli: interact with GitHub'
  'ripgrep: enhanced file search'
  'tmux: agent team split panes'
)
# The binary is a Bun executable with its JavaScript appended; stripping breaks it.
options=('!strip' '!debug')
source=("claude-${pkgver}-manifest.json::https://downloads.claude.ai/claude-code-releases/${pkgver}/manifest.json"
        'claude-code-LICENSE.md'
        "claude-${pkgver}-aarch64::https://downloads.claude.ai/claude-code-releases/${pkgver}/linux-arm64/claude")
sha256sums=('05d3a082f9809e15ddc41015cc9773fb38b2b7ef224a58c9a81a1413e235df95'
            '728158fd1037143fad6907e8fa34804177e598b7326519503fe83cafdef849e6'
            '8e28298e689f84b8fbe66f09ecf9acade601a50383a2bf4631bb33dd1c21c401')

prepare() {
  local expected
  expected=$(jq -er '.platforms["linux-arm64"].checksum' "claude-${pkgver}-manifest.json")
  echo "${expected}  claude-${pkgver}-aarch64" | sha256sum -c -
}

package() {
  install -Dm755 "claude-${pkgver}-aarch64" "${pkgdir}/usr/lib/claude-code/claude"
  install -Dm644 claude-code-LICENSE.md "${pkgdir}/usr/share/licenses/${pkgname}/LICENSE.md"

  # As Omarchy's: pacman updates this install, so every update path is off.
  install -dm755 "${pkgdir}/usr/bin"
  cat >"${pkgdir}/usr/bin/claude" <<'WRAPPER'
#!/bin/bash
export DISABLE_UPDATES=1
export DISABLE_INSTALLATION_CHECKS=1
export POWERARM_HOSTSHELL=${POWERARM_HOSTSHELL:-1}
exec /usr/lib/claude-code/claude "$@"
WRAPPER
  chmod 755 "${pkgdir}/usr/bin/claude"
}
