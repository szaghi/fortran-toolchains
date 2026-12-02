#!/usr/bin/env python3
"""Compare the toolchain components installed on the WSL box with their newest upstream releases.

    scripts/upstream-versions.py            table: component, WSL, upstream, status, where upstream was read
    scripts/upstream-versions.py --json     the same as JSON
    scripts/upstream-versions.py --strict   exit 1 when a component has a newer upstream release

The WSL versions come from ``scripts/wsl-versions.sh --print`` (the probes that check versions.env), so this script
answers the question that comes before ``wsl-versions.sh --write``: is there anything newer to install on WSL? It
never installs nor writes anything. Run on WSL; it needs the network (``gh`` is used for GitHub when it is logged in,
else the anonymous API, 60 requests an hour).

Upstream is the newest stable release (no pre-release, no release candidate):
- GCC: the release directories of ftp.gnu.org; Open MPI: its git tags vX.Y.Z; HDF5, fpm, CMake, Ninja, ShellCheck,
  fish, PowerShell: the latest GitHub release;
- NVHPC: NVIDIA's apt repository (CUDA is the one NVHPC bundles: not checked apart); ifx and Intel MPI: Intel's apt
  repository (the newest package version);
- Node: the newest release of the installed major line, and the newest LTS line in the notes; Ubuntu: the newest LTS;
- zsh: zsh.org (the images install the distribution's package); FoBiS, ford, formal, numpy, h5py: PyPI.
A source that cannot be read gives the status ``unknown`` with the error, never a failure of the whole table.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 30
STABLE = re.compile(r"^v?(\d+(?:\.\d+)+)$")


def version_key(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", text))


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "fortran-toolchains-upstream-versions"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310 - fixed https URLs
        return response.read()


def github(path: str) -> object:
    """A GitHub API answer: through gh when it is logged in (no rate limit to speak of), else anonymously."""
    if shutil.which("gh"):
        run = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=TIMEOUT, check=False)
        if run.returncode == 0:
            return json.loads(run.stdout)
    return json.loads(fetch("https://api.github.com/" + path))


def newest(versions: list[str]) -> str:
    stable = [m.group(1) for m in map(STABLE.match, versions) if m]
    if not stable:
        raise ValueError("no stable version found")
    return max(stable, key=version_key)


def github_release(repo: str) -> tuple[str, str]:
    tag = github(f"repos/{repo}/releases/latest")["tag_name"]
    match = re.search(r"(\d+(?:\.\d+)+)$", tag)
    if not match:
        raise ValueError(f"release tag {tag}")
    return match.group(1), f"github.com/{repo} releases"


def github_tags(repo: str) -> tuple[str, str]:
    tags = github(f"repos/{repo}/tags?per_page=100")
    return newest([tag["name"] for tag in tags]), f"github.com/{repo} tags"


def pypi(package: str) -> tuple[str, str]:
    return json.loads(fetch(f"https://pypi.org/pypi/{package}/json"))["info"]["version"], f"pypi.org/project/{package}"


def gcc() -> tuple[str, str]:
    listing = fetch("https://ftp.gnu.org/gnu/gcc/").decode("utf-8", "replace")
    return newest(re.findall(r"gcc-(\d+\.\d+\.\d+)/", listing)), "ftp.gnu.org/gnu/gcc"


def zsh() -> tuple[str, str]:
    listing = fetch("https://www.zsh.org/pub/").decode("utf-8", "replace")
    return newest(re.findall(r"zsh-(\d+\.\d+(?:\.\d+)?)\.tar\.xz", listing)), "zsh.org/pub"


def ubuntu() -> tuple[str, str]:
    text = fetch("https://changelogs.ubuntu.com/meta-release-lts").decode("utf-8", "replace")
    versions = re.findall(r"^Version: (\d+\.\d+)", text, re.MULTILINE)
    return newest(versions), "changelogs.ubuntu.com (LTS)"


def apt_versions(url: str, package: str) -> list[str]:
    """The Version fields of the packages whose name matches *package* in an apt Packages(.gz) file."""
    data = fetch(url)
    text = (gzip.decompress(data) if url.endswith(".gz") else data).decode("utf-8", "replace")
    versions = []
    for stanza in text.split("\n\n"):
        name = re.search(r"^Package: (\S+)$", stanza, re.MULTILINE)
        version = re.search(r"^Version: (\S+)$", stanza, re.MULTILINE)
        if name and version and re.fullmatch(package, name.group(1)):
            versions.append(version.group(1))
    return versions


def nvhpc() -> tuple[str, str]:
    versions = apt_versions("https://developer.download.nvidia.com/hpc-sdk/ubuntu/amd64/Packages", r"nvhpc-\d+-\d+")
    return newest([re.sub(r"-\d+$", "", v) for v in versions]), "NVIDIA's apt repository (nvhpc-YY-M)"


INTEL_APT = "https://apt.repos.intel.com/oneapi/dists/all/main/binary-amd64/Packages.gz"


def intel(package: str) -> tuple[str, str]:
    versions = apt_versions(INTEL_APT, package)
    return newest([v.split("-")[0] for v in versions]), "Intel's oneAPI apt repository"


def node(installed: str) -> tuple[str, str, str]:
    releases = json.loads(fetch("https://nodejs.org/dist/index.json"))
    major = installed.split(".")[0]
    line = newest([r["version"] for r in releases if r["version"].lstrip("v").split(".")[0] == major])
    lts = newest([r["version"] for r in releases if r.get("lts")])
    note = f"newest LTS: {lts}" if version_key(lts)[:1] != version_key(line)[:1] else ""
    return line, f"nodejs.org (the {major}.x line)", note


SOURCES = {
    "UBUNTU": ubuntu,
    "GCC": gcc,
    "OPENMPI": lambda: github_tags("open-mpi/ompi"),
    "HDF5": lambda: github_release("HDFGroup/hdf5"),
    "NVHPC": nvhpc,
    "IFX": lambda: intel(r"intel-oneapi-compiler-fortran-\d+\.\d+"),
    "INTEL_MPI": lambda: intel(r"intel-oneapi-mpi-\d+\.\d+"),
    "FOBIS": lambda: pypi("FoBiS.py"),
    "FORD": lambda: pypi("ford"),
    "FORMAL": lambda: pypi("formal-ford2vitepress"),
    "FPM": lambda: github_release("fortran-lang/fpm"),
    "CMAKE": lambda: github_release("Kitware/CMake"),
    "NINJA": lambda: github_release("ninja-build/ninja"),
    "SHELLCHECK": lambda: github_release("koalaman/shellcheck"),
    "ZSH": zsh,
    "FISH": lambda: github_release("fish-shell/fish-shell"),
    "PWSH": lambda: github_release("PowerShell/PowerShell"),
    "NODE": node,  # called with the installed version: the newest release of its major line
    "NUMPY": lambda: pypi("numpy"),
    "H5PY": lambda: pypi("h5py"),
}
NOTES = {
    "CUDA": "bundled with NVHPC: follows it",
    "HDF5": "WSL has ADAM's develop build",
    "ZSH": "the images install Ubuntu's package",
}


def installed() -> dict[str, str]:
    run = subprocess.run(
        ["bash", os.path.join(ROOT, "scripts", "wsl-versions.sh"), "--print"],
        capture_output=True,
        text=True,
        check=True,
    )
    return dict(line.split("=", 1) for line in run.stdout.splitlines() if "=" in line)


def compare(key: str, local: str) -> dict[str, str]:
    row = {"component": key, "wsl": local or "-", "upstream": "-", "status": "", "source": "", "note": NOTES.get(key, "")}
    source = SOURCES.get(key)
    if source is None:
        row["status"] = "not checked"
        return row
    try:
        answer = node(local) if key == "NODE" else source()
    except Exception as error:  # noqa: BLE001 - one unreadable source must not hide the others
        row["status"] = "unknown"
        row["note"] = f"{type(error).__name__}: {error}"[:80]
        return row
    upstream, row["source"] = answer[0], answer[1]
    if len(answer) > 2 and answer[2]:
        row["note"] = answer[2]
    row["upstream"] = upstream
    if not local:
        row["status"] = "not installed"
    elif version_key(upstream) > version_key(local):
        row["status"] = "NEWER UPSTREAM"
    elif version_key(upstream) < version_key(local):
        row["status"] = "ahead"
    else:
        row["status"] = "current"
    return row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a component has a newer upstream release")
    args = parser.parse_args(argv)
    local = installed()
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda key: compare(key, local[key]), local))
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(f"{'COMPONENT':<12} {'WSL':<12} {'UPSTREAM':<12} {'STATUS':<15} SOURCE / NOTE")
        for row in rows:
            where = "; ".join(part for part in (row["source"], row["note"]) if part)
            print(f"{row['component']:<12} {row['wsl']:<12} {row['upstream']:<12} {row['status']:<15} {where}")
    newer = [row["component"] for row in rows if row["status"] == "NEWER UPSTREAM"]
    if not args.json:
        print(f"\n{len(newer)} component(s) with a newer upstream release" + (f": {', '.join(newer)}" if newer else ""))
    return 1 if args.strict and newer else 0


if __name__ == "__main__":
    sys.exit(main())
