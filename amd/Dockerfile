# Fortran toolchain, AMD: amdflang from the AFAR drop (AMD's flang as Thera runs it: TheRock, ROCm), the Open MPI and
# HDF5 built by it, the tools of the projects' CI. The versions are build arguments, all from versions.env (the drop is
# the one CI-only pin: WSL does not have it), and checked inside the image at build time; the recipes shared with the
# other vendors are the scripts of common/:
#
#   scripts/build.sh amd lite    # amdflang, amdclang/amdclang++ (the C side) and the tools
#   scripts/build.sh amd full    # + Open MPI and HDF5 (parallel, Fortran, static, deflate) built by them, FFTW 3, LZ4, LZMA
#   scripts/build.sh amd gui     # + X11/Wayland development headers, Xvfb, Mesa
#
# Compile and CPU runs only: the hosted runners have no GPU. Of the drop (a whole ROCm, every GPU target) the image
# keeps the LLVM toolchain with its OpenMP offload runtime and device libraries, and the HIP/HSA runtime libraries that
# OpenMP offload links (-lamdhip64): offload code compiles and links for any target, without running.

ARG UBUNTU

# ------------------------------------------------------------------------------------------------------------- tools
FROM ubuntu:${UBUNTU} AS cmake
ARG CMAKE
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY common/install-tools.sh /tmp/install-tools.sh
RUN /tmp/install-tools.sh cmake

FROM ubuntu:${UBUNTU} AS tools
ARG NINJA
ARG NODE
ARG FPM
ARG SHELLCHECK
ARG FISH
ARG PWSH
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl unzip xz-utils \
 && rm -rf /var/lib/apt/lists/*
COPY common/install-tools.sh /tmp/install-tools.sh
RUN /tmp/install-tools.sh tools

# -------------------------------------------------------------------------------------------------------------- afar
# the drop, md5-checked (AMD's release notes), extracted and trimmed in one layer. The tarball stays in a cache mount:
# a local rebuild does not download its 11.7 GB again, and it never enters a layer (CI starts with an empty mount)
FROM ubuntu:${UBUNTU} AS afar
ARG AFAR
ARG AFAR_BUILD
ARG AFAR_MD5
COPY common/install-base.sh /opt/toolchain/install-base.sh
COPY amd/afar-trim.sh /opt/toolchain/afar-trim.sh
RUN --mount=type=cache,id=afar-drop,target=/var/cache/afar,sharing=locked \
    /opt/toolchain/install-base.sh lite \
 && export DEBIAN_FRONTEND=noninteractive \
 && apt-get update && apt-get install -y --no-install-recommends lbzip2 binutils libc6-dev libgcc-13-dev libstdc++-13-dev \
 && rm -rf /var/lib/apt/lists/* \
 && drop=therock-afar-${AFAR}-${AFAR_BUILD} \
 && f=/var/cache/afar/$drop.tar.bz2 \
 && if ! echo "$AFAR_MD5  $f" | md5sum -c --status 2>/dev/null; then \
      rm -f "$f" && curl -fL --retry 5 --retry-all-errors --retry-delay 3 --no-progress-meter -o "$f" "https://repo.radeon.com/rocm/misc/flang/$drop.tar.bz2" \
      && echo "$AFAR_MD5  $f" | md5sum -c; fi \
 && /opt/toolchain/afar-trim.sh "$f" /opt/afar

# the environment Thera's rocm-afar-drop module sets (no CI step loads one); the drop's tools are found through
# lib/llvm/bin, its libraries through their RUNPATHs (the HIP runtime, for programs linked with -lamdhip64, through
# LD_LIBRARY_PATH)
ENV AFAR_ROOT=/opt/afar \
    ROCM_PATH=/opt/afar
ENV PATH=${AFAR_ROOT}/lib/llvm/bin:${PATH} \
    LD_LIBRARY_PATH=${AFAR_ROOT}/lib/llvm/lib:${AFAR_ROOT}/lib \
    LIBRARY_PATH=${AFAR_ROOT}/lib

# ---------------------------------------------------------------------------------------------------- build (MPI, HDF5)
FROM afar AS build
ARG OPENMPI
ARG HDF5_COMMIT
ARG JOBS=8
RUN apt-get update && apt-get install -y --no-install-recommends zlib1g-dev && rm -rf /var/lib/apt/lists/*

# Open MPI, with the Fortran bindings (mpi_f08) of this amdflang, its C side amdclang
RUN curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 https://download.open-mpi.org/release/open-mpi/v${OPENMPI%.*}/openmpi-${OPENMPI}.tar.bz2 | tar xj -C /tmp \
 && cd /tmp/openmpi-${OPENMPI} \
 && ./configure --prefix=/opt/openmpi --enable-mpi-fortran=all --with-pmix=internal --with-hwloc=internal \
                --with-libevent=internal CC=amdclang CXX=amdclang++ FC=amdflang > /tmp/openmpi-configure.log \
 && make -j ${JOBS} > /tmp/openmpi-make.log \
 && make install > /dev/null \
 && rm -rf /tmp/openmpi-${OPENMPI}
ENV PATH=/opt/openmpi/bin:${PATH} \
    LD_LIBRARY_PATH=/opt/openmpi/lib:${LD_LIBRARY_PATH}

COPY --from=cmake /opt/cmake /opt/cmake
ENV PATH=/opt/cmake/bin:${PATH}
COPY common/build-hdf5.sh /tmp/build-hdf5.sh
COPY common/hdf5-static-pc.sh /tmp/hdf5-static-pc.sh
RUN /tmp/build-hdf5.sh mpicc mpifort

# -------------------------------------------------------------------------------------------------------------- lite
FROM afar AS lite
ARG UBUNTU
ARG TOOLCHAIN
ARG AFAR
ARG NODE
ARG FOBIS
ARG FORD
ARG FORMAL
ARG FPM
ARG CMAKE
ARG NINJA
ARG SHELLCHECK
ARG ZSH
ARG FISH
ARG PWSH
ARG NUMPY
ARG H5PY

LABEL org.opencontainers.image.source=https://github.com/szaghi/fortran-toolchains \
      org.opencontainers.image.description="amdflang (AFAR ${AFAR}) and the CI tools (FoBiS, ford, formal, fpm, CMake, Node)"

COPY common/ /opt/toolchain/
COPY amd/check-amd.sh /opt/toolchain/check-amd.sh
COPY --from=cmake /opt/cmake /opt/cmake
COPY --from=tools /opt/tools /opt/tools
COPY --from=tools /opt/node /opt/node
COPY --from=tools /opt/pwsh /opt/pwsh
RUN /opt/toolchain/install-venv.sh
# FoBiS runs cpp to resolve #ifdef-guarded `use` lines, else it scans the raw text. The gcc of the other images brings
# it, this image has no gcc. Its own layer: the afar layer (an 11.7 GB download) stays cached
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends cpp \
 && rm -rf /var/lib/apt/lists/*

ENV PATH=/opt/venv/bin:/opt/tools/bin:/opt/cmake/bin:${PATH}

# the environment contract of every toolchain (common/check-contract.sh): the C side is the drop's amdclang, one LLVM
# toolchain as on Thera
ENV FC=amdflang \
    CC=amdclang \
    CXX=amdclang++ \
    TOOLCHAIN=${TOOLCHAIN} \
    TOOLCHAIN_OS=linux \
    TOOLCHAIN_FAMILY=amd

RUN /opt/toolchain/check-versions.sh UBUNTU AFAR NODE FOBIS FORD FORMAL FPM CMAKE NINJA SHELLCHECK ZSH FISH PWSH NUMPY H5PY \
 && /opt/toolchain/check-image.sh lite \
 && /opt/toolchain/check-amd.sh gfx942 \
 && /opt/toolchain/check-contract.sh

# -------------------------------------------------------------------------------------------------------------- full
FROM lite AS full
ARG AFAR
ARG OPENMPI
ARG HDF5

LABEL org.opencontainers.image.description="amdflang (AFAR ${AFAR}), Open MPI ${OPENMPI}, HDF5 (parallel, Fortran), FoBiS"

RUN /opt/toolchain/install-base.sh full
COPY --from=build /opt/openmpi /opt/openmpi
COPY --from=build /opt/hdf5 /opt/hdf5

# containers run as root: Open MPI refuses it unless told, and the runners have few cores (oversubscribe)
ENV PATH=/opt/hdf5/bin:/opt/openmpi/bin:${PATH} \
    LD_LIBRARY_PATH=/opt/openmpi/lib:${LD_LIBRARY_PATH} \
    HDF5_ROOT=/opt/hdf5 \
    PKG_CONFIG_PATH=/opt/hdf5/lib/pkgconfig \
    OMPI_ALLOW_RUN_AS_ROOT=1 \
    OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1 \
    PRTE_MCA_rmaps_default_mapping_policy=:oversubscribe \
    MPIFC=mpifort \
    MPIRUN=mpirun

RUN /opt/toolchain/check-image.sh full mpifort \
 && /opt/toolchain/check-versions.sh OPENMPI HDF5 \
 && /opt/toolchain/check-contract.sh --mpi

# --------------------------------------------------------------------------------------------------------------- gui
FROM full AS gui
ARG AFAR

LABEL org.opencontainers.image.description="amdflang (AFAR ${AFAR}), Open MPI, HDF5, FoBiS; X11/Wayland headers, Xvfb, Mesa"

RUN /opt/toolchain/install-base.sh gui \
 && /opt/toolchain/check-image.sh gui
