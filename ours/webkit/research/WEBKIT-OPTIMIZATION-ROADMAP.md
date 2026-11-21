# WebKitGTK / BigIron `ppc64le` Benchmark Optimization Roadmap

**Status:** 2026-11-21 · Patch set `0003` (v2) – `0011` staged into [`ours/webkit2gtk-4.1/PKGBUILD`](../../../webkit2gtk-4.1/PKGBUILD) & [`ours/webkitgtk-6.0/PKGBUILD`](../../../webkitgtk-6.0/PKGBUILD) (`2.54.3-4`)  
**Related Docs:** [`WEBKIT-ON-POWER.md`](./WEBKIT-ON-POWER.md) · [`64K-PAGES-AND-LIBPAS.md`](./64K-PAGES-AND-LIBPAS.md) · [`SKIA-VSX-SCOPING.md`](./SKIA-VSX-SCOPING.md)  
**Implemented & Verified Patch Series (`webkitgtk-2.54.3-4`, POWER8 ISA 2.07 floor):**
- [`0003-skia-ppc64le-vsx-cpu-raster.patch`](./0003-skia-ppc64le-vsx-cpu-raster.patch) — Skia VSX/AltiVec CPU raster, `SkBlitRow_D32`, `SkOpts`, `SkVx`, gradient lookup & `skcms` VSX paths (33/33 oracle suites `maxdiff=0`, `isa30_delta=0`, up to `4.56x` gradient & `3.22x` blit).
- [`0004-webkit-gstreamer-range-200-fallback.patch`](./0004-webkit-gstreamer-range-200-fallback.patch) — Fixes HTTP `Range:` -> `200 OK` fallback in `WebKitWebSrcGStreamer` (fixes Cloudflare R2 audio like `omarchy.org` MP3).
- [`0005-wtf-ppc64le-vsx-simd-strings.patch`](./0005-wtf-ppc64le-vsx-simd-strings.patch) — `WTF::SIMD` (`vec_vbpermq` bitmasks), `StringCommon` (`equal` word-path, `Latin1<->char16_t`), `FastCharacterComparison`.
- [`0006-wtf-jsc-ppc64le-atomics-cacheline.patch`](./0006-wtf-jsc-ppc64le-atomics-cacheline.patch) — `WTF::Atomics` Power ISA `lwsync` / `xor` dependency fences, `JSC_CACHE_LINE_SIZE = 128`, `ConcurrentGC = true`.
- [`0007-jsc-ppc64le-yarr-jit-flags-and-extended-addr.patch`](./0007-jsc-ppc64le-yarr-jit-flags-and-extended-addr.patch) — Enables `YARR_JIT_ALL_PARENS_EXPRESSIONS`, `YARR_JIT_BACKREFERENCES`, `YARR_JIT_UNICODE_EXPRESSIONS`, `YARR_JIT_REGEXP_TEST_INLINE`, plus `load16(ExtendedAddress)` scale fix.
- [`0008-jsc-ppc64le-b3-air-codegen.patch`](./0008-jsc-ppc64le-b3-air-codegen.patch) — `MacroAssemblerPPC64` (`zeroExtend32ToWord` shift-by-0, no redundant `maskLow32` after `slwi`/`srwi`, contiguous `rlwinm` masks, `hasISA30()`-gated `mod32`/`uMod32`/`mod64`/`uMod64`), `AirOpcode` (`Tmp, Imm, Tmp` shifts, `BitImm` masks, `VectorSwizzle2`), `testPPC64Piece4B`.
- [`0009-webcore-skia-compositor-opt.patch`](./0009-webcore-skia-compositor-opt.patch) — `SkiaCompositingLayer` `skgpu::Budgeted::kYes` + drop redundant `grContext->flush()` per pass; compose consecutive CSS color filters in `SkiaCompositingLayerFilters`.
- [`0010-webcore-skia-svg-filter-appliers.patch`](./0010-webcore-skia-svg-filter-appliers.patch) — Native Skia SVG filter appliers for arithmetic `FEComposite` and erode/dilate `FEMorphology`.
- [`0011-webcore-simd-image-decoders.patch`](./0011-webcore-simd-image-decoders.patch) — VSX `PNGImageDecoder` RGBA/RGB row packing (`5.67x` RGB, `+34%` RGBA, `maxdiff=0`, `isa30_delta=0`) and direct `MODE_bgrA`/`MODE_BGRA` fast-path in `WEBPImageDecoder`.
- **Toolchain & Allocator Flags (`PKGBUILD` `build()`):** `-mcpu=power8 -mtune=power9 -fomit-frame-pointer -DUSE_CXX_STDLIB_ASSERTIONS=OFF -U_GLIBCXX_ASSERTIONS` + `USE_MIMALLOC=ON`.

## Measured JetStream2 Gains (`jsc` CLI, Interleaved `numactl --cpunodebind=0 --membind=0`)

- **Shipped `webkitgtk-6.0 2.54.3-1` `/usr/lib/webkitgtk-6.0/jsc`:** `81.135` (6-test subset: `tsf-wasm: 28.028`, `tagcloud-SP: 85.403`, `regexp: 141.053`, `quicksort-wasm: 177.332`, `gcc-loops-wasm: 19.958`, `crypto: 238.726`)
- **`0005`–`0008` + flags + `mimalloc` (`MIMALLOC_ALLOW_THP=0`):** **`113.788` (`+40.2%`)** (`tsf-wasm: 31.062`, `tagcloud-SP: 166.743`, `regexp: 193.135`, `quicksort-wasm: 196.116`, `gcc-loops-wasm: 23.215`, `crypto: 476.594`)
- **Full 64-test JetStream2 (`sysmalloc`, pre-flags/mimalloc):** Baseline `91.215` -> `0005`–`0008` `99.862` (`+9.5%`)

---

## Deferred Follow-Up Workstreams (Post-`2.54.3-4` Rebuild)

- **`ENABLE_CSS_SELECTOR_JIT` (`Source/WebCore/cssjit/`):** Audited 5 `#if`/`#error` locations (`FunctionCall.h`, `RegisterAllocator.h`, `StackAllocator.h`, `SelectorCompiler.cpp`); needs ELFv2 caller/callee register verification before enabling.
- **`VMEntryRecord` Register Expansion / `fmadd`/`fmsub` Air opcodes / `-mminimal-toc` -> `-mcmodel=medium` + `--multi-toc`:** Candidate next-wave JSC & link-time wins.
- **Selective LTO (`bmalloc`/`WTF`/`JSC`) & GCC PGO** once `-g1`/link memory budget is profiled under full WebKitGTK builds.
- **`SkiaCompositingLayer` `resolveBackdropDamage` + cached backdrop `SkImage` & `PathSkia::add(PathEllipse)`:** Remaining WebCore compositor polish beyond `0009`.

---

## Baseline Scores Measured on Shipped `webkitgtk-6.0 2.54.3-3` (`omarchy-power9`)

- **Speedometer 2.0 (3 iterations, headless Weston `1024×800`):** `130.1 runs/min`
- **JetStream2 JS/RegExp/ML subset (`jsc` CLI):** `191.213` (`richards: 245.740`, `regexp: 143.524`, `ML: 43.919`, `hash-map: 242.931`, `delta-blue: 419.408`, `Basic: 309.694`)
- **JetStream2 Wasm subset (`jsc` CLI):** `71.354` (`tsf-wasm: 29.184`, `richards-wasm: 100.974`, `quicksort-wasm: 495.074`, `HashSet-wasm: 57.369`, `gcc-loops-wasm: 22.099`)

---

## Workstream 1 — Microbenchmarkable SIMD & Raster Pieces (Standalone Harness First)

1. **`WTF::SIMD` / `SIMDe` Scalar-Loop Elimination (`SIMDHelpers.h`, `StringCommon.{h,cpp}`, `FastCharacterComparison.h`):**
   - `Source/WTF/wtf/SIMDHelpers.h:401-584` (`isNonZero`, `findFirstNonZeroIndex`, `findLastNonZeroIndex`) has `#if CPU(X86_64)` and `#else` calling `simde_vmaxvq_*` / `simde_vminvq_*`, which expand to **16–64-iteration scalar C loops** in `Source/WTF/wtf/simde/arm/neon.h` on `ppc64le` — hitting `HTMLDocumentParserFastPath`, CSS tokenization, and `URLParser`.
   - `Source/WTF/wtf/text/StringCommon.h:115, 320, 466` excludes `CPU(PPC64LE)` from fast unaligned word `equal()`, `Latin1 <-> char16_t` SIMD compare, `equalIgnoringASCIICaseWithLength`, and `find8NonASCII` (`StringImpl.h:1497`).
   - **Action:** Prototype & microbenchmark POWER8 `<altivec.h>` (`vec_vbpermq` bitmasks + `vec_unpack`) in a standalone `WTF` test harness.

2. **Remaining Skia & `skcms` VSX Gaps Beyond `0003`:**
   - `SkRasterPipeline_opts.h`: `lowp::cast<I32,I16>` + `lowp::scaled_mult` (used 12× per chunk in `lowp::bilerp_clamp_8888`), plus `gradient_lookup` (`stopCount <= 4/8` via `vec_xl`/`vec_perm` instead of 8× scalar `gather`).
   - `Source/ThirdParty/skia/src/core/SkBlitRow_D32.cpp`: `blit_row_s32_blend` & `blit_row_s32a_blend` are scalar on PPC64LE.
   - `Source/ThirdParty/skia/src/core/SkVx.h:634-640`: GCC skips `#if defined(__clang__)` in `skvx::cast<D>(Vec<N,S>)`, causing scalar loops in `SkBlurEngine` and `half <-> float`.
   - `Source/ThirdParty/skia/modules/skcms/src/Transform_inl.h:218-243, 373-435`: VSX `min_`/`max_`/`floor_` + `load_3`/`store_3`/`load_4`/`store_4`.
   - **Action:** Microbenchmark in `/var/tmp/skia-vsx-bench/` against the scalar oracle, verify `isa30` scan = `0`, and fold verified wins into `0003`.

---

## Workstream 2 — JavaScriptCore / PPC64 JIT & Runtime (JetStream 2/3, Speedometer)

1. **`WTF/wtf/Atomics.h` Over-Fencing & `JSC_CACHE_LINE_SIZE = 128` + Concurrent GC (`High Impact`):**
   - `Atomics.h:294-316, 372-450` currently emits heavyweight **`sync`** (`hwsync`) for `loadLoadFence`, `loadStoreFence`, `storeStoreFence`, `crossModifyingCodeFence`, and `Dependency::fence`/`loadAndFence`.
   - Switching to Power ISA `lwsync` / `isync` / `xor r,r,r` dependency fences + setting `JSC_CACHE_LINE_SIZE = 128` (`CPU.h:200`) + auditing `Options::useConcurrentGC()` (`Options.cpp:839-842`) removes cross-core stalls on every barrier and butterfly load.
2. **Enable Already-Wired `YarrJIT` Features & 16-Byte VSX Boyer-Moore Scan:**
   - `PlatformEnable.h:760, 997-1003` and `YarrJIT.cpp:8569-9055, 10229`: `ALL_PARENS_EXPRESSIONS`, `BACKREFERENCES`, `UNICODE_EXPRESSIONS` already have register allocations in `YarrJITRegisters.h:145-190` but are gated off for `PPC64LE`; `REGEXP_TEST_INLINE` and `canUseVectorScan()` (implementable with POWER8 `vbpermq`/`vperm`) are also off.
3. **B3 / Air & `MacroAssemblerPPC64.h` Codegen Improvements:**
   - Extend `VMEntryRecord` (`RegisterSet.cpp:1723`, `GPRInfo.h`, `FPRInfo.h`) to expose `r25-r28` and `f26-f31` (`+10` Air registers).
   - Tag `Shift Imm` (`Tmp, Imm, Tmp`), `BitImm`, and `MultiplyAdd/Sub/Neg` (`fmadd`/`fmsub`/`fnmsub`) in `AirOpcode.opcodes`; relax `Arg::isValidAddrForm` (`AirArg.h:669`) from 4-byte align on all opcodes to DS-form only; emit ISA 3.0 `modsd`/`moduw` (`hasISA30()`) in `B3LowerMacros.cpp`.
   - `MacroAssemblerPPC64.h`: full `rlwinm`/`rldic` bitmasks in `tryAndImmediate64`, drop redundant `clrldi` after zero-extending 16-bit ops, ISA 3.0 `addo.` + `mcrxrx` overflow (`hasISA30()`), reduce `emitIndirectCall` TOC reloads on internal thunks, Wasm `addSIMDShuffle` single `vperm`.
4. **`WebCore/cssjit` (`ENABLE_CSS_SELECTOR_JIT`) & `PlatformEnable.h`:**
   - Enable JIT CSS selector compilation on `CPU(PPC64LE)` (`Source/WebCore/cssjit/`).

---

## Workstream 3 — WebCore Skia Compositor, SVG/Canvas Filters & Image Decoders (MotionMark, `omarchy.org`)

1. **`SkiaCompositingLayer.cpp` & `SkiaCompositingLayerFilters.cpp` (`omarchy.org` >100% CPU & `backdrop-filter`):**
   - Switch `paintWithIntermediateSurface` (`:1215`) and `maskImage` (`:1179`) from `skgpu::Budgeted::kNo` to `kYes`; drop redundant per-pass `grContext->flushAndSubmit(...)` (`:1191, :1235`).
   - Compose consecutive CSS color filters via `SkColorFilters::Compose` so `asAColorFilter()` succeeds inline without intermediate FBOs.
   - Fix `resolveBackdropDamage` (`:360-380`) so layers above a backdrop do not force full backdrop subtree repaints; add blur `cropRect` (`SkiaCompositingLayerFilters.cpp:76`) + cross-frame cached backdrop `SkImage`.
   - Confirm `!context.paintingBackdropForLayer` (`2.55.0`) recursion fix (`SkiaCompositingLayer.cpp:1327`) is carried in `2.54.3`.
2. **SVG/Canvas Filters & `PathSkia`:**
   - Add native `SkImageFilters` Skia appliers for `FEBlend`, `FEComposite`, `FEOffset`, `FEFlood`, `FEMorphology` (avoiding software pixel-buffer readbacks).
   - Fix `PathSkia::add(PathEllipse)` (`PathSkia.cpp:193-199`) inverse-transforming the entire accumulated path; avoid scratch `SkSurfaces::Null(1,1)` in `strokeBoundingRect`.
3. **WebP & PNG Image Decoders:**
   - Output `MODE_bgrA`/`MODE_BGRA` directly from `libwebp` when non-blending (`WEBPImageDecoder.cpp:193`) and batch-swizzle PNG rows via `SkOpts` (`PNGImageDecoder.cpp:546-562`).

---

## Workstream 4 — Compiler Flags, Allocator & PGO (`PKGBUILD` + CMake)

1. **`-fomit-frame-pointer`** (`33,845` eliminated FP setups in JSC alone).
2. **Test removing global `-mminimal-toc`** (`306,583` `r30` spills in `libwebkitgtk`, `69,620` in `libjavascriptcoregtk`; ELFv2 `-mcmodel=medium` + `--multi-toc` verified on binutils `2.47`).
3. **`-mtune=power9` on `-mcpu=power8` baseline pool** (POWER8 ISA 2.07 floor + POWER9 pipeline scheduling).
4. **`USE_CXX_STDLIB_ASSERTIONS=OFF` / selective `_GLIBCXX_ASSERTIONS` removal** (`7,689` assert calls in JSC; `3.5x`–`15.5x` measured C++ loop speedup where bounds checks blocked VSX vectorization).
5. **Collapse 2-hop `WTF::fastMalloc` -> `mi_malloc`** (`14.53 -> 8.73 ns/pair`, `-40%` latency) via scoped LTO across `bmalloc/mimalloc-obj + WTF + JSC` or direct inline fast-path in `FastMalloc.cpp`.
6. **GCC PGO** (`-fprofile-generate` trained under headless Speedometer + MotionMark with `WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1` -> `-fprofile-use`).
