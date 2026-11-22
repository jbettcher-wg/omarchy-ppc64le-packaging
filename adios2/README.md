# `adios2`

Arch's recipe, with CUDA limited to x86_64.

Arch builds ADIOS2 with `-DADIOS2_USE_CUDA=ON`, `cuda` in `makedepends` and
`CMAKE_CUDA_ARCHITECTURES` up to sm_121. The only ppc64le CUDA is our 12.4.1
(NVIDIA's last ppc64le release), which cannot target sm_100 and newer. Its nvcc
also needs gcc13 as host compiler, as nccl does. So on ppc64le
`-DADIOS2_USE_CUDA=OFF`, and the `CMAKE_CUDA_*` knobs and `cuda` makedepend
apply to x86_64 only. Enabling CUDA here would need the arch list cut to
sm_75-sm_90 plus `NVCC_CCBIN=/usr/bin/g++-13`. That is a separate decision.

The Python bindings follow Arch again (2026-11-22, openssl 4 wave). They were
off because nanobind's cmake config needs `tsl-robin-map`, which no ppc64le
repo had. Now our tree builds `robin-map`, nanobind 3.1.0 is in both pools,
and `python-mpi4py` builds here too.

## Why it is in our repo at all

`vtk`'s `IOADIOS2` module needs it. Arch POWER's `adios2` could not be
staged, because its `mgard` pins a protobuf soname our repo had moved past.
Building `adios2` into our repo sidesteps that: `stage-deps` stages our own
packages directly, without resolving them through pacman.
