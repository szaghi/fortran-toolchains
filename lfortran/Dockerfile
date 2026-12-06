# Fortran toolchain, LFortran: conda-forge's lfortran (the LLVM-based compiler, alpha), Ubuntu's gcc/g++ as its C side
# and linker, the tools of the projects' CI. The versions are build arguments, all from versions.env (LFortran and the
# micromamba that installs it are CI-only pins: WSL does not have them), and checked inside the image at build time;
# the recipes shared with the other vendors are the scripts of common/:
#
#   scripts/build.sh lfortran lite    # lfortran, gcc/g++ and the tools
#
# lite only (#5 D2): Open MPI built by LFortran 0.69.0 computes wrong results (MPI_Allreduce through use mpi and
# mpi_f08), so there is no full (MPI, HDF5) nor gui flavour yet; scripts/plan.sh resolves linux-lfortran to this image.
# Linking: lfortran links through $LFORTRAN_LINKER; conda's clang (the package's dependency) is sealed in its own
# sysroot and finds no Ubuntu library, so the linker is Ubuntu's gcc (#5 D4) and the clang/LLVM toolchain is trimmed.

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
# micromamba (its release binary, sha256-checked) installs conda-forge's lfortran at the exact build into /opt/lfortran;
# the solve is recorded (conda-env.txt), then the env is trimmed to the compiler (lfortran/trim.sh)
FROM ubuntu:${UBUNTU} AS lfortran
ARG LFORTRAN
ARG LFORTRAN_BUILD
ARG MICROMAMBA
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY lfortran/trim.sh /tmp/trim.sh
RUN cd /tmp \
 && base=https://github.com/mamba-org/micromamba-releases/releases/download/${MICROMAMBA} \
 && curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o micromamba "$base/micromamba-linux-64" \
 && curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o micromamba.sha256 "$base/micromamba-linux-64.sha256" \
 && echo "$(cut -d' ' -f1 micromamba.sha256)  micromamba" | sha256sum -c \
 && chmod +x micromamba \
 && ./micromamba create -y -q -r /tmp/mamba -p /opt/lfortran -c conda-forge --override-channels \
                        "lfortran=${LFORTRAN}=${LFORTRAN_BUILD}" \
 && ./micromamba list -r /tmp/mamba -p /opt/lfortran > /tmp/conda-env.txt \
 && /tmp/trim.sh /opt/lfortran \
 && mv /tmp/conda-env.txt /opt/lfortran/conda-env.txt \
 && rm -rf /tmp/mamba /tmp/micromamba /tmp/micromamba.sha256

# -------------------------------------------------------------------------------------------------------------- lite
FROM ubuntu:${UBUNTU} AS lite
ARG UBUNTU
ARG TOOLCHAIN
ARG LFORTRAN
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
      org.opencontainers.image.description="LFortran ${LFORTRAN} (conda-forge), gcc/g++ and the CI tools (FoBiS, ford, formal, fpm, CMake, Node)"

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
# only lfortran on PATH: the env's own libraries are found through its RUNPATHs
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
