# `linux-omarchy-power`

The baseline ppc64le kernel, as a recipe. Called `linux-omarchy` until
7.3.8-1; see "The name" below.

**This is the baseline kernel: `CONFIG_POWER8_CPU`, so `-mcpu=power8`
(ISA 2.07).** It runs on POWER8 and every later ppc64le machine, which is why
it carries no generation in its name: the default, most compatible kernel
follows Omarchy's naming, and a CPU-optimised one is named for its CPU.
`ours/linux-power9` is the same recipe with `CONFIG_POWER9_CPU`, built for
machines known to be POWER9; a POWER10 one would be `linux-power10`.

The two configs differ from that sibling in the CPU symbols,
`CONFIG_POWER9_CPU`/`CONFIG_POWER8_CPU` and `CONFIG_TARGET_CPU`, and in the
wider Wi-Fi driver set this recipe enables (63ab78c1). Everything
else — the patch series, the page-size variants, the split packages — is
identical, and a change to one recipe usually belongs in the other.

The CPU floor cannot be set from `makepkg.conf`: `arch/powerpc/Makefile` takes
`-mcpu` from `CONFIG_TARGET_CPU`, so the config is the only place it lives.

`PKGBUILD` here builds **both** kernels that this distro ships:

| `_pagesize` | pkgbase | pkgver | splits |
|---|---|---|---|
| `4k` (default) | `linux-omarchy-power` | `7.3.8` | `-headers`, `-api-headers` |
| `64k` | `linux-omarchy-power-64k` | `7.3.8_64k` | `-headers` |

Everything it is made of is a tracked file in this directory: mainline
`linux-7.3.8.tar.xz` from kernel.org (by sha256), nine patches, and the two
configs. Nothing is taken from a working tree any more.

7.2.6 (pkgrel 1) moved from 7.2.2 and turned on **Rust** for the first time on
powerpc, for NVIDIA's `nova-core`/`drm-nova`; see patch `0008` and
"Rust, Nova and Nouveau" below. The history section that follows describes
the 7.2.2 move into this recipe and is kept as written.

7.3.5 (pkgrel 1) moved from 7.2.9: 7.2 went EOL with 7.2.15 on 2026-11-01.
7.3 enables Rust on ppc64le upstream, so `0008` shrank to the three things a
GCC-built kernel still needs, and `0002` and `0004` are fixed upstream and
dropped; see "The patches". The configs were refreshed with `olddefconfig`;
see "The configs".

7.3.8 (pkgrel 1) moved from 7.3.5-3, to the stable release Arch's `linux`
moved to on 2026-12-06. No patch changed: all nine apply to 7.3.8 with the
offsets they had on 7.3.5 and no fuzz, and none of them is upstream in 7.3.8
or in mainline 7.4-rc5 (each was test-applied to both). The only config change
is the new `DRM_AMD_DC_DCE` symbol; see "The configs". The `-headers` packages
now provide `linux-headers`; see "`linux-headers`" below. What 7.3.6 to 7.3.8
fixed that matters here is in "7.3.6 to 7.3.8" below.

## What changed, and why

Until now this was the one package in `packages/` that could not be rebuilt
from the repo. It was built by hand with `make pacman-pkg` out of
`~/Development/linux-7.2.2` and `~/Development/linux-7.2.2-64k`, the patches
were loose files in `~/Development/`, and **the config was tracked nowhere at
all** — it existed only as `.config` inside those two trees. A lost home
directory, or one `make mrproper`, and the hand-set options below were gone
with no way to reconstruct them. RULES.md §3 says the recipes are the asset;
this directory now holds one.

The old flow's `0001-kbuild-let-pacman-pkg-override-CARCH.patch` is gone —
see "The CARCH patch" below.

Verified before the switch: the two working trees are byte-identical to
`linux-7.2.2.tar.xz` plus these seven patches (a full `diff -rq` of both trees
against a patched pristine extract shows nothing but `scripts/Makefile.package`,
which is the CARCH patch), and the `.config` each one carried is byte-identical
to `config.4k` / `config.64k` here.

## The patches

Applied in the order they are listed in `source=()`; 0003 edits the block 0001
adds, so the order is load-bearing. `0002`, `0004` and `0006` are no longer in
`source=()`; their files stay here for the record.

| | what it fixes | disposition |
|---|---|---|
| `0001` | xHCI on the AMD Promontory-19 (`1022:43fc`, the B650 card in PHB 0030) sets AC64 in HCCPARAMS1 but drops the high bits of the 64-bit DMA addresses it is given. The powernv IOMMU bypass window is based at bit 59, so every DMA lands somewhere else and the PHB freezes the PE. `XHCI_NO_64BIT_SUPPORT` keeps it on the 32-bit TCE window. | hardware quirk, upstreamable |
| `0002` | `syscall_exit_restart()` returned only what the restart added instead of the accumulated `regs->exit_result`. The asm uses that value to pick between a full GPR restore and the fast path that zeroes r4–r12, so dropping the `_TIF_RESTOREALL` that `start_thread()` set zeroes the ELFv2 entry point in r12. | **dropped at 7.3.5**: upstream `syscall_exit_restart()` already returns `regs->exit_result`. The context had not matched since at least 7.2.9, and the hunk was landing with fuzz 2 in `syscall_exit_prepare()`, where on PPC64 it changed nothing |
| `0003` | The same xHCI also prefetches TRBs past the end of a ring segment. Harmless where the next page happens to be mapped; on powernv the TCE window ends exactly at the segment and the unattributable inbound read fences the PHB. `XHCI_TRB_OVERFETCH`. | hardware quirk, upstreamable |
| `0004` | When a syscall is skipped (seccomp `RET_ERRNO`/`_TRAP`/`_TRACE`, `PTRACE_SYSEMU`, tracer rejection) powerpc took the return value from r3 but the generic code had already stored it in `pt_regs`, so every `SECCOMP_RET_ERRNO` came back as `ENOSYS`. **This is the chromium sandbox fix** — 7.2 broke it, 7.1 was fine. | **dropped at 7.3.5**: 7.3's `syscall_enter_from_user_mode_randomize_stack()` returns false for a skipped syscall, and `system_call_exception()` then returns `syscall_get_error()` from `pt_regs`. Its `r0 == -1` test would now only see syscalls that were not skipped, and make `syscall(-1, x)` return `x` |
| `0005` | Clear `exit_flags` in `arch_interrupt_exit_prepare()` rather than in `interrupt_exit_user_prepare()`, so flags set by the exit work `irqentry_exit()` runs (`arch_do_signal_or_restart()` → `_TIF_RESTOREALL`) survive to be read. Mirrors `syscall_exit_prepare()`. Paired with 0002, whose half is now upstream; still needed in 7.3.8 (and 7.4-rc5), which clears `exit_flags` in `interrupt_exit_user_prepare()` after the exit work has run. | powerpc bug, upstreamable |
| `0006` | `eeh_rmv_device()` takes `pci_rescan_remove_lock`, but every caller already holds it since 1010b4c012b0. The first PE reset involving a device whose driver has no EEH error handlers (xhci_hcd, ahci, …) deadlocks `eehd` against itself, and because the global lock is never released all later PCI hotplug/rescan/remove blocks too. | **dropped at 7.2.9**: upstream `eeh_rmv_device()` no longer takes the lock |
| `0007` | `add_pages()` grows `max_pfn` for ZONE_DEVICE ranges, which are not RAM. `dma_direct_get_required_mask()` reads `max_pfn`, so once amdgpu registers device-private memory for KFD SVM, `dma_go_direct()` starts refusing the powernv pseudo-bypass and mappings silently go through a software `iommu_table` the hardware is no longer consulting — DMA to unrelated RAM, no fault. Only reachable with 64K pages (with 4K the registration fails on the linear-map range), so this is what makes **ROCm safe on the 64K kernel**. | mm/powerpc bug, upstreamable |
| `0008` | Builds mainline's ppc64le Rust support with GCC. 7.3 selects `HAVE_RUST` for `PPC64 && CPU_LITTLE_ENDIAN` itself, with rustc's builtin `powerpc64le-unknown-linux-gnu` target and `-mma,-vsx,-hard-float,-altivec`, `BINDGEN_TARGET_powerpc` and `ARCH_STATIC_BRANCH_ASM`; that replaces the 7.2 patch's generated `target.json`, Kconfig select and jump-label macro. What is left: `DS_FORM_CONSTRAINT` takes the clang spelling under `__BINDGEN__` (libclang rejects GCC's `"Y"` constraint, so no binding is generated at all); `rust/kernel/bug.rs` sends powerpc to the `WARN_ON()` helper, as loongarch and arm, because powerpc has no `ARCH_WARN_ASM` and 7.3's `srcu.rs` uses `warn_on!`; and `-Ccode-model=large` for Rust modules, as `-mcmodel=large` for C ones. The first two were both build failures on 7.3.5 as released. | build fix, upstreamable |
| `0009` | amdkfd: map a GPU's NUMA node to the dense CPU proximity domain instead of the raw, possibly sparse, node id. See the patch header. | upstreamable |
| `0010` | amdgpu: keep the intra-page offset, and never grow `num_entries`, when building system-page PTEs with `PAGE_SIZE` > 4K. 64K kernels only. | upstreamable |
| `0011` | powernv: allow the TVE#0 64-bit DMA bypass on PHB4 and take the TCE size from the PHB. See the patch header. | upstreamable |
| `0012` | TTM: without `CONFIG_ZONE_DMA32`, do not hold a `USE_DMA32` device to the 2GiB DMA32 page limit. amdgpu sets that flag on a two socket POWER9 (44-bit DMA mask, RAM above it), which capped system-RAM GPU memory at 2GiB machine-wide and swapped buffers out past it. See the patch header. Added at pkgrel 3. | upstreamable |

All seven 7.2.2 patches apply unchanged to 7.2.6 (0003 needs 0001 first, as listed).
On 7.3.5, 0001, 0003, 0005, 0007, 0009, 0010 and 0011 apply as they are, with
line offsets and no fuzz; 0008 was rewritten against 7.3.5.
On 7.3.8 all nine apply with the same offsets as on 7.3.5 and no fuzz.

`0006` was regenerated against pristine 7.2.2 while writing this recipe: the
loose copy applied with `fuzz 1` because its hunk header undercounted the
context by one line. The result is identical.

## The configs

`config.4k` and `config.64k` are verbatim kbuild `.config` files, copied out of
the two working trees. Keep them verbatim — kconfig rewrites the header on every
save, so a comment added here would be lost on the next refresh, which is why
the reasoning lives in this file instead.

`prepare()` copies the chosen one to `.config` and runs `make olddefconfig` —
**not** `oldconfig` (prompts) and never a bare hand edit: `olddefconfig` is what
regenerates `include/config/auto.conf`. Builds 14 and 16 shipped without
`HSA_AMD` because a hand-edited `.config` was built against a stale `auto.conf`.
The 7.2.6 configs were made from the 7.2.2 ones: `olddefconfig` against the
7.2.6 tree with the patches applied, the additions below set with
`scripts/config`, and `olddefconfig` again, then copied here verbatim.

The 7.3.5 configs are the 7.2.9 ones put through `olddefconfig` against the
7.3.5 tree with the patches applied, copied back verbatim. That also folded the
lines once appended by hand at the end of the baseline configs (a second
`POWER8_CPU`, the `MT76x*` set, and `ATH11K_AHB`/`ATH12K_PCI`, which have
never survived `olddefconfig` here) into a normal kbuild file; what the build
gets is unchanged. The 7.2.9 -> 7.3.5 change was the same in all four. `PROC_SYSCTL` is gone (`/proc/sys` now comes with
`SYSCTL`, which is on). `HAVE_GENERIC_VDSO` and `ARCH_ENABLE_THP_MIGRATION`
were folded into other symbols. The EFS, VxFS and `SATA_INIC162X` drivers,
all of which were off, were removed. New defaults that came on:
`SERIAL_8250_MOXA_PCIE=y`, `SECURITY_LANDLOCK_LOG=y`,
`POSIX_CPU_TIMERS_TASK_WORK`, `SWIOTLB_DEFAULT_SIZE_MB=64` (the old
built-in size), `RTW89_LEDS`, the split `CRYPTO_LIB_AES_*` modules, and
`CRYPTO_LIB_GF128HASH` going from `m` to `y`. Newly offered drivers stayed off.

At pkgrel 3 the configs went through `olddefconfig` again, then
`scripts/config` for the webcam and USB audio options below, then
`olddefconfig`. The first pass only wrote down what every build already did:
the toolchain versions, and `BLK_DEV_INTEGRITY`, `DM_AUDIT`, `CRC64` and
`CRC_T10DIF=y`, which `olddefconfig` turns on because of `DM_INTEGRITY`. The
second pass changes the same 58 lines in all four.

The 7.3.8 configs are the pkgrel-3 ones put through `olddefconfig` against the
7.3.8 tree with the patches applied, copied back verbatim. The one new symbol
is `DRM_AMD_DC_DCE=y`: 7.3.6 put the pre-DCN display engines behind it
(upstream cd2cfe4d1504), and its default keeps them built, as before. The
refresh ran with the baseline pool's bindgen 0.73.2, which is what a baseline
build stages, so `BINDGEN_VERSION_TEXT` now matches what the 7.3.5-3 packages
already recorded (the tracked file still said 0.72.1).

Options in there that are not obvious and must survive any refresh:

- **`CONFIG_HSA_AMD=y`** — `/dev/kfd`, which ROCm needs for GPU compute and
  which btop reads for GPU stats.
- **`CONFIG_PPC_OF_BOOT_TRAMPOLINE=y`** — without it the kernel cannot boot
  under SLOF, i.e. as a pseries KVM guest.
- **VM guest drivers, as modules** — `DRM_VIRTIO_GPU`, `DRM_BOCHS` (QEMU
  standard VGA), `DRM_OFDRM` (the SLOF framebuffer), `VIRTIO_INPUT`,
  `HW_RANDOM_VIRTIO`. The config already had pseries, `HVC_CONSOLE` and virtio
  block/net/SCSI, so a guest booted but had no display device at all: serial
  only, and Hyprland could not start. They do nothing on bare metal.
- **The netfilter set** — `NETFILTER_ADVANCED`, `NF_TABLES`, `NFT_COMPAT`,
  `NETFILTER_XTABLES_LEGACY`, `IP_NF_IPTABLES_LEGACY` and 137 `XT_`/`NFT_`/
  `IP_NF_`/`IP6_NF_` modules. Without these **ufw and docker do not work**.
- **`CONFIG_LOCALVERSION`** — `""` for 4K, `"-64k"` for 64K. This is what makes
  the module directory `/usr/lib/modules/7.3.8-64k` and the pkgver `7.3.8_64k`.
  `prepare()` asserts `make -s kernelrelease` still matches `pkgver`, so an
  accidental edit fails the build instead of silently renaming the package.
- **`CONFIG_RUST=y`, `NOVA_CORE=m`, `DRM_NOVA=m`** -- see below.
- **`CONFIG_MODVERSIONS` is off.** `RUST` depends on `!MODVERSIONS ||
  GENDWARFKSYMS`, and `GENDWARFKSYMS` needs DWARF debug info, which these
  kernels do not build (`DEBUG_INFO_NONE=y`). The cost: out-of-tree modules
  lose symbol-CRC checking.
- **`DRM_NOUVEAU=m`** -- a working display on NVIDIA cards today (Turing and
  newer via GSP firmware from `linux-firmware-nvidia`).
- **`VFIO=m`, `VFIO_PCI=m`, `VFIO_IOMMU_SPAPR_TCE=m`** -- PCI passthrough; the
  sPAPR TCE backend is the one POWER uses.
- **`VSOCKETS=m`, `VHOST_VSOCK=m`** -- host/guest sockets for KVM.
- **Network and Wi-Fi drivers, as modules**, so installs on other POWER
  machines find their NIC: Intel `E1000E IGB IGC IXGBE I40E ICE`, Broadcom
  `BNXT TIGON3 BNX2X`, Mellanox `MLX4_EN MLX5_CORE`, Realtek `R8169`, Aquantia
  `AQTION`; Wi-Fi `IWLWIFI/IWLMVM`, MediaTek `MT7921E/U MT7925E MT76x2U`,
  Qualcomm `ATH9K ATH10K_PCI ATH11K_PCI`, Realtek `RTW88_8822CE RTW89_8852BE`,
  Broadcom `BRCMFMAC` (PCIe and USB).
- **USB webcams and USB audio, as modules** (pkgrel 3) -- `USB_VIDEO_CLASS`
  with `MEDIA_SUPPORT`/`VIDEO_DEV`, and `SND_USB_AUDIO`, which most webcam
  microphones, USB headsets and DACs use. `MEDIA_SUPPORT_FILTER=y` keeps only
  the camera and USB parts of the media tree; TV, radio, SDR, PCI capture and
  platform drivers stay off.

The two configs differ only in the page-size block and what kconfig derives
from it: `PPC_64K_PAGES`/`PAGE_SHIFT=16`, `ARCH_FORCE_MAX_ORDER` 12 → 8, the
`ARCH_MMAP_RND_BITS` range, and three options that only become available at 64K
(`PPC_VAS=y`, `CRYPTO_DEV_NX_COMPRESS_{PSERIES,POWERNV}=m`). They are kept as
two whole files rather than a base plus a fragment because a kernel config is
not safely composable by text.

At 7.3.8-2, in all four configs (this recipe and its sibling), `ZRAM_BACKEND_LZO=y`.
Omarchy 4.6 sets `compression-algorithm = lzo-rle` for zram0
(`zram-generator.conf.d/90-omarchy.conf`, migration 1795509904), and the lzo
backend is the one that provides both `lzo` and `lzo-rle`. Without it,
zram-generator only warns that the algorithm is not recognised and zram0 stays
on the kernel default, so the swap works but not as Omarchy tunes it.
`ZRAM_DEF_COMP` stays `zstd`. `olddefconfig` against 7.3.8 with the patches
applied added that line and the two choice entries it makes visible
(`# CONFIG_ZRAM_DEF_COMP_LZORLE is not set`, `# CONFIG_ZRAM_DEF_COMP_LZO is not
set`), nothing else: `LZO_COMPRESS` and `LZO_DECOMPRESS`, which it selects, were
already `y`.

At 7.3.8-3, in all four configs, the container options Arch builds. The
trigger was `CGROUP_PIDS`: none of our configs had it, so the cgroup tree
offered only `cpuset cpu memory`, and crun refused every podman container
(podman sets a pids limit by default) with "controller `pids` is not
available". omarchy-local-ai runs its models that way, so Fantasi and Flowtunes
could not start one. The rule applied, rather than a hand-picked list: every
option Arch's `config.x86_64` (7.3.9-arch1) sets to `y` or `m` in the cgroup,
block-cgroup, netfilter (`NETFILTER*`, `NF_*`, `NFT_*`, `IP_NF_*`, `IP6_NF_*`),
ipset, IPVS, ebtables, ipvlan, bridge VLAN filtering, `NET_CLS_CGROUP`,
`CHECKPOINT_RESTORE` and overlayfs families, at Arch's value. That covers
everything moby's `contrib/check-config.sh` checks for that Arch has. 126
options are added and none removed. olddefconfig keeps out the seven whose
dependencies we do not build: `BLK_CGROUP_FC_APPID` (NVMe over FC),
`NETFILTER_XTABLES_COMPAT` (32-bit compat), the three SECMARK targets
(`NETWORK_SECMARK`), and the two openvswitch-selected `*_OVS` options. Three
options outside those families arrive as dependencies: `PROC_CHILDREN`
(`CHECKPOINT_RESTORE`), `NET_L3_MASTER_DEV` (`IPVLAN_L3S`) and
`BLK_RQ_ALLOC_TIME` (the io-latency and io-cost controllers). Before the
change, olddefconfig against 7.3.8 with the patches applied reproduced all
four configs apart from the host toolchain stamps (`RUSTC_VERSION*`,
`BINDGEN_VERSION_TEXT`), which keep their committed values here.

At 7.3.8-4, in all four configs, Thunderbolt / USB4 support matching Arch's
`config.x86_64` and Arch POWER's `linux-ppc64` hotplug set: `USB4=m`,
`USB4_CONFIGFS=m`, `USB4_NET=m`, `USB4_STREAM=m` (with `CONFIGFS_FS=y`),
`PCIEPORTBUS=y` and `HOTPLUG_PCI_PCIE=y` (required for Thunderbolt/USB4 PCIe
tunneling), `HOTPLUG_PCI_SHPC=y`, `HOTPLUG_PCI_POWERNV=m`, `HOTPLUG_PCI_RPA=m`,
`HOTPLUG_PCI_RPA_DLPAR=m`, `PCIEAER=y` (`PCIEAER_INJECT=m`, `PCIE_ECRC=y`),
`PCIEASPM=y` (`PCIEASPM_DEFAULT=y`), `PCIE_PME=y`, `PCIE_DPC=y`, `PCIE_PTM=y`,
and `TYPEC=m` with the Arch Type-C controllers, muxes, `TYPEC_TBT_ALTMODE=m`,
`TYPEC_DP_ALTMODE=m`, `TYPEC_NVIDIA_ALTMODE=m`, and `USB_ROLE_SWITCH=m`.
`olddefconfig` against the patched 7.3.8 tree is a fixed point across all four
configs with `CONFIG_RUST=y` preserved.

## Rust, Nova and Nouveau

Asked for by a Talos II tester with an RTX 3070.

- **Toolchain.** `makedepends` gains `rust`, `rust-src`, `rust-bindgen` (kernel
  minimum bindgen 0.71.1; ours is 0.72.1) and `clang` (bindgen needs libclang).
  `make rustavailable` passes on .24 with rustc 1.99.1.
- **Upstream since 7.3.** Mainline now enables Rust on ppc64le; patch `0008`
  carries only the GCC build fixes. rustc 1.99 warns that turning off
  `hard-float`, which upstream's flags do, "is being phased out"; it is a
  warning, not an error, for now.
- **The trap.** `olddefconfig` re-evaluates `RUST_IS_AVAILABLE`; if any of those
  is missing from the build environment, `CONFIG_RUST` -- and every Rust
  driver -- is dropped without an error. `prepare()` therefore fails the build
  when `.config` no longer has `CONFIG_RUST=y`.
- **What Nova is in 7.2.6.** ~13.7k lines: it identifies Turing, Ampere, Ada,
  Hopper and Blackwell GPUs and boots the GSP firmware (it asks for
  `nvidia/<chip>/gsp/*-570.144.bin`, which `linux-firmware-nvidia` ships), but
  `drm-nova` only offers GETPARAM/GEM_CREATE/GEM_INFO: no modesetting, no
  display. **Nouveau is what drives a screen**; Nova is there to test.
  In 7.3.5 `drm-nova` still has only those three ioctls, and nova-core now asks
  for TLV-packaged firmware (`nvidia/<chip>/gsp/gsp_bootloader.tlv`,
  `gsp.tlv`, `gsp.bin`), which `linux-firmware-nvidia` 20260810 does not ship.
  Still true of 7.3.8 and mainline 7.4-rc5 against linux-firmware 20261124,
  whose `nvidia/*/gsp/` holds only the 535.113.01 and 570.144 `.bin` files.
- Both are modules and claim the same NVIDIA GPUs, so udev would load both
  and whichever probed first would win at random. The package ships
  `/usr/lib/modprobe.d/<pkgbase>-nvidia.conf` with **`blacklist nouveau`**:
  nova-core binds by default. To get a display from Nouveau instead, copy
  that file to `/etc/modprobe.d/`, swap the line for `blacklist nova_core`,
  and `mkinitcpio -P` (the `modconf` hook puts modprobe.d in the
  initramfs). The file is named per pkgbase so the 4K and 64K kernels
  install side by side.

### `linux-headers`

`-headers` (4K and 64K) declares `provides=("linux-headers=<kernel release>")`,
from 7.3.8-1 on. openssh and systemd makedepend on `linux-headers` and kmod
checkdepends on it, and before this only Arch POWER's `linux` could satisfy
them. Two things to know:

- pacman resolves a dependency to a package *named* `linux-headers` before it
  considers providers, so wherever Arch POWER's repo is enabled its
  `linux-headers` still wins. bq's `stage-deps.sh` looks at our pool's
  providers first, so builds stage ours.
- `linux-power9-v100-headers` deliberately does not provide it: a provider can
  be picked automatically, and the V100 kernel must stay opt-in.

### `btrfs` is built in

`CONFIG_BTRFS_FS=y`, so there is no `btrfs.ko` and `modinfo btrfs` reports
`filename: (builtin)`. That is why `installer/share/omarchy-p9-hooks.conf`
writes `btrfs?` with the question mark — a bare name makes `mkinitcpio` fail
with "module not found". Arch POWER's stock `linux` ships it as a real module,
and the `?` makes one file correct for both.

### `pkgbase` is load-bearing

The package writes `/usr/lib/modules/<release>/pkgbase`, and mkinitcpio's pacman
hook keys on that file to produce `/boot/vmlinuz-linux-omarchy-power` and
`/boot/initramfs-linux-omarchy-power.img` — which is what
`omarchy-petitboot-entry` (and `omp-petitboot-entry` on omp-install machines)
writes boot entries for. Renaming the package renames the boot files; "The
name" says how the 7.3.8-2 rename is carried through.

## Building both

```sh
# 4K (the default)
makepkg
# 64K
_pagesize=64k makepkg
```

`_pagesize` is read from the environment with `4k` as the default so neither
build needs the file edited. Note that `bq` keys its `local` recipe source on
the **directory** name, so `bq build linux-omarchy-power` gets the 4K kernel and
the 64K one has to be run by hand (or from a future
`packages/linux-omarchy-power-64k/` that symlinks these files).

`makepkg --nobuild` runs everything through `prepare()` — download, checksums,
patches, config, `olddefconfig` — without compiling, which is the cheap way to
check this recipe after a version bump.

## The name

7.3.8-2 renamed the packages. The patches and `kernelrelease` (`7.3.8`,
`7.3.8-64k`) are what 7.3.8-1 had; the one config change in the same pkgrel
is the zram lzo backend ("The configs").

| before | from 7.3.8-2 |
|---|---|
| `linux-omarchy`, `-headers`, `-api-headers` | `linux-omarchy-power`, `-headers`, `-api-headers` |
| `linux-omarchy-64k`, `-headers` | `linux-omarchy-power-64k`, `-headers` |

**Why.** Upstream Omarchy's x86 kernel is `linux-omarchy`, and its 4.6
migrations (1796300946, 1796287624, 1795818722 and the NVIDIA/IPU7 ones) ask
`omarchy-pkg-present linux-omarchy` before installing module packages that
exist only for that kernel. On a POWER machine running ours, 1796300946 waits
for `linux-omarchy-xpadneo` (exit 75), and `omarchy-migrate` stops there, so no
later migration ran. Under its own name the checks no longer match.

**replaces=, conflicts=, never provides=.** Each package replaces and conflicts
with its old name, so `pacman -Syu` (and `omarchy update`, which runs it with
`--noconfirm`, before `omarchy-migrate`) swaps it in. None provides the old
name: `pacman -Q` resolves provides, so a provide would make upstream's checks
match again. `-headers` still provides `linux-headers`.

**What the swap leaves, and `retire-old-name`.** Each kernel package installs
`/usr/share/libalpm/hooks/96-<pkgbase>-retire-old-name.hook`, which runs
`/usr/share/libalpm/scripts/<pkgbase>-retire-old-name <old> <new>` after every
kernel transaction. Read from libalpm's `hook.c` and mkinitcpio's hook script
(not yet watched on a machine; the glob order was measured), in that transaction:

- mkinitcpio's install hook (90) sees `usr/lib/modules/7.3.8/vmlinuz` as an
  *upgrade* (the same path leaves with the old package and arrives with the
  new), reads the new `pkgbase`, and writes `/boot/vmlinuz-linux-omarchy-power`,
  its initramfs and preset;
- its remove hook (60) does **not** run, for the same reason, so
  `/boot/vmlinuz-linux-omarchy`, `/boot/initramfs-linux-omarchy*.img` and
  `/etc/mkinitcpio.d/linux-omarchy.preset` stay. A machine still on 7.3.5 is a
  different path, so there the remove hook does clean up;
- the petitboot generators (95) write entries from the `pkgbase` files, so the
  entries name the new files at once, but their default (`DEFAULT_KERNEL`,
  `OMP_DEFAULT_KERNEL`) still names `linux-omarchy`, matches nothing, and the
  order falls to the glob: `7.3.8-64k` sorts before `7.3.8`, so a machine with
  both kernels would boot the 64K one by default.

The script renames the default in `/etc/default/omarchy-petitboot-entry` and
`/etc/default/petitboot-entry`, runs the generator again, renames an
`/etc/modprobe.d/<old>-nvidia.conf` override, and then removes the old `/boot`
files and preset, but only when the new image and initramfs exist and no text
file in `/boot` names the old ones; otherwise it says which file still does and
leaves everything. `test-retire-old-name.sh` runs in `prepare()`.

## Versioning

`pkgrel` is now **a number in the PKGBUILD**, shared by both page sizes.

The old flow took it from kbuild's `.version` counter (`scripts/build-version`,
passed in as `KBUILD_REVISION`), which incremented on every `make` in the
working tree — which is why the 4K kernel reached `-21` and the 64K one only
`-3` for the same source. That counter does not exist for a `makepkg` build out
of a fresh tarball, and it never belonged in a package version anyway: it
counted local compiles, not recipe changes.

It starts at **22**, above the highest number the old flow ever published
(`linux-omarchy 7.2.2-21`), so both `7.2.2-22` and `7.2.2_64k-22` are clean
upgrades over what is deployed. `tools/repo-publish.sh` refuses to publish a
package whose version already exists in the db with different contents, so:

- **any** change to this directory — a patch, either config, the PKGBUILD —
  bumps `pkgrel` by one, for both page sizes at once;
- a new kernel version sets `_kernver`, its `sha256sum`, and resets `pkgrel=1`;
- never rebuild and republish without bumping. pacman compares versions, not
  contents, and `-Syu` will not deliver a same-version rebuild.

`KBUILD_BUILD_VERSION` is set to `pkgrel` in `build()`, so the `#22` in
`uname -v` names the package version the running kernel came from — the one
genuinely useful thing the old `.version` counter did.

## 7.3.6 to 7.3.8

Upstream stable fixes in this move that touch what this kernel is for
(upstream commit ids):

- powerpc, after 7.3's switch to `GENERIC_ENTRY`: 8fa763bc3ee9 (NMI exit
  restored the soft mask before `irqentry_nmi_exit()`), de5a7fedf506 (KASAN
  `mem*()` dual entry points; KASAN is off here, but `mem_64.S` and
  `memcpy_64.S` change in every build), 644ffb027466 (NMI real-mode guard,
  pseries hash guests). Also af5f0870883a (ftrace_regs_caller and r13),
  3ebf4ae6d8af and 6652b9941a6c (BPF JIT), d513ec3c907b (watchdog_thresh=0),
  f294ebd827e7 (EEH force-recovery input), six KVM Book3S HV fixes in 7.3.8.
- entry: 75b1663222d7 and efe191f1605a finish the bool conversion that made
  `0004` obsolete. The TCG boot test's seccomp and ENOSYS checks cover it.
- amdgpu: 5b3717a14ef6 reverts "Allocate DCN32/1 dmub memory to GTT", which
  put horizontal garbage bars on RX 7900 screens from 7.3.0 on. It is the
  likeliest fix for drm/amd #6058 (7900 XTX blanking and white lines when the
  memory clock switches); the issue itself is still open.
- btrfs: 3b112e854286 fixes a race between compressed writeback and reflink
  that needs page size above block size plus compression, and a reflink of a
  range still being compressed. Those are the conditions of the zero-page
  copy seen on .24 (64K pages, 4K sectors, zstd, `cat` -> `copy_file_range`
  -> reflink right after a write); it is a candidate fix, not a proven one.
- xHCI: d1ec1859f3b8, 2f2fe3201029, bb261776d1a2, 6895dbdc19d9. NVMe:
  ba1213be15c6 (subsystem lock deadlock), ed75528c095b.

Not fixed upstream yet: the `amdgpu: Failed to upload overdrive table!` seen
on 7.3 when LACT applies fan settings. `smu_v13_0_0_ppt.c` is identical in
7.3.5 and 7.3.8, and mainline 7.4-rc5 differs from it by one indentation fix.

## The CARCH patch

**It did not survive, and it is not needed.** It was deleted with this change
(recover it from git history if the `make pacman-pkg` flow is ever wanted
again).

`scripts/Makefile.package` hardcodes `CARCH="$(UTS_MACHINE)"` when it invokes
makepkg, and `UTS_MACHINE` is the kernel's own name for the architecture,
`ppc64le`. Arch POWER tags packages `powerpc64le`, and pacman refuses the
mismatch outright with `ALPM_ERR_PKG_INVALID_ARCH` — so `make pacman-pkg`
produced a kernel that could not be installed on the distribution that built
it. The patch added a `PACMAN_CARCH` override.

None of that applies here. This PKGBUILD is invoked by makepkg directly, it
declares `arch=(powerpc64le)` itself, and `CARCH` comes from
`/etc/makepkg.conf` (`export CARCH="powerpc64le"`). Nothing reads
`UTS_MACHINE`, and `scripts/Makefile.package` is never entered.

## Not carried over from the old flow

- **`depends=()` is empty**, as it was under `make pacman-pkg` — the in-tree
  `scripts/package/PKGBUILD` declares none, and the shipped `7.2.2-21` packages
  have none. Arch's own `linux` uses `depends=(coreutils kmod initramfs)`.
  Adding them would be an improvement, but it changes what pacman requires at
  install time and is deliberately left out of the change that only moves the
  recipe into the repo.
- **`PACMAN_EXTRAPACKAGES`** is now the `_extra` array per page size. The
  `debug` split (unstripped `vmlinux`) stays dropped: large, and not wanted on
  an install medium.
- **No signature check.** kernel.org publishes a detached `.sign` for the
  tarball; this recipe pins the sha256 instead, because `validpgpkeys` needs
  the signing keys in the builder's keyring and `bq` builds without one.
