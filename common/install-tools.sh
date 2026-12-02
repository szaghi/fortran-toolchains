#!/usr/bin/env bash
# Install the CI tools at their versions.env pins (the build arguments, in the environment), as upstream release
# binaries; checksums verified where upstream publishes them (CMake, Node, fpm, PowerShell), ninja, ShellCheck and fish
# publish none. Needs curl, unzip, xz, iconv, sha256sum (any glibc base).
#
#   install-tools.sh TOOL...     cmake ($CMAKE, /opt/cmake), ninja, fpm, shellcheck, fish (/opt/tools/bin), node ($NODE,
#                                /opt/node), pwsh ($PWSH, /opt/pwsh); Node and PowerShell linked into /opt/tools/bin
#   install-tools.sh tools       every tool but CMake (the images' tools stage: CMake has a stage of its own)
#   install-tools.sh --urls TOOL...   print the URLs each would download, download nothing (scripts/check-pins.sh)
set -euo pipefail

urls_only=0
if [ "${1:-}" = --urls ]; then urls_only=1; shift; fi
[ $# -gt 0 ] || { echo "usage: install-tools.sh [--urls] cmake|ninja|fpm|shellcheck|fish|node|pwsh|tools..." >&2; exit 2; }
work=$(mktemp -d); cd "$work"
trap 'rm -rf "$work"' EXIT
gh=https://github.com
# every download retried: GitHub's release CDN fails transiently (HTTP 618 in Build, 2026-12-01; exit 2 locally)
curl() { command curl --retry 5 --retry-all-errors --retry-delay 3 "$@"; }

# the Linux x86_64 binary of fpm $FPM: its name carries the gcc that built it, which changes between releases
# (gcc-12 for 0.13.0, gcc-14 for 0.14.0: a fixed name made every image build of the 0.14.0 pin fail)
fpm_asset() {
  local n
  for n in 16 15 14 13 12 11 10; do
    # a 404 is an answer: transient errors only are retried (not the wrapper's --retry-all-errors)
    if command curl --retry 3 -fsIL -o /dev/null "$gh/fortran-lang/fpm/releases/download/v$FPM/fpm-$FPM-linux-x86_64-gcc-$n"; then
      echo "fpm-$FPM-linux-x86_64-gcc-$n"; return 0
    fi
  done
  echo "install-tools.sh: fpm $FPM has no linux-x86_64 binary" >&2; return 1
}

# the URLs a tool downloads, one per line: the archive (or binary) first, its checksum file next when there is one
urls() {
  case $1 in
    cmake) echo "$gh/Kitware/CMake/releases/download/v${CMAKE:?}/cmake-$CMAKE-linux-x86_64.tar.gz"
           echo "$gh/Kitware/CMake/releases/download/v$CMAKE/cmake-$CMAKE-SHA-256.txt" ;;
    ninja) echo "$gh/ninja-build/ninja/releases/download/v${NINJA:?}/ninja-linux.zip" ;;
    node)  echo "https://nodejs.org/dist/v${NODE:?}/node-v$NODE-linux-x64.tar.xz"
           echo "https://nodejs.org/dist/v$NODE/SHASUMS256.txt" ;;
    fpm)   local f; f=$(fpm_asset)
           echo "$gh/fortran-lang/fpm/releases/download/v$FPM/$f"
           echo "$gh/fortran-lang/fpm/releases/download/v$FPM/$f.sha256" ;;
    shellcheck) echo "$gh/koalaman/shellcheck/releases/download/v${SHELLCHECK:?}/shellcheck-v$SHELLCHECK.linux.x86_64.tar.xz" ;;
    fish)  echo "$gh/fish-shell/fish-shell/releases/download/${FISH:?}/fish-$FISH-linux-x86_64.tar.xz" ;;
    pwsh)  echo "$gh/PowerShell/PowerShell/releases/download/v${PWSH:?}/powershell-$PWSH-linux-x64.tar.gz"
           echo "$gh/PowerShell/PowerShell/releases/download/v$PWSH/hashes.sha256" ;;
    tools) for t in ninja node fpm shellcheck fish pwsh; do urls "$t"; done ;;
    *) echo "install-tools.sh: unknown tool $1" >&2; exit 2 ;;
  esac
}
if [ "$urls_only" = 1 ]; then
  for t in "$@"; do urls "$t"; done
  exit 0
fi
mkdir -p /opt/tools/bin

get() {
  local f
  case $1 in
    cmake)
      f=cmake-${CMAKE:?}-linux-x86_64.tar.gz
      curl -fsSLO "$gh/Kitware/CMake/releases/download/v$CMAKE/$f"
      curl -fsSL "$gh/Kitware/CMake/releases/download/v$CMAKE/cmake-$CMAKE-SHA-256.txt" | grep " $f\$" | sha256sum -c
      mkdir -p /opt/cmake && tar xzf "$f" -C /opt/cmake --strip-components=1
      ;;
    ninja)
      curl -fsSLO "$gh/ninja-build/ninja/releases/download/v${NINJA:?}/ninja-linux.zip"
      unzip -qo ninja-linux.zip -d /opt/tools/bin
      ;;
    node)
      f=node-v${NODE:?}-linux-x64.tar.xz
      curl -fsSLO "https://nodejs.org/dist/v$NODE/$f"
      curl -fsSL "https://nodejs.org/dist/v$NODE/SHASUMS256.txt" | grep " $f\$" | sha256sum -c
      mkdir -p /opt/node && tar xJf "$f" -C /opt/node --strip-components=1
      ln -sf /opt/node/bin/node /opt/node/bin/npm /opt/node/bin/npx /opt/tools/bin/
      ;;
    fpm)
      f=$(fpm_asset)
      curl -fsSLO "$gh/fortran-lang/fpm/releases/download/v$FPM/$f"
      curl -fsSL "$gh/fortran-lang/fpm/releases/download/v$FPM/$f.sha256" | sha256sum -c
      install -m 755 "$f" /opt/tools/bin/fpm
      ;;
    shellcheck)
      curl -fsSL "$gh/koalaman/shellcheck/releases/download/v${SHELLCHECK:?}/shellcheck-v$SHELLCHECK.linux.x86_64.tar.xz" \
        | tar xJ --strip-components=1 -C /opt/tools/bin "shellcheck-v$SHELLCHECK/shellcheck"
      ;;
    fish)
      curl -fsSL "$gh/fish-shell/fish-shell/releases/download/${FISH:?}/fish-$FISH-linux-x86_64.tar.xz" \
        | tar xJ -C /opt/tools/bin
      ;;
    pwsh)
      # PowerShell's hashes.sha256 is UTF-16LE with CRLF line ends
      f=powershell-${PWSH:?}-linux-x64.tar.gz
      curl -fsSLO "$gh/PowerShell/PowerShell/releases/download/v$PWSH/$f"
      curl -fsSL "$gh/PowerShell/PowerShell/releases/download/v$PWSH/hashes.sha256" \
        | iconv -f UTF-16 -t UTF-8 | tr -d '\r' | grep " \*$f\$" | sha256sum -c
      mkdir -p /opt/pwsh && tar xzf "$f" -C /opt/pwsh && chmod +x /opt/pwsh/pwsh
      ln -sf /opt/pwsh/pwsh /opt/tools/bin/
      ;;
    tools) for t in ninja node fpm shellcheck fish pwsh; do get "$t"; done ;;
    *) echo "install-tools.sh: unknown tool $1" >&2; exit 2 ;;
  esac
}

for t in "$@"; do get "$t"; done
