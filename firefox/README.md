# firefox — ppc64le packaging notes

Downstream of Arch's [firefox PKGBUILD](https://gitlab.archlinux.org/archlinux/packaging/packages/firefox)
(162.0-1), with runlevel5's PowerPC series and our SpiderMonkey JIT
performance patches on top.

## Patch stack (applied in `source=()` order)

| Patches | From | What |
|---|---|---|
| `0001` | Arch | install under the remoting name |
| `0002` | Arch | aho-corasick 1.1.5. It fixes a crash on x86 CPUs without SSE4.1; kept so the vendored crate matches Arch |
| `0003`–`0035` | [runlevel5/firefox-ppc64](https://github.com/runlevel5/firefox-ppc64) | the ppc64 JIT, VSX/AltiVec paths (Skia, libwebp, libyuv, jxl, swizzles, SWGL, text scanning, string search), NSS acceleration gated on the target baseline, the Linux sandbox on ppc64 |
| `0036`–`0038` | ours | the ppc64 JIT performance series: roughly 2x JavaScript on POWER8 |
| `0039` | ours | regression test for the OSI-point fix, which is now in runlevel5's series |
| `hotfix-glibc-2.43`, `xlib-success` | T2 SDE, Arch POWER | portability fixes |
| `power8-jxl-simd-no-power9-tier.diff` | ours | baseline pool only: drop jxl_simd's POWER9 tier (see POWER8 below) |

### Where 0003–0035 come from

runlevel5 rebases one `ppc64` branch onto each release and does not keep a
per-release branch. The `FIREFOX_*_RELEASE_PPC64` tags mark Mozilla's release
commits, not the series. The 162.0 series is the branch as pushed on
2026-12-12, head `99af66c66807` = `FIREFOX_162_0_RELEASE` (`e1faf9f52600`)
+ 33 commits. A day later the branch had already moved off 162
(`16ffad711932` sits on a newer Mozilla base), so even this head came from
the push events. To refresh for a later release, take the branch head that
sits on that release's commit (for an older release, find it in the
repository's push events) and `git format-patch` the commits above it. A
blobless fetch (`git fetch --filter=blob:none --depth=40 origin <full sha>`)
gets a series in about 30 MB.

The 162 series has three commits the 161 one did not: the Skia VSX paths on
big-endian, and AltiVec tiers for Skia and libwebp (PowerPC 970). They are
written to leave little-endian alone, and on 162 that was checked at the
object level, at both `-mcpu=power8` and `-mcpu=power9`, with and without
them:

- the seven libwebp VSX kernels compile to identical code (with `NDEBUG`;
  without it only `assert()` line numbers move);
- of 14 Skia translation units (the two changed `.cpp` files, the four
  generic ones that include the changed `_opts` headers, and eight users of
  `SkVx.h`), the code differs only in four swizzles (`RGBA_to_rgbA`,
  `RGBA_to_bgrA`, `inverted_CMYK_to_RGB1`, `inverted_CMYK_to_BGR1`) and
  the two LCD16 blits. A differential harness that runs those six on 4000
  random cases (lengths 0-139, unaligned source and destination, extreme
  alphas and masks) gives bit-identical output with and without the
  commits. A one-constant change to either the swizzle or the LCD16 blend
  is caught (controls).

### 0036–0038: our JIT performance series

Measured by the POWER8 tester on 154: the load64 stanza as patchable
immediates (no `mflr`/`bcl` round trip per 64-bit constant), short forward
branches with veneers instead of 10-slot NOP padding (Ion code was 38-56%
NOPs), and codegen/call-path/bound-branch fixes. runlevel5 has not taken
them (only our `xsmindp` and OSI-point fixes, which are now in their series).
Each patch carries notes on its rebases. Three 160 changes needed real code,
not just conflict resolution:

- trap sites are `FaultingCodeRange`s, so all 28 use `flushPoolForTrapSite()`;
- 160 renumbered `JSValueType` (BigInt/String/Symbol above Object), so
  `branchTestPrimitive` is an equality test against the Object tag;
- the wasm trap-instruction summarizer is no longer debug-only in 160, and it
  did not know `lwax`, which 0038 emits for zero-offset `load32(BaseIndex)`:
  it is decoded as a Load32 now. Without that, wasm GC traps would be
  mishandled in release builds.

161 needed one conflict resolved: it emits `masm.indirectTarget()` before the
Ion and Baseline prologues, which 0038 rewrites. Three other changes merge
without a conflict, so check them again on the next rebase:

- `bindIndirectTarget()` binds labels at an explicit offset, so 0037's
  `bind(Label*, BufferOffset)` has to honour the offset it is given;
- the new tag-register tests (`branchTestGCThing`, `branchTestNullOrUndefined`)
  take the unsigned tag. 0038's signed tags must never leave the
  `branchTest*` functions that create them;
- POWER10 prefixed loads and stores have an 8-byte `FaultingCodeRange`
  (`PrefixedFaultingCodeRange`). The five indexed forms 0038 adds are 4 bytes.

162 needed one conflict resolved and took one hunk away. It moved the OSI
padding loop into `MacroAssembler::ensureNearCallPatchSpace()` with the
`NopSize()` step that 0038 used to add, so 0038 no longer touches
`CodeGenerator-shared.cpp`. The conflict is 162's new ARM64 test in the place
where 0038 adds its PPC64 bound-branch jsapi-test; both are kept. Also checked
against the 161-to-162 diff: `Imm64::value` is now `int64_t`, and every ppc64
use converts it or passes it through `ImmWord`; the Baseline/Ion script
sentinels 162 removes are not used here; there are no new trap sites and no
`JSValueType` change; and the three 161 items above are untouched.

Tested on 162.0 with standalone JS shells of exactly this tree, on POWER9:

- jit-test on the debug shell: 14662 passed, 0 failed and no timeouts, both
  natively and with `MOZ_PPC64_FORCE_POWER8=1`;
- jsapi-tests on the debug shell: 987 of 987, both ways;
- Octane 2.0 (total score), runlevel5's series alone against this tree, with
  the 161 shells run alternately with them under the same load: 12274 to
  18561 (+51%) with the POWER8 paths forced (mean of four runs; 161 gave
  12344 to 18710), and 13824 to 19068 (+38%) natively (mean of two; 161 gave
  13740 to 19010).

On 161.0 the same tests gave 14602 jit-tests passed, and Octane 12449 to
18910 (POWER8 paths) and 14069 to 19335 (native).

### 0039: the OSI-point regression test

Ion invalidation patches each active frame's OSI point (`PatchWrite_NearCall`).
On ppc64 the patch was a 40-byte load64 + mtctr + bctrl stanza, and
`generateEpilogue()` flushes the constant pool right after the epilogue,
which our call-path patch shortened to 24 bytes. That put the first pool
entry inside the patched window.

An invalidated frame still runs the code between its call's return and the
OSI point. After a generic cross-realm call that code restores the realm from
that first pool entry. So on POWER9 it stored the stanza's own `mtctr r16;
bctrl` (`0x4e8004217e0903a6`) in `cx->realm_`, and the tab crashed with
SIGSEGV `si_code` 3.

160.0.1-3 fixed this with one `bl`, as on arm and arm64. runlevel5's series
has had an equivalent change since 161, so we only carry the jit-test,
`ion/invalidate-osi-pool-realm.js`. It segfaulted the unpatched 160 opt shell
3/3.

## Dropped in 162.0-1

Three T2 SDE hotfixes that patch code no ppc64 build compiles. They came in
with the Arch POWER import, whose recipe also builds 32-bit PowerPC.

- `hotfix-gcc14.patch` casts in ffvpx's `av1dec.c` and `libdav1d.c`. On
  Linux, ffvpx builds its video decoders only for x86_64 and aarch64
  (`ffvpx()` in `toolkit/moz.configure`), so on ppc64 it is audio-only and
  neither file is compiled. The cast is to `AVContext *`, a type ffvpx does
  not declare, so it would not compile where those files are built either.
- `hotfix-ppc.patch` changes `xptcinvoke_ppc_linux.cpp`, which only the
  32-bit `ppc` target builds; ppc64 uses `xptcinvoke_ppc64_linux.cpp`.
- `hotfix-32bit.patch` drops the `MallocSizeOf` impls for 64-bit atomics in
  `wr_malloc_size_of`, for targets without `AtomicU64`. Every target here
  has it; Arch's x86_64 build compiles the same code unpatched.

`hotfix-glibc-2.43.patch` stays: glibc 2.44 here declares `SYS_SECCOMP` as an
enum constant, and the sandbox header's fallback `#define` would break it if
included first. `xlib-success.patch` also stays: 162's `nsXRemoteServer.cpp`
tests `X11Success`, so it looks unnecessary, but nothing here has shown that
by building without it.

## Dropped in 161.0-2

Both were T2 SDE changes to the sandbox's file allow-list, written for T2's
directory layout. The sandbox file rules are Mozilla's now, as in Arch.

- `sandbox-fonts.patch` removed content processes' read access to
  `/var/cache/fontconfig`, which is fontconfig's system cache here. The effect
  was not measured.
- `sandbox-x11.patch` added `/usr/X11/lib*`, which nothing here uses. It also
  no longer applies: 161 removed the socket process policy, so the hunk meant
  for it lands in the utility process policy and the last hunk fails.

## Dropped since 154.0.1-4

- `hotfix-ppc-not-power8.diff`: it stripped NSS's VSX AES/GHASH/SHA paths
  on every ppc64le build. runlevel5's series gates NSS acceleration on the
  target baseline properly, so ppc64le gets hardware crypto again.
- Our `0010` VSX string search: superseded by runlevel5's (a POWER9 fast
  path under `_ARCH_PWR9`, `vbpermq` on POWER8).
- `0002-Bug-2053518` (Rust oe-linux targets): upstream in 160.
- `hotfix-bigendian-no-fading`, `hotfix-be-image-formats`: big-endian only,
  covered by runlevel5's big-endian rendering work.

## mozconfig (`powerpc64le` case)

- Bundled NSS (`--with-system-nss` is off): runlevel5's NSS acceleration
  lives in the bundled copy.
- `--disable-crashreporter`, `--with-wasi-sysroot=/usr/share/wasi-sysroot`.
- No PGO or LTO on POWER: only x86_64 takes Arch's three-stage PGO build.

## POWER8

The JIT emits POWER8 (ISA 2.07) code unless the CPU reports POWER9; set
`MOZ_PPC64_FORCE_POWER8=1` to exercise the POWER8 paths on POWER9 hardware
(also `_POWER9`, `_POWER10`, `_970`). Compiled C++ follows the pool's `-mcpu`.

Not everything follows `-mcpu`, though. `0017` (the jxl_simd VSX backend)
compiles a second copy of every JPEG XL kernel under
`#[target_feature(enable = "power9-altivec,power9-vector")]`, and dispatches to
it when `is_powerpc64_feature_detected!("power9-vector")` reports true. That
copy is runtime-gated, so it never runs on POWER8. Even so, it put 32,033
ISA 3.0 instructions into the baseline build's libxul (154.0.1-4 had 214).

The baseline pool ships no POWER9 code at all, so `prepare()` applies
`power8-jxl-simd-no-power9-tier.diff` when the POWER8 drop-in exports
`_power8=1`. The diff deletes the Power9 arm of `simd_function_body_vsx!`, so
no ISA 3.0 instance is ever generated. With it, the baseline package scans
170, and every one of those is a known artifact:

- libxul and libsoftokn3: quad-precision forms with `v31,v31,v31` /
  `cr7,vNN,127` operands, which are jump-table data;
- libmozsqlite3: the same;
- freebl: 6 mixed forms with impossible operands, which are constant tables.

The POWER9 pool keeps the tier. A distribution that builds a single generic
ppc64le package probably wants to keep it too.

## Build

Natively, through bq (POWER9 pool) or `tools/build-ppc64le.sh` (baseline).
Never inside the POWERarm aarch64 sleeve.
