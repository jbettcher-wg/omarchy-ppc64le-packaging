# chromium 153 on ppc64le: POWER8 / POWER9 build toggle

**Status: POWER9 build verified working (2026-09-28).** Built and launched on the
AC922. `55987/55987`, zero failures, 2798s with a warm ccache (76.5% hits on the
retry). 38 Debian series patches + 3 local ppc64le patches + Arch's 20 apply with
55 hunks at offset and **0 fuzz, 0 FAILED, 0 `.rej`**. The resulting binary
carries 58,166 ISA 3.0 instructions against 63,689 ISA 2.07, which is the
positive check that `baseline-isa-3-0.patch` applied and `Force-baseline-POWER8`
was correctly skipped.

**The POWER8 build (`_power8_compat=1`) is unproven at 153.** It is the next
piece of work, and it belongs in the POWER8 VM, not here.

This was developed as a separate pkgbase (`chromium-153`) so the tested 151
recipe kept shipping, then promoted in place once it ran. bq derives pkgbase from
the *directory name* (`tools/closure.py:discover_recipes`) and refuses when two
directories claim one name, which is what made the parallel recipe possible; no
install path uses `$pkgname`, so the promotion moved nothing on disk.

## The toggle

`_power8_compat` produces both artifacts from one recipe instead of two
divergent forks. **The default in this tree is `0` (POWER9).**

```sh
makepkg -e                       # POWER9 / ISA 3.0 (default here)
_power8_compat=1 makepkg -e      # POWER8-legal
```

The policy: **source stays POWER8-compliant either way.** No POWER9-only
instruction is written into any source file. The difference is compiler flags
and which build-system feature gates get set — a POWER8 ISA floor with ISA 3.0
selected at build or runtime, the LuaJIT model.

## Which side is the well-trodden one — this inverted at 153

Both Debian and Fedora build ppc64le chromium at a **POWER8 baseline**: both
apply `third_party/0001-Force-baseline-POWER8-AltiVec-VSX-CPU-features-when-.patch`.
Fedora rawhide carries chromium 154 with `ExclusiveArch: x86_64 aarch64
ppc64le`, so ppc64le is a first-class build arch there, not a side port.

Nobody appears to ship a POWER9-baseline chromium. That means
`_power8_compat=1` is now the **upstream-identical** configuration, and our
default `_power8_compat=0` is the divergence. Scrutiny belongs on the POWER9
path, not on the Debian patches — those are load-bearing in two distributions'
production builds.

## Patch provenance: use the tag, not master

**159 uses r7, which is r6 with two patches rebased.** Upstream added i386 and
WebAssembly cases next to the ppc64 ones, so Debian's context no longer matched:
`sandbox/0001-sandbox-Enable-seccomp_bpf-for-ppc64.patch` (the IsSocketCall,
IsDeniedGetOrModifySocket, IsNetworkSocketInformation and recv/recvfrom guards
in `syscall_sets.cc`/`.h`, 4 hunks) and `third_party/skia-vsx-instructions.patch`
(the `SKRP_CPU_VSX` selection and the wide-stage ABI line in
`SkRasterPipeline_opts.h`, 2 hunks). Only those file sections were regenerated;
every other byte of both patches is Debian's. Debian still has no 157, 158 or
159 set: on 2026-12-14 master was at 156.0.8078.149-1. Every entry applies to
159.0.8154.58 on both lanes with no rejects. Built with the `tar` line below and
`--mtime='2026-12-14 00:00:00Z'`, `gzip -n9` (sha256 `ca678562…285d2152`).

The pregenerated libaom config in Debian's set was stale again at 159 (five
missing av1_rtcd.h functions, one removed aom_dsp_rtcd.h function, three new
aom_config keys). `ppc64le-libaom-rtcd-sync.patch` now makes the ppc64 headers
equal to linux/generic plus Debian's ppc setup lines, and replaces 158's
`ppc64le-libaom-calc-centroids-rtcd.patch`. libvpx matched; ffmpeg's ppc64
config is older than x64's, but every key it lacks is 0 on x64 and only read by
`#if`, and the keys only it has are no longer referenced.

Debian's regenerated XNNPACK `BUILD.gn` was stale too. 159's
unary-elementwise config calls `xnn_f16_vabs_ukernel__scalar_u4`, now in
`src/f16-vunary/gen/`, and no `_ppc64` target compiled it. The first build
failed after 5 h, at step 42699/56815, linking `v8_context_snapshot_generator`
(`undefined hidden symbol`). `ppc64le-xnnpack-f16-vunary.patch` adds
`f16-vunary_ppc64` and its `_standalone` twin with riscv64's sources. Across
all 389 XNNPACK objects of that build, this was the only referenced `xnn_`
symbol that none of them define. Two other riscv64 scalar files have no ppc64
target (`qs8-packw-x64c4-gemm-goi-scalar.c`, `x16-packw-x64-gemm-gio-scalar.c`),
but no ppc64 object references them. On each update, diff the scalar sources of
the `_riscv64` targets against the `_ppc64` ones before building.

**158 uses r6, which is r5 with one hunk rebased:** the
`!defined(ARCH_CPU_PPC64_FAMILY)` exclusion in crashpad's
`capture_context_test.cc` (a test we do not build), because upstream added an
arm64 condition to the same `#if`. Debian has no 157 or 158 set to take instead:
on 2026-11-29 master was on 156 and had reverted its 157 refresh (f5225f33).
Every entry applies to 158.0.8127.88 on both lanes with no rejects. Built with
the `tar` line below and `--mtime='2026-11-29 00:00:00Z'`, `gzip -n9`
(sha256 `d785aef8…a5f31dbc`).

**157 (r5) is the exception.** `chromium-ppc64le-patches-r5.tar.gz` is
`debian/patches/ppc64le` at salsa **commit
`2da61670e210461810681997ab3f26e59c2d5193`** (master, 2026-11-05, Debian's
UNRELEASED 157.0.8103.38-1), because Debian had not tagged a 157 and master was
the only 157 set. Its 40 series entries are the same as r4's and all apply to
157.0.8103.78 on both lanes with no rejects. Replace it with the tag's set once
one exists. Reproduce it as below, with the commit in place of the tag, and
`--mtime='2026-11-05 00:00:00Z'` (sha256 `5292d755…b492`).

The rest of this section is about r4 (153), and it is still the rule.

`chromium-ppc64le-patches-r4.tar.gz` was `debian/patches/ppc64le` at salsa tag
**`debian/153.0.8010.52-1`** — the exact upload Debian built on ppc64el. Refresh
from the tag matching `pkgver`, **never from master**: master tracks the next
release and does not apply. Verified — three patches from master (154-era) fail
against 153:

- `third_party/0002-regenerate-xnn-buildgn.patch` — hunks 2 and 6 FAILED
  (143k-line regenerated file; 154's xnnpack layout)
- `fixes/fix-rust-linking.patch` — hunk 2 FAILED (154 renamed
  `command`→`link_command` in both solink templates; 153's `solink_module` is
  still `command`)
- `third_party/0003-third_party-ffmpeg-Add-ppc64-generated-config.patch` —
  applies, but is 154's config

Reproducing the tarball:

```sh
curl -L "https://salsa.debian.org/chromium-team/chromium/-/archive/debian/153.0.8010.52-1/chromium-debian-153.0.8010.52-1.tar.gz?path=debian/patches/ppc64le"
# extract -> ppc64le-patches/, add debian-series = grep '^ppc64le/' series from the same tag
tar --sort=name --mtime='2026-09-18 00:00:00Z' --owner=0 --group=0 --numeric-owner \
    -cf - ppc64le-patches | gzip -n -9
```

Note r4's `debian-series` is pre-filtered to `ppc64le/` lines, unlike r1/r2
which carried Debian's entire series and relied on `prepare()` to filter.

## Our patches kept alongside Debian's

Debian now ships patches that look like duplicates of two we carry. They are
not — both were verified against the extracted 153 tree and both are kept:

- **`swiftshader-ppc-xcoff-baseclasses.patch` — kept; Debian's is a no-op
  here.** Debian's `third_party/0001-swiftshader-fix-build.patch` edits
  `third_party/swiftshader/third_party/llvm-16.0/BUILD.gn`. Stock 153
  `src/Reactor/BUILD.gn:310` hardcodes `llvm_dir = "../../third_party/llvm-10.0"`,
  so llvm-16.0 is never loaded — Debian reaches it only because their non-ppc
  series carries `debianization/swiftshader-use-llvm-16.patch`. llvm-10.0's
  `swiftshader_llvm_ppc` still lacks `MCAsmInfoXCOFF.cpp`. Debian's is skipped.
- **`chromium-151-dawn-cipd-add-ppc64le.patch` — kept; different failure.**
  Debian's `dawn-fix-ppc64le-detection.patch` reorders `__PPC__`/`__PPC64__` in
  `src/utils/platform.h`. Ours fixes `tools/python/cipd_deps.py`, which in stock
  153 still raises `ValueError('Unable to determine architecture')` on ppc64le
  and is called by `tools/generate-sources-gn.py` to locate go. Both apply.

## Deliberate skips

Recorded in a `_skip` array in `prepare()`, with the reason printed at apply time.

| Patch | Why |
|---|---|
| `third_party/0001-Force-baseline-POWER8-AltiVec-VSX-...` | POWER9 build; applied when `_power8_compat=1` |
| `third_party/0001-swiftshader-fix-build.patch` | stock builds swiftshader against llvm-10.0, not llvm-16.0 |
| `webrtc/Rtc_base-system-arch.h-PPC.patch` | **dead code.** Stock 153 `rtc_base/system/arch.h` already has an `#elif defined(__PPC__)` branch deriving 64-bit/endianness from `__PPC64__`/`__LITTLE_ENDIAN__` (both clang-defined, checked with `-dM`). Debian's hunk lands *inside* the `#if defined(__MIPSEL__)` block, unreachable on every arch, and `WEBRTC_ARCH_PPC_FAMILY` has zero users in `third_party/webrtc` |

## Patches that are required, contrary to appearances

- **`workarounds/HACK-debian-clang-disable-{base,pa}-musttail.patch` — required,
  and not Debian-specific.** Tested on Arch clang 22.1.8 / ppc64le:
  `[[clang::musttail]]` is a hard error — "external calls cannot be tail called
  on PPC", "indirect calls cannot be tail called on PPC" — at -O0 and -O2, with
  and without `-fPIC`, with and without `-mcpu=power9`.
  `allocator_shim_default_dispatch_to_partition_alloc.cc` has 20+
  `PA_MUSTTAIL return delegate->fn(...)` indirect calls, so the build fails
  without these. Fedora ships them too. Skia's `SK_HAS_MUSTTAIL` already
  excludes `SK_CPU_PPC` on its own.
- **`v8/0001-Enable-ppc64-pointer-compression.patch` — kept.** Sets only the
  `v8_enable_pointer_compression` default in `v8/gni/v8.gni`; touches no ISA
  flag. 153's `v8/BUILD.gn` asserts ppc64 is a supported shared-cage arch. The
  shipped 151 browser was built with this heap layout, so *removing* it would be
  the behavioural change. Debian and Fedora both ship it.

## Dropped upstream: v8 trap instructions

`v8/0002-Add-ppc64-trap-instructions.patch` was in r1/r2 and is gone from r4.
Not a regression — V8 absorbed it. Stock 153
`v8/src/base/immediate-crash.h:78` has `#elif V8_HOST_ARCH_PPC64` with AIX and
non-AIX trap encodings. Without either, the `#else` fallback is
`__builtin_trap()`, which still crashes correctly but with less precise reports.

## The POWER9 divergence, re-verified for 153

- **The awk hunk-strip on `baseline-isa-3-0.patch` is still correct and still
  necessary.** `v8/BUILD.gn:1752` reads
  `} else if (!v8_target_is_simulator) { cflags += [ "-mcpu=pwr9" ] }`. The
  `if (current_os == "linux") { "-mcpu=power8" ...` context that the patch's v8
  hunk edits exists *only* if Force-baseline inserted it, so with Force-baseline
  skipped the hunk has nothing to match. After patching, the ppc64 block holds
  only `-mcpu=power5+` (aix) and `-mcpu=pwr9`.
- **Nothing else depends on Force-baseline's hunks.** Only three series patches
  touch `v8/BUILD.gn` or `v8/gni`: Force-baseline, pointer-compression
  (different file), and baseline-isa-3-0 (hunk stripped). No other patch has
  `-mcpu=power8` in its context.
- **`baseline-isa-3-0` grew from 3 hunks to 7, and the skia layout moved.**
  `skia-vsx-instructions.patch` now writes `-mcpu=power8` at *three* sites —
  `skia/BUILD.gn` (new `skia_opts_vsx`), `third_party/skia/BUILD.gn`
  (`opts("vsx")`), and `third_party/skia/gn/skia/BUILD.gn` (`config("default")`)
  — and adds skia's `xvcvhpsp`/`xvcvsphp` half-float paths behind `#elif 0`.
  `baseline-isa-3-0` bumps all three to power9 and enables the half-float block.
  Both intrinsics were run on this POWER9 under clang `-mcpu=power9`: correct
  results, real `xvcvhpsp`/`xvcvsphp` emitted. The `_power8_compat=1` skia sed
  now covers `skia/BUILD.gn` as well — the 151 version missed it, which is how
  POWER8-legality came to depend on the build host's makepkg.conf.
- **POWER8 machinery confirmed gated off in the default build**, by inspecting
  the tree makepkg produced: no `-mcpu=power8` in any GN file except
  `build/config/aix`; Force-baseline skipped; loadpc not applied (reverse dry-run
  fails); skia sed not run; six `-mcpu=power9` sites present.

## gn: the git-gn step is gone

The 151 recipe built gn from a pinned commit because Arch POWER's gn was 0.2324.
Dropped: 153's `DEPS` pins gn `e8a8e093` (2026-08-13) and the pool's
`gn 0.2484.27a549cc` (2026-07-21) is a direct ancestor 33 commits behind — all
starlark, `gn edit` and test-framework work. `gn gen` with the pool gn succeeds
against the full `build()` flag set.

## Traps

- **`LC_ALL` must be set when running makepkg by hand over ssh.** ssh sessions
  have `LANG` unset, and 153 ships
  `third_party/vulkan-loader/src/tests/framework/icd/export_definitions/🌋.def`,
  so extraction dies with `bsdtar: Pathname can't be converted from UTF-8 to
  current locale`. bq exports `LANG`/`LC_ALL=C.UTF-8` (`tools/bq.py`), so builds
  through bq are unaffected.
- Arch generates its sha256sums with `_manual_clone=1`, so their `array[0]` is
  the `fetch-chromium-release` script's hash. We keep `_manual_clone=0` (the
  153 lite tarball exists, 1.7 GiB, sha
  `ed6fcbf913f12f97c619616b35fa8b56f6e61c53bdbf00cbb0e7ef839a39844a`, verified
  against Google's published `.hashes`) and keep Arch's value only inside the
  `_manual_clone` override.

## Unproven

Not compiled. Areas checked only statically: xnnpack ppc64 (all 274 `_ppc64`
targets and 982 source references exist in 153), the highway unbundle on
ppc64le (`build/linux/unbundle/highway.gn` present; system 1.4.0 matches
bundled 1.4.0), and Arch's crubit/iamf/typescript patches, which Arch has only
tested on x86.
