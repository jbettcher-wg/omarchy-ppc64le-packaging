# `linux-power9-7.2`

Linux 7.2.15 for POWER9, installed **beside** `linux-power9` (7.3) for people
who need **nova-core** (the Rust NVIDIA driver) on a Turing-or-newer card.

7.3's nova-core loads NVIDIA GSP firmware in a new `.tlv` format
(`nvidia/<chip>/gsp/gsp_bootloader.tlv`, `gsp.tlv`, ...), and no
linux-firmware release ships it yet: 20261019 has only the `.bin` firmware
(535 and 570). 7.2's nova-core loads those `.bin` files, so on 7.2 the GSP
starts and on 7.3 it does not. Still true on 2026-12-06: 7.3.8 and 7.4-rc5
ask for the `.tlv` files, and linux-firmware 20261124 has only the `.bin` ones.

This is the exact recipe `ours/linux-power9` built as 7.2.9-3 (packaging
`3d5aa41f`: squashfs zstd/lz4, the 11 POWER patches of that release), with
three changes:

- `pkgbase` is `linux-power9-7.2` / `linux-power9-7.2-64k`, so the kernel,
  its modules (`/usr/lib/modules/7.2.15[-64k]`), `/boot/vmlinuz-<pkgbase>` and
  the petitboot entry `omarchy-petitboot-entry` writes are its own;
- no `-api-headers` package: `linux-power9` ships those;
- `pkgrel` starts at 1.

Build and patch notes are `ours/linux-power9/README.md`'s, at 7.2.9.

**7.2 is end-of-life** (7.2.15, 2026-11-01, was its last release). This
package gets no security fixes after that. Remove it once linux-firmware ships
the `.tlv` firmware and 7.3's nova-core can start the GSP.

## 7.2.15 (pkgrel 1)

Moved once from 7.2.9-2 to the final 7.2.15, to carry the 1058 stable fixes
of 7.2.10-7.2.15 (btrfs, amdgpu, xHCI and NVMe among them), and frozen there.

- **`0002` is dropped**, as `linux-power9` dropped it at 7.3.5. 7.2.15's
  `syscall_exit_restart()` already returns `regs->exit_result`, and the hunk
  only applied with fuzz 2 at the end of `syscall_exit_prepare()`, where on
  PPC64 `regs->exit_result` has just been set to the value it returns. The
  file stays here for the record.
- Every other patch applies to 7.2.15 without fuzz: `0004` offset 3, `0005`
  -2/-6 (it no longer needs `0002` before it), `0008` 5, `0009` 7, `0010` 2.
  `0004` is kept: on 7.2 it is still what makes a seccomp `RET_ERRNO` come
  back as the errno rather than `ENOSYS`.
- The configs went through `olddefconfig` against the patched 7.2.15 tree.
  Against what 7.2.9-2 shipped, only toolchain lines changed, plus
  `CC_OPT_INLINE_MEMSET`, which 7.2.15's `init/Kconfig` derives from the
  compiler. The tracked files also pick up what `olddefconfig` had already
  been deriving at build time (`BLK_DEV_INTEGRITY`, `DM_AUDIT`, `CRC64`,
  `CRC_T10DIF=y` from `DM_INTEGRITY`, and `GROUP_SCHED_BANDWIDTH`).
- No `linux-headers` provide: this kernel stays opt-in, and only
  `linux-power9`/`linux-omarchy-power` `-headers` provide it.

The TCG boot test gives the same result as on 7.2.9: `syscall(-1, x)` returns
`x` instead of `-ENOSYS` (the `r0 == -1` test in `0004`), so the test init
reports its enosys check, and the `nr-1` part of its seccomp check, as FAIL.
Seccomp `RET_ERRNO` itself comes back as `EPERM` on both `sc` and `scv`.

Install beside the 7.3 kernel, after `linux-power9` has moved to 7.3 (the two
cannot both own one `/usr/lib/modules/7.2.x`):

    pacman -S linux-power9-7.2-64k linux-power9-7.2-64k-headers
