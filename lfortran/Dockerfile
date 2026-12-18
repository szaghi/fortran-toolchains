# Fortran toolchain, LFortran: the LLVM-based compiler (alpha) built from a commit of its main, Ubuntu's gcc/g++ as its
# C side and linker, the tools of the projects' CI. The versions are build arguments, all from versions.env (LFortran's
# commit, its LLVM and the pixi that builds it are CI-only pins: WSL runs a copy of this build), and checked inside the
# image at build time; the recipes shared with the other vendors are the scripts of common/:
#
#   scripts/build.sh lfortran full    # lfortran, gcc/g++, Open MPI (mpif.h, use mpi), parallel HDF5, the tools
#   scripts/build.sh lfortran lite    # without MPI and HDF5
#   scripts/build.sh lfortran gui     # full + X11/Wayland headers, Xvfb, Mesa
#
# MPI (#5 D7): Open MPI built by LFortran with mpif.h and `use mpi` and no mpi_f08 (Open MPI 5.0 builds it only with
# an ignore-TKR extension, which LFortran has none of); the choice-buffer routines have no interface, so the wrapper
# adds --implicit-interface. Its sentinel COMMON blocks get binding labels (lfortran/ompi-sentinels.sh,
# lfortran/lfortran#18537), else MPI_IN_PLACE and MPI_STATUS_IGNORE go unrecognised.
# Linking: lfortran links through $LFORTRAN_LINKER, Ubuntu's gcc (#5 D4): the build ships no clang (lfortran's default
# linker), and conda's clang was sealed in its own sysroot, finding no Ubuntu library.
# The clone is blobless: the checkout downloads the commit's files, so it is retried like the clone (a dropped HTTP/2
# stream failed a build, 2026-12-18).
# OpenMP: since 0.71 `lfortran --openmp` links LLVM's -lomp (its code still calls the GOMP ABI, which libomp provides).
# The image ships the build environment's libomp (conda's llvm-openmp, the runtime upstream's CI links) in
# /opt/lfortran/lib, where lfortran looks by itself (<prefix>/lib) and from where it sets the rpath: no -lgomp, and the
# WSL copy of /opt/lfortran carries it.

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

# ---------------------------------------------------------------------------------------------------------- lfortran
# LFortran's main at LFORTRAN_COMMIT, built as upstream's own Dockerfile builds it: pixi (its release binary,
# sha256-checked) installs the commit's pixi.toml environment llvm${LFORTRAN_LLVM} (conda-forge's LLVM, GCC, re2c,
# bison, ...) from lfortran/pixi.lock, written by lfortran/lock.sh (--locked: refused if the lock no longer satisfies
# the commit's pixi.toml; LFortran ships no lockfile, and solving the whole workspace on each build hit
# emscripten-forge's rate limit, HTTP 429, and left the environment unpinned), Release, libstdc++ and libgcc linked
# statically, installed into /opt/lfortran: it then needs only Ubuntu's C libraries (checked by ldd). The version is
# `git describe --tags`, so the source is a git checkout (blobless clone); core.abbrev fixes the hash at 9 hex digits
# (git scales it with the clone), so LFORTRAN is exactly what --version prints. One RUN: the layer cache (mode=max)
# keeps only /opt/lfortran, not the source, the pixi env nor its cache.
FROM ubuntu:${UBUNTU} AS lfortran
ARG LFORTRAN
ARG LFORTRAN_COMMIT
ARG LFORTRAN_LLVM
ARG PIXI
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl git && rm -rf /var/lib/apt/lists/*
RUN cd /tmp \
 && asset=pixi-x86_64-unknown-linux-musl.tar.gz \
 && base=https://github.com/prefix-dev/pixi/releases/download/v${PIXI} \
 && curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o "$asset" "$base/$asset" \
 && curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o "$asset.sha256" "$base/$asset.sha256" \
 && echo "$(cut -c1-64 "$asset.sha256")  $asset" | sha256sum -c \
 && tar -xzf "$asset" -C /usr/local/bin pixi \
 && rm -f "$asset" "$asset.sha256" \
 && pixi --version
COPY lfortran/pixi.lock /tmp/pixi.lock
RUN set -e; cd /tmp; env=llvm${LFORTRAN_LLVM} \
 ; for try in 1 2 3 4 5; do \
     if git clone -q --filter=blob:none --no-checkout https://github.com/lfortran/lfortran src; then break; fi \
     ; rm -rf src; echo "git clone failed ($try of 5)" >&2; sleep 5; \
   done \
 ; cd src \
 ; for try in 1 2 3 4 5; do \
     if git -c advice.detachedHead=false checkout -q -f "$LFORTRAN_COMMIT"; then break; fi \
     ; [ "$try" -lt 5 ] || { echo "git checkout failed 5 times" >&2; exit 1; } \
     ; echo "git checkout failed ($try of 5)" >&2; sleep 5; \
   done \
 ; git config core.abbrev 9 \
 ; described=$(git describe --tags) \
 ; [ "$described" = "v$LFORTRAN" ] || { echo "LFORTRAN_COMMIT describes as $described, not v$LFORTRAN" >&2; exit 1; } \
 ; mv /tmp/pixi.lock pixi.lock \
 ; pixi install --locked -e "$env" \
 ; pixi run --frozen -e "$env" build \
        -DCMAKE_BUILD_TYPE=Release \
        "-DCMAKE_CXX_FLAGS_RELEASE=-O3 -funroll-loops -DNDEBUG" \
        -DWITH_LSP=no \
        -DWITH_STACKTRACE=no \
        -DWITH_INTERNAL_ALLOC_CHECK=no \
        "-DCMAKE_EXE_LINKER_FLAGS=-static-libstdc++ -static-libgcc" \
        -DCMAKE_INSTALL_PREFIX=/opt/lfortran \
 ; pixi run --frozen -e "$env" bash -c 'cmake --build "$LFORTRAN_BUILD_DIR" --target install' \
 ; mkdir -p /opt/lfortran/lib \
 ; pixi run --frozen -e "$env" bash -c 'cp -P "$CONDA_PREFIX"/lib/libomp.so* /opt/lfortran/lib/' \
 ; pixi list --frozen -e "$env" > /opt/lfortran/pixi-env.txt \
 ; git rev-parse HEAD > /opt/lfortran/COMMIT \
 ; cd /tmp && rm -rf src /root/.cache/rattler /root/.pixi \
 ; libs=$(ldd /opt/lfortran/bin/lfortran /opt/lfortran/share/lfortran/lib/liblfortran_runtime.so.0 /opt/lfortran/lib/libomp.so) \
 ; if grep -E 'not found|/tmp/' <<< "$libs" >&2; then echo "lfortran loads a library Ubuntu lacks" >&2; exit 1; fi \
 ; version=$(/opt/lfortran/bin/lfortran --version) \
 ; echo "${version%%$'\n'*}" \
 ; du -sh /opt/lfortran

# ------------------------------------------------------------------------------------------------------------- build
# Open MPI and HDF5 built by this LFortran, gcc/g++ their C side and LFortran's linker. Open MPI: static (LFortran
# builds no shared Fortran library through libtool), mpif.h and `use mpi` (usempi), no configure cache override (#5 D7);
# FCFLAGS are what LFortran's driver needs to build it (--cpp: .F90 are not preprocessed by default; the implicit
# flags for its old-style sources), LFortran's ISO_Fortran_binding.h for the C side, no wrapper rpath (a bare -rpath,
# which lfortran rejects), --implicit-interface added by the wrapper for user code. HDF5: common/build-hdf5.sh, as for
# every vendor
FROM ubuntu:${UBUNTU} AS build
ARG OPENMPI
ARG HDF5_COMMIT
ARG JOBS=8
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl bzip2 make perl file gcc g++ libc6-dev zlib1g-dev \
 && rm -rf /var/lib/apt/lists/*
COPY --from=lfortran /opt/lfortran /opt/lfortran
RUN ln -s /opt/lfortran/bin/lfortran /usr/local/bin/lfortran
ENV LFORTRAN_LINKER=gcc
COPY lfortran/ompi-sentinels.sh /tmp/ompi-sentinels.sh
RUN curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 https://download.open-mpi.org/release/open-mpi/v${OPENMPI%.*}/openmpi-${OPENMPI}.tar.bz2 | tar xj -C /tmp \
 && /tmp/ompi-sentinels.sh /tmp/openmpi-${OPENMPI} \
 && cd /tmp/openmpi-${OPENMPI} \
 && ./configure --prefix=/opt/openmpi --enable-mpi-fortran=usempi --with-pmix=internal --with-hwloc=internal \
                --with-libevent=internal --disable-shared --enable-static \
                --disable-wrapper-rpath --disable-wrapper-runpath --with-wrapper-fcflags="--implicit-interface" \
                CC=gcc CXX=g++ FC=lfortran FCFLAGS="--cpp --implicit-interface --implicit-typing" \
                CPPFLAGS="-I/opt/lfortran/include/lfortran" > /tmp/openmpi-configure.log \
 && make -j ${JOBS} > /tmp/openmpi-make.log \
 && make install > /dev/null \
 && rm -rf /tmp/openmpi-${OPENMPI}
ENV PATH=/opt/openmpi/bin:${PATH}

COPY --from=cmake /opt/cmake /opt/cmake
ENV PATH=/opt/cmake/bin:${PATH}
COPY common/build-hdf5.sh /tmp/build-hdf5.sh
COPY common/hdf5-static-pc.sh /tmp/hdf5-static-pc.sh
RUN /tmp/build-hdf5.sh mpicc mpifort

# -------------------------------------------------------------------------------------------------------------- lite
FROM ubuntu:${UBUNTU} AS lite
ARG UBUNTU
ARG TOOLCHAIN
ARG LFORTRAN
ARG LFORTRAN_COMMIT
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
      org.opencontainers.image.description="LFortran ${LFORTRAN} (main at ${LFORTRAN_COMMIT}), gcc/g++ and the CI tools (FoBiS, ford, formal, fpm, CMake, Node)"

COPY common/ /opt/toolchain/
COPY lfortran/check-lfortran.sh /opt/toolchain/check-lfortran.sh
RUN /opt/toolchain/install-base.sh lite
# the C side and the linker (gcc, g++), cpp (FoBiS resolves #ifdef-guarded use lines with it), zlib (the check that
# Ubuntu's libraries link)
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends gcc g++ cpp libc6-dev zlib1g-dev \
 && rm -rf /var/lib/apt/lists/*
COPY --from=cmake /opt/cmake /opt/cmake
COPY --from=tools /opt/tools /opt/tools
COPY --from=tools /opt/node /opt/node
COPY --from=tools /opt/pwsh /opt/pwsh
RUN /opt/toolchain/install-venv.sh
COPY --from=lfortran /opt/lfortran /opt/lfortran
# lfortran finds its runtime and intrinsic modules from its own path (bin/../share/lfortran)
RUN ln -s /opt/lfortran/bin/lfortran /usr/local/bin/lfortran

ENV PATH=/opt/venv/bin:/opt/tools/bin:/opt/cmake/bin:${PATH}

# the environment contract of every toolchain (common/check-contract.sh): the C side is the distribution's gcc/g++, the
# linker lfortran calls is gcc
ENV FC=lfortran \
    CC=gcc \
    CXX=g++ \
    LFORTRAN_LINKER=gcc \
    TOOLCHAIN=${TOOLCHAIN} \
    TOOLCHAIN_OS=linux \
    TOOLCHAIN_FAMILY=lfortran

RUN /opt/toolchain/check-versions.sh UBUNTU LFORTRAN NODE FOBIS FORD FORMAL FPM CMAKE NINJA SHELLCHECK ZSH FISH PWSH NUMPY H5PY \
 && /opt/toolchain/check-image.sh lite \
 && /opt/toolchain/check-lfortran.sh \
 && /opt/toolchain/check-contract.sh

# -------------------------------------------------------------------------------------------------------------- full
FROM lite AS full
ARG LFORTRAN
ARG OPENMPI
ARG HDF5

LABEL org.opencontainers.image.description="LFortran ${LFORTRAN}, Open MPI ${OPENMPI} (mpif.h, use mpi), HDF5 (parallel, Fortran), FoBiS"

RUN /opt/toolchain/install-base.sh full
COPY --from=build /opt/openmpi /opt/openmpi
COPY --from=build /opt/hdf5 /opt/hdf5

# containers run as root: Open MPI refuses it unless told, and the runners have few cores (oversubscribe)
ENV PATH=/opt/hdf5/bin:/opt/openmpi/bin:${PATH} \
    HDF5_ROOT=/opt/hdf5 \
    PKG_CONFIG_PATH=/opt/hdf5/lib/pkgconfig \
    OMPI_ALLOW_RUN_AS_ROOT=1 \
    OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1 \
    PRTE_MCA_rmaps_default_mapping_policy=:oversubscribe \
    MPIFC=mpifort \
    MPIRUN=mpirun

RUN /opt/toolchain/check-image.sh full mpifort --no-mpi-f08 \
 && /opt/toolchain/check-lfortran.sh --mpi \
 && /opt/toolchain/check-versions.sh OPENMPI HDF5 \
 && /opt/toolchain/check-contract.sh --mpi

# --------------------------------------------------------------------------------------------------------------- gui
FROM full AS gui
ARG LFORTRAN

LABEL org.opencontainers.image.description="LFortran ${LFORTRAN}, Open MPI, HDF5, FoBiS; X11/Wayland headers, Xvfb, Mesa"

RUN /opt/toolchain/install-base.sh gui \
 && /opt/toolchain/check-image.sh gui
