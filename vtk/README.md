# `vtk`

Arch's recipe at the **9.7.2-4** tag, with five ppc64le changes. pkgrel is
Arch's plus `.1`.

## What we change

| change | why |
|---|---|
| `java-environment=11` → `jdk11-openjdk` | bq stages no virtual makedepends. Naming the JDK also makes bq set `/usr/lib/jvm/default` to Java 11 in the sysroot, which `JAVA_HOME=/usr/lib/jvm/default` in `build()` relies on. |
| fast_float's version read from `FastFloatConfigVersion.cmake` | Arch's `pacman -Q fast_float` reads the host's package db. A bq sysroot stages fast_float without installing it, so the query printed "package 'fast_float' was not found" and the version requirement became empty. The recipe stops if the lookup comes back empty. |
| `onnxruntime` commented out of makedepends, `-DVTK_MODULE_ENABLE_VTK_FiltersONNX=NO` | onnxruntime is not built for ppc64le yet. Its CPU flavour needs cpuinfo, onednn, dlpack and safeint, none of which we ship yet, and Arch's recipe builds CUDA and ROCm flavours that need restricting to x86_64. It only serves `libvtkFiltersONNX.so`. Restore both lines once onnxruntime is in the pools. |
| `wordcloud-constexpr-long-double.patch` | `vtkWordCloud.cxx` folds a `long double` pi into a `constexpr double`. Our `long double` is IBM double-double, which GCC does not evaluate in constant expressions, so the file does not compile. The patch declares pi as a `double`; the step it computes is bit-identical (checked at run time on .24). Written as a format-patch for upstream. |
| `package()` moves the JNI libraries out of `usr/lib/java/vtk-Linux-ppc64le` | VTK names that directory after `CMAKE_SYSTEM_PROCESSOR` (`uname -m`), which is `ppc64le`; Arch's recipe uses `vtk-Linux-${CARCH}`, which is `powerpc64le` here. The first full build of 9.7.2-4.1 compiled and then failed in `package()` on that `mv`. On x86_64 the two names agree. |

`VTK_BUILD_ALL_MODULES=ON` would otherwise try FiltersONNX and fail at its
`find_package(onnxruntime)`.

## What we no longer change (dropped at 9.7.2)

- **Qt 5 → Qt 6**: Arch's recipe is on Qt 6 itself now.
- **GDAL 3.13 `CSLConstList`**: VTK 9.7 handles it upstream, behind a GDAL
  version check, at both `GDALGetMetadata` call sites in
  `IO/GDAL/vtkGDALRasterReader.cxx`.
- **anari-sdk and viskores switched off**: both are imported from Arch and
  built (`anari-sdk/`, `viskores/`), so `RenderingAnari`, the Viskores
  accelerators, `fides` and `IOFides` are on, as in Arch.
- **Java wrapping off**: `jdk11-openjdk` exists for ppc64le, so `vtk.jar` and
  the `vtk-Linux-$CARCH` JNI libraries are built and installed as in Arch.

OSPRay and OpenImageDenoise ray tracing stay on, as in Arch; the OSPRay
stack is our port (`ospray/`, `ispc/`).

## Build order

`vtk` makedepends `opencascade`, and `opencascade` links `vtk` (Arch notes the
cycle at the top of the PKGBUILD). Build `anari-sdk` and `viskores` first, then
`vtk` against the pool's opencascade, then `opencascade` (pkgrel bump) against
the new vtk, then the other consumers. The soname stays `libvtk*.so.1` across
9.5 → 9.7 while the ABI changes, so consumers need rebuilding even though
nothing refuses to install.
