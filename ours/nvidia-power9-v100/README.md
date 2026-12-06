# `nvidia-power9-v100`

NVIDIA 535.216.03 kernel modules (`nvidia`, `nvidia-uvm`, `nvidia-modeset`,
`nvidia-drm`, `nvidia-peermem`), prebuilt for `linux-power9-v100` and
installed to `/usr/lib/modules/<release>/extramodules/`.

Prebuilt rather than DKMS: the modules only work against the one kernel that
carries the NVLink patches, the three patches below are needed to build at
all on 7.x, and a DKMS build failing in a kernel transaction is exactly the
thing that should not happen on a box whose GPUs are its job.

- **Rebuild on every `linux-power9-v100` change** (bump `pkgrel`).
  535.216.03-3 is built for `linux-power9-v100` 7.3.8_v100 (release
  `7.3.8-v100`); `-2` was the 7.3.5 build and `-1` the 7.2.9 one. `_kernver` in the PKGBUILD pins
  `depends=` and `makedepends=` to that kernel version, and `build()` refuses
  headers for any other release, so the modules cannot be paired with a
  kernel they were not built for.
- Needs `nvidia-utils=535.216.03` — userspace and module versions must match
  or `nvidia-smi` refuses to talk to the driver. The top-level `nvidia-utils`
  recipe was bumped from 535.161.08 for this (and moved off the Debian
  tarball URL, which is gone, to NVIDIA's own `.run`).
- `provides=NVIDIA-MODULE`, conflicts with `nvidia-dkms`. `nvidia-dkms` from
  the `nvidia-utils` recipe ships **unpatched** source and will not build on
  `linux-power9-v100`.

## The patches

Against the `kernel/` directory of the pristine `.run`; each file's header has
the detail.

| | what | at 7.3.5 |
|---|---|---|
| `0001` | `nvidia-uvm` ATS on POWER9 without the in-kernel NPU2 context API: enable UVM's own mmu_notifier, invalidate on `.release`, bounded ATSD wait, and hold the mm for coprocessor teardown. The last part fixes the oops in process exit that left GPU memory allocated after every killed job. | unchanged. Its conftest probe for `pnv_npu2_destroy_pasid` now reads absent, because the kernel dropped `v100-0004`; that only removes an `extern` nothing calls |
| `0002` | Build system and core shims for Linux 7.x (lost `EXTRA_CFLAGS`, conftest dialect, renamed timer/irq helpers, `dma_map_ops.map_phys`). Not ppc64le specific. | unchanged; still sufficient for 7.3.5 |
| `0003` | `nvidia-drm` against the 7.2 DRM API (`drm_atomic_commit` rename and friends). Not ppc64le specific. | unchanged; `nvidia-drm` builds against 7.3.5's DRM as is |

These are three consolidated diffs, pristine source to the working tree. The
development history (patches `0001`-`0014`, including one that was wrong and its
replacement) is in `~/Development/V100-POWER9-KERNEL/driver/` and
`FORWARD-7.x.md` there.

`modules-load.d` loads `nvidia-drm` (with `modeset=0`, the default) so
`/dev/dri/card*` and the render nodes exist. `nvidia-uvm` is loaded by
`nvidia-utils`.

## What has and has not been tested

- The patched source is the tree that ran on `7.2.9-npu` on 2026-10-04
  (4x V100, see `ours/linux-power9-v100/README.md`).
- `nvidia-drm` with patch `0003` as it is now (including the `FOP_UNSIGNED_OFFSET` fix) was swapped in on the
  running `7.2.9-npu` system on 2026-10-05 with CUDA jobs live: it loads on all four GPUs, `/dev/dri/renderD128`
  opens, and the `drm_open_helper` warning the first version caused is gone. That is the whole test: nothing
  has rendered through it.

535.216.03-3, on .24 (2026-12-06), against `linux-power9-v100` 7.3.8_v100-1,
again none of it on V100 hardware. The same checks as -2 below, with the same
results: built under bq in the v100 side lane against the staged 7.3.8
`-headers`, gandalf and the zero-page scan clean, vermagic of all five
`7.3.8-v100 SMP preempt mod_unload patchable-function-entry relocatable`,
every undefined symbol resolved, no GPL-only symbol in `nvidia.ko` or
`nvidia-modeset.ko`, the same seven in `nvidia-uvm.ko`, and `nvidia.ko` and
`nvidia-uvm.ko` importing `pnv_pci_get_npu_dev`. Two things are new:

- `nvidia-uvm.ko` now also imports `__mm_reset_vma_seqcounts` (a plain
  export), which 7.3.6's mmap_lock change calls from the inline
  `vma_end_write_all()`. Checked against the 7.3.5 kernel instead, the same
  modules leave it unresolved and all five vermagics mismatch: a module built
  for one 7.3.x does not carry over to the next.
- The TCG boot (`-machine powernv9`) loads the -2 `nvidia.ko` first, which
  the kernel refuses with `-ENOEXEC` ("version magic '7.3.5-v100 ...' should
  be '7.3.8-v100 ...'"), then the -3 one, which runs its init and returns
  `-ENODEV` ("NVRM: No NVIDIA GPU found."). `cpufreq/boost` reads 1 there
  (`v100-0009`); `linux-power9` 7.3.8 reads 0 under the same QEMU.

535.216.03-2, on .24 (2026-11-22), none of it on V100 hardware:

- Built with `makepkg` under bq (side lane, power9 floor) against the staged
  `linux-power9-v100-headers` 7.3.5_v100-1, i.e. the installed `-headers`
  tree rather than a full kernel tree. All five modules link; modpost reports
  only the usual missing `MODULE_DESCRIPTION()`. gandalf, `verify.sh` and
  `pkg-zeroscan.py` are clean (the two `.toc` zero-sector notes are
  relocation targets, as in every module).
- vermagic of all five is `7.3.5-v100 SMP preempt mod_unload
  patchable-function-entry relocatable`, identical to the kernel's own
  modules. `CONFIG_MODVERSIONS` is off in the kernel, so there are no
  `__versions` sections to compare; instead every undefined symbol of every
  module resolves against the kernel's `Module.symvers` or a sibling
  module's exports. `nvidia.ko` and `nvidia-modeset.ko` (license `NVIDIA`)
  use no GPL-only symbol (`__vma_start_write` is a plain export thanks to
  `v100-0005`); `nvidia-uvm.ko` uses seven, which is what `v100-0006` exists
  for. The NVLink path is compiled in: `nvidia.ko` and `nvidia-uvm.ko`
  import `pnv_pci_get_npu_dev`.
- Under QEMU TCG (`-machine powernv9`), `nvidia.ko` loads far enough to run
  its init and returns `-ENODEV` ("NVRM: No NVIDIA GPU found."), so symbol
  resolution and the license checks pass at load time. Nothing else can be
  loaded there without a GPU.
- **Not** tested: any of it with V100s. The binary objects come from NVIDIA's
  `.run`, while the modules that ran on 2026-10-04 linked the objects from
  the RHEL 8 RPM packaging of the same version: same release, different
  files.
- **Not** tested: `modeset=1` and any real display use of `nvidia-drm`.
