# Fortran toolchain, LFortran: the LLVM-based compiler (alpha) built from a commit of its main, Ubuntu's gcc/g++ as its
# C side and linker, the tools of the projects' CI. The versions are build arguments, all from versions.env (LFortran's
# commit, its LLVM and the pixi that builds it are CI-only pins: WSL runs a copy of this build), and checked inside the
# image at build time; the recipes shared with the other vendors are the scripts of common/:
#
#   scripts/build.sh lfortran lite    # lfortran, gcc/g++ and the tools
#
# lite only (#5 D2): Open MPI built by LFortran 0.69.0 computed wrong results (MPI_Allreduce through use mpi and
# mpi_f08), so there is no full (MPI, HDF5) nor gui flavour yet; scripts/plan.sh resolves linux-lfortran to this image.
# Linking: lfortran links through $LFORTRAN_LINKER, Ubuntu's gcc (#5 D4): the build ships no clang (lfortran's default
# linker), and conda's clang was sealed in its own sysroot, finding no Ubuntu library.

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
# sha256-checked) solves the commit's pixi.toml environment llvm${LFORTRAN_LLVM} (conda-forge's LLVM, GCC, re2c, bison,
# ...), Release, libstdc++ and libgcc linked statically, installed into /opt/lfortran: it then needs only Ubuntu's C
# libraries (checked by ldd). The version is `git describe --tags`, so the source is a git checkout (blobless clone);
# core.abbrev fixes the hash at 9 hex digits (git scales it with the clone), so LFORTRAN is exactly what --version
# prints. One RUN: the layer cache (mode=max) keeps only /opt/lfortran, not the source, the pixi env nor its cache.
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
RUN set -e; cd /tmp; env=llvm${LFORTRAN_LLVM} \
 ; for try in 1 2 3 4 5; do \
     if git clone -q --filter=blob:none --no-checkout https://github.com/lfortran/lfortran src; then break; fi \
     ; rm -rf src; echo "git clone failed ($try of 5)" >&2; sleep 5; \
   done \
 ; cd src \
 ; git -c advice.detachedHead=false checkout -q "$LFORTRAN_COMMIT" \
 ; git config core.abbrev 9 \
 ; described=$(git describe --tags) \
 ; [ "$described" = "v$LFORTRAN" ] || { echo "LFORTRAN_COMMIT describes as $described, not v$LFORTRAN" >&2; exit 1; } \
 ; pixi install -e "$env" \
 ; pixi run -e "$env" build \
        -DCMAKE_BUILD_TYPE=Release \
        "-DCMAKE_CXX_FLAGS_RELEASE=-O3 -funroll-loops -DNDEBUG" \
        -DWITH_LSP=no \
        -DWITH_STACKTRACE=no \
        -DWITH_INTERNAL_ALLOC_CHECK=no \
        "-DCMAKE_EXE_LINKER_FLAGS=-static-libstdc++ -static-libgcc" \
        -DCMAKE_INSTALL_PREFIX=/opt/lfortran \
 ; pixi run -e "$env" bash -c 'cmake --build "$LFORTRAN_BUILD_DIR" --target install' \
 ; pixi list -e "$env" > /opt/lfortran/pixi-env.txt \
 ; git rev-parse HEAD > /opt/lfortran/COMMIT \
 ; cd /tmp && rm -rf src /root/.cache/rattler /root/.pixi \
 ; libs=$(ldd /opt/lfortran/bin/lfortran /opt/lfortran/share/lfortran/lib/liblfortran_runtime.so.0) \
 ; if grep -E 'not found|/tmp/' <<< "$libs" >&2; then echo "lfortran loads a library Ubuntu lacks" >&2; exit 1; fi \
 ; version=$(/opt/lfortran/bin/lfortran --version) \
 ; echo "${version%%$'\n'*}" \
 ; du -sh /opt/lfortran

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
