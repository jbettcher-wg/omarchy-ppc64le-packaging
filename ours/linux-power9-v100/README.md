# `linux-power9-v100`

A kernel for exactly one machine shape: an IBM AC922 (8335-GTG/GTH/GTX,
POWER9 powernv) with Tesla V100 SXM2 modules on NVLink 2.0. It exists because
mainline removed the powernv NPU2/NVLink code in 5.13 and NVIDIA's ppc64le
driver stopped at the 535 branch, so nothing newer than RHEL 8's 4.18 can
drive these cards without the patches here.

| pkgbase | pkgver | splits | page size |
|---|---|---|---|
| `linux-power9-v100` | `7.3.5_v100` | `-headers` | 64K |

It installs next to `linux-power9` / `linux-power9-64k` (different pkgbase,
`uname -r` is `7.3.5-v100`) and nothing depends on it: it is opt-in.
`linux-power9` stays the general kernel, with Nova/Nouveau and Rust. This one
turns those off and carries the NVLink restore instead; amdgpu is still built
as a module, as in `linux-power9-64k`. The modules are a separate recipe,
`ours/nvidia-power9-v100`, and must be rebuilt with every change here.

7.3.5 (pkgrel 1) moved from 7.2.9, following `linux-power9` off EOL 7.2.
Every patch carried forward applies to pristine 7.3.5 with line offsets and
no fuzz; see the table for what changed.

64K pages only: that is what every AC922 + V100 stack was ever run on (RHEL),
it is what the port was debugged on, and the driver's ATS path shares the
process's radix page tables with the GPU.

## The patches

Applied in `source=()` order. The first group is `linux-power9`'s set, the
same files byte for byte; the `v100-` group is what makes the GPUs work. The
last column says what the 7.2.9 to 7.3.5 rebase did to each.

| | what | at 7.3.5 |
|---|---|---|
| `0001`, `0003` | xHCI Promontory-19 quirks (no 64-bit DMA, TRB overfetch). See `ours/linux-power9`. | carried unchanged; offset 1 |
| *(no `0002`)* | `syscall_exit_restart()` exit_result. | **dropped**, as in `linux-power9`: upstream 7.3 returns `regs->exit_result` itself |
| *(no `0004`)* | seccomp/ptrace skipped-syscall return value. | **dropped**, as in `linux-power9`: 7.3 returns `syscall_get_error()` for a skipped syscall |
| `0005` | Clear `exit_flags` before `irqentry_exit()` exit work. | carried unchanged; offsets -2/-6. 7.3.5 still clears them too late |
| *(no `0006`)* | `eeh_rmv_device()` self-deadlock. | upstream since 7.2.9, unchanged |
| `0007` | `max_pfn` vs ZONE_DEVICE. | carried unchanged; applies exactly |
| *(no `0008`)* | Rust on powerpc (GCC build fixes). Only wanted for Nova, which this kernel must not build. | not applicable, unchanged. 7.3 now selects `HAVE_RUST` upstream, so `CONFIG_RUST` is off by config alone and `prepare()` now asserts it |
| `0009` | amdkfd: GPU NUMA node to dense CPU proximity domain. | carried unchanged; offsets 42/13 |
| `0010` | amdgpu: system-page PTEs with `PAGE_SIZE` > 4K. | **new here**: `linux-power9` added it after this recipe forked, for its 64K kernel. This kernel is 64K and still builds amdgpu, so it applies; offset 30 |
| `0011` | powernv: TVE#0 64-bit DMA bypass on PHB4 (devices that cannot reach bit 59 stop being confined to the 2 GB 32-bit TCE window). | **new here**: added to `linux-power9` after this recipe forked; applies exactly. The V100 path should not reach it: NVIDIA's ppc64le driver asks for a 64-bit mask to get the bit-59 bypass, and that test returns first. Not yet run with V100s |
| `v100-0001` | Restores `arch/powerpc/platforms/powernv/npu-dma.c` and its hooks: NPU2 PHB setup, the per-GPU OPAL NPU context armed at boot (`pnv_npu2_map_lpar_dev()`), and the `ibm,gpu`/`ibm,npu` device tree links. Forward port of what 5.12 had. | carried unchanged; offsets -2 to -67, no fuzz. The 7.3 hooks it uses (`pnv_ioda_setup_dev_PE`, `pnv_ioda_reserve_pe`, the controller ops, `pnv_pci_ioda_fixup`) kept their shape |
| `v100-0002` | Exports `opal_npu_init_context`/`opal_npu_destroy_context` (GPL). | carried unchanged; offset -3 |
| `v100-0003` | Restores `pnv_npu2_unmap_lpar_dev()`. | carried unchanged; offsets -2/1 |
| *(no `v100-0004`)* | `pnv_npu2_destroy_pasid()`. Had no caller since 2026-10-04 (destroying the per-GPU context at process exit hung the next CUDA context), and this README said to drop it at the next rebase. | **dropped**. The `nvidia-power9-v100` conftest probe for it now reads "absent", which only removes an unused `extern` |
| `v100-0005` | `__vma_start_write` back to `EXPORT_SYMBOL`. `nvidia.ko` reaches it through the inline `vm_flags_set()`; GPL-only makes the module unloadable. | carried unchanged; applies exactly. 7.3.5 still exports it GPL-only and still reaches it from `vm_flags_set()` |
| `v100-0006` | Do not let a module inherit the proprietary taint from a symbol's exporter. With it, `nvidia-uvm` (dual MIT/GPL) lost access to GPL-only symbols as soon as it used one symbol from `nvidia.ko`. | carried unchanged; applies exactly. `inherit_taint()` is the same in 7.3.5 |
| `v100-0007` | `pbus_size_mem()`: reserve at least one alignment unit per large window. Without it the bridge window above the four 32 GB BARs came out one alignment short and **two of the four GPUs got no BAR1** ("nvtop sees a couple of devices"). | carried unchanged; applies exactly. 7.3.5 still sums `max(size, align)` |
| `v100-0008` | `pnv_eeh_probe()`: skip NVLink NPU "devices" that have no PE. Without it any config-space scan (`lspci`, `nvtop` start) made EEH freeze and then *remove* the NPU links, taking NVLink down until reboot. | carried unchanged; applies exactly |
| `v100-0009` | `powernv-cpufreq`: turn boost (WOF / ultra-turbo) on by default. 7.x registers the boost attribute off, capping an AC922 below its ultra-turbo frequency (3.8 GHz on the test box). **Not V100 specific**. Workaround without the patch: `echo 1 > /sys/devices/system/cpu/cpufreq/boost`. | carried unchanged; applies exactly. Still needed: 7.3.5's `cpufreq_online()` mirrors the driver's `boost_enabled` into each new policy, and powernv still leaves it false. `linux-power9` 7.3.5 does not carry it |

## The config

`config` is `linux-power9`'s 7.3.5 `config.64k` (7.3.5-2, with
`DM_INTEGRITY`) put through `scripts/config` and `make olddefconfig` against
the 7.3.5 tree with this recipe's patches applied, then copied back verbatim.
The edits are the same ones that separated the 7.2.9 `config` from
`linux-power9`'s:

- `CONFIG_LOCALVERSION="-v100"`
- `CONFIG_RUST` **off**, which takes `NOVA_CORE`, `DRM_NOVA` and every
  `RUST_*` option with it. Nothing in-tree may bind `10de:1db5`; `prepare()`
  fails the build if `RUST`, `NOVA_CORE`, `DRM_NOVA` or `DRM_NOUVEAU` comes
  back.
- `CONFIG_DRM_NOUVEAU` **off** (and its `DRM_GPUVM` select goes with it).
- `CONFIG_DRM_AST=m`. The AC922's only display is the BMC's AST2500.

Compared with `linux-power9-64k` 7.3.5 after its own `olddefconfig`, that is
the whole difference. Two things the 7.2.9 diff also showed are not choices:
`GCC_PLUGINS` and `CC_HAS_COUNTED_BY_PTR` were missing only because that file
came from an AlmaLinux toolchain, and `HAVE_RUST` is now selected by 7.3
itself. Four options differ from `linux-power9`'s *tracked* `config.64k` but
not from what it builds: `BLK_DEV_INTEGRITY=y`, `CRC64=y`, `CRC_T10DIF=y` and
`DM_AUDIT=y` are what `olddefconfig` derives from its `DM_INTEGRITY=m`.

`CONFIG_MODVERSIONS` stays off, as in `linux-power9` (where Rust forces it),
so the NVIDIA modules carry vermagic but no `__versions` CRCs.

## What has and has not been tested

On real hardware, an 8335-GTG with 4x V100-SXM2-32GB (2026-10-04), only the
**7.2.9** patch set, as kernel `7.2.9-npu` on its own config: all four GPUs
enumerate with NVLink up, CUDA across 2 and 4 GPUs, repeated
start / kill / restart of GPU jobs with memory returning to 0 MiB,
`lspci`/`nvtop` safe, ultra-turbo back, `nvidia-drm` loaded.

**7.3.5_v100-1 has not run on an AC922 or a V100.** What it has had, on .24
(2026-11-22):

- A real `makepkg` build under bq, in a side lane at the power9 floor. gandalf
  passes on an allowance: `vmlinuz` holds 451 ISA 3.1 encodings, all
  accounted for in `tools/isa-allow.tsv` (418 `pause_short` in
  `CPU_FTR_ARCH_31` feature-fixup alternatives, 29 pmem flush/sync forms that
  upstream issues on POWER8/9 as `dcbf`/`hwsync`, and 4 that are the AES
  `rcon` table). Modules and `-headers` are clean.
- `/var/tmp/k735-work/verify.sh` and `/var/tmp/sweep/pkg-zeroscan.py`: zstd
  intact, `-headers` host tools clean. The `vmlinuz` zero windows are the
  structural ones every 7.3.5 kernel here has (optprobe template, ftrace
  out-of-line stubs, `.rodata` alignment, the 1-byte `.dynstr`); the module
  `.toc` zero sectors are relocation targets.
- The packaged `.config` is this directory's `config`, byte for byte.
- The NVLink code is in the image: `pnv_npu2_map_lpar`,
  `pnv_pci_init_npu_phb` and the OPAL NPU wrappers are in `System.map`, and
  `Module.symvers` exports `pnv_pci_get_npu_dev`, `pnv_pci_get_gpu_dev`
  (plain), `pnv_npu2_map_lpar_dev`, `pnv_npu2_unmap_lpar_dev`,
  `opal_npu_init_context`, `opal_npu_destroy_context` (GPL), and
  `__vma_start_write` as a plain export.
- `nvidia-power9-v100` 535.216.03-2 built against this package's `-headers`;
  see its README for the symbol and vermagic checks.
- A QEMU TCG boot (`-machine powernv9`, 2 vCPUs, no KVM) with one `e1000e`
  behind PHB4 0, to a test init: uname `7.3.5-v100`, `cpufreq/boost` reads 1
  under QEMU's WOF emulation (`v100-0009`), `dm_crypt`, `dm_integrity`,
  `e1000e` (which probes and gets the bit-59 bypass on PHB4), `xfs` and `ast`
  load, `nvidia.ko` runs its init and returns `-ENODEV` ("No NVIDIA GPU
  found"), and the syscall/seccomp/signal checks pass. QEMU has no NPU2, so
  the NVLink paths themselves never run there, and `nvidia-uvm` cannot load
  without a GPU behind `nvidia.ko`.

Still to test on the AC922 with V100s: the same list as the 7.2.9 run above,
plus `0011` with the GPUs and with whatever else shares their PHBs.

The GPUs' 163 W power limit is set by hand, not a kernel or firmware cap:
raising it to 250 W (+53%) bought about 3-5%, not worth the power. An earlier version of this
README listed it as an unexplained known issue; it is not one.

## Known issues

- Model load to the cards looked somewhat slower than on 4.18. Not measured.
