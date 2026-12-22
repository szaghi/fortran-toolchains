#!/usr/bin/env python3
"""Compare the toolchain components installed on the WSL box with their newest upstream releases.

    scripts/upstream-versions.py            table: component, WSL, upstream, status, where upstream was read
    scripts/upstream-versions.py --json     the same as JSON
    scripts/upstream-versions.py --strict   exit 1 when a component has a newer upstream release
    scripts/upstream-versions.py --install NAME[=VERSION]...          print how each would be installed on WSL
    scripts/upstream-versions.py --install NAME[=VERSION]... --yes    install it (the newest upstream by default)
    scripts/upstream-versions.py --install all [--yes]                 every component with a newer upstream release

The CI-only pins with an upstream (`CI_ONLY`: LFortran, the `git describe` of its main's head, as its pin) are
compared from their versions.env pins, in rows of their own. The WSL versions come from ``scripts/wsl-versions.sh --print`` (the probes that check versions.env), so this script
answers the question that comes before ``wsl-versions.sh --write``: is there anything newer to install on WSL? It
never installs nor writes anything. Run on WSL; it needs the network (``gh`` is used for GitHub when it is logged in,
else the anonymous API, 60 requests an hour).

Upstream is the newest stable release (no pre-release, no release candidate):
- GCC: the release directories of ftp.gnu.org; Open MPI: its git tags vX.Y.Z; HDF5, fpm, CMake, Ninja, ShellCheck,
  fish, PowerShell: the latest GitHub release;
- NVHPC: NVIDIA's apt repository, NVHPC_NG: its ngbeta one (CUDA is the one each bundles: not checked apart); ifx and Intel MPI: Intel's apt
  repository (the newest package version);
- Node: the newest release of the installed major line, and the newest LTS line in the notes; Ubuntu: the newest LTS;
- zsh: zsh.org (the images install the distribution's package); FoBiS, ford, formal, numpy, h5py: PyPI.
A source that cannot be read gives the status ``unknown`` with the error, never a failure of the whole table.

``--install`` installs where WSL has the component today (see `RECIPES`): pipx for FoBiS, ford, formal, CMake and
Ninja; nvm for Node; the release binaries of fpm and ShellCheck in ~/.local/bin (checksum checked when published);
apt for fish and PowerShell; Intel's apt packages for ifx and Intel MPI and NVIDIA's .deb for NVHPC (sudo); GCC and
Open MPI built from source into /opt/gcc/bin/<v> and /opt/openmpi/bin/<v>/gnu/<gcc> (the newest gcc), each with an Lmod
modulefile made from the newest existing one in ~/.modules. Without ``--yes`` nothing runs: the plan is printed. The
build logs go to ~/.cache/fortran-toolchains/install/. Ubuntu, zsh (the distribution's) and ADAM's HDF5, numpy and h5py
(ADAM's regression venv) are never installed: the script says how to do it. Then run scripts/wsl-versions.sh --write.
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
    # a git describe (0.69.0-1194-g9b81e3c1f) orders by its tag, then its commits since: not the hash's digits
    text = re.sub(r"-g[0-9a-f]+(-dirty)?$", "", text)
    return tuple(int(part) for part in re.findall(r"\d+", text))


def fetch(url: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "fortran-toolchains-upstream-versions"}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310 - fixed https URLs
        return response.read()


def github(path: str) -> object:
    """A GitHub API answer: through gh when it is logged in (no rate limit to speak of), else anonymously."""
    if shutil.which("gh"):
        run = subprocess.run(
            ["gh", "api", path],
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            check=False,
        )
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
    return json.loads(fetch(f"https://pypi.org/pypi/{package}/json"))["info"][
        "version"
    ], f"pypi.org/project/{package}"


def git_describe_main(repo: str) -> tuple[str, str]:
    """`git describe --tags` of a repository's main head (newest stable tag, commits since, 9 hex digits), as a pin of
    a main commit is written."""
    tag = github(f"repos/{repo}/releases/latest")["tag_name"]
    head = github(f"repos/{repo}/commits/main")["sha"]
    # ahead_by counts every commit; the commits list of the answer stops at 250
    ahead = github(f"repos/{repo}/compare/{tag}...{head}")["ahead_by"]
    described = tag.lstrip("v")
    if ahead:
        described += f"-{ahead}-g{head[:9]}"
    return described, f"github.com/{repo} main"


def gcc() -> tuple[str, str]:
    listing = fetch("https://ftp.gnu.org/gnu/gcc/").decode("utf-8", "replace")
    return newest(re.findall(r"gcc-(\d+\.\d+\.\d+)/", listing)), "ftp.gnu.org/gnu/gcc"


def zsh() -> tuple[str, str]:
    listing = fetch("https://www.zsh.org/pub/").decode("utf-8", "replace")
    return newest(
        re.findall(r"zsh-(\d+\.\d+(?:\.\d+)?)\.tar\.xz", listing)
    ), "zsh.org/pub"


def ubuntu() -> tuple[str, str]:
    text = fetch("https://changelogs.ubuntu.com/meta-release-lts").decode(
        "utf-8", "replace"
    )
    versions = re.findall(r"^Version: (\d+\.\d+)", text, re.MULTILINE)
    return newest(versions), "changelogs.ubuntu.com (LTS)"


def apt_versions(url: str, package: str) -> list[str]:
    """The Version fields of the packages whose name matches *package* in an apt Packages(.gz) file."""
    data = fetch(url)
    text = (gzip.decompress(data) if url.endswith(".gz") else data).decode(
        "utf-8", "replace"
    )
    versions = []
    for stanza in text.split("\n\n"):
        name = re.search(r"^Package: (\S+)$", stanza, re.MULTILINE)
        version = re.search(r"^Version: (\S+)$", stanza, re.MULTILINE)
        if name and version and re.fullmatch(package, name.group(1)):
            versions.append(version.group(1))
    return versions


def nvhpc() -> tuple[str, str]:
    versions = apt_versions(
        "https://developer.download.nvidia.com/hpc-sdk/ubuntu/amd64/Packages",
        r"nvhpc-\d+-\d+",
    )
    return newest(
        [re.sub(r"-\d+$", "", v) for v in versions]
    ), "NVIDIA's apt repository (nvhpc-YY-M)"


def nvhpc_ng() -> tuple[str, str]:
    versions = apt_versions(
        "https://developer.download.nvidia.com/hpc-sdk/ngbeta/ubuntu/amd64/Packages",
        r"nvhpc-\d+-\d+ng(-[a-z]+)?",
    )
    # every version there is a beta: not `newest`, which keeps the stable ones
    return max(
        (re.sub(r"-\d+$", "", v) for v in versions), key=version_key
    ), "NVIDIA's ngbeta apt repository"


INTEL_APT = "https://apt.repos.intel.com/oneapi/dists/all/main/binary-amd64/Packages.gz"


def intel(package: str) -> tuple[str, str]:
    versions = apt_versions(INTEL_APT, package)
    return newest([v.split("-")[0] for v in versions]), "Intel's oneAPI apt repository"


def node(installed: str) -> tuple[str, str, str]:
    releases = json.loads(fetch("https://nodejs.org/dist/index.json"))
    major = installed.split(".")[0]
    line = newest(
        [
            r["version"]
            for r in releases
            if r["version"].lstrip("v").split(".")[0] == major
        ]
    )
    lts = newest([r["version"] for r in releases if r.get("lts")])
    note = f"newest LTS: {lts}" if version_key(lts)[:1] != version_key(line)[:1] else ""
    return line, f"nodejs.org (the {major}.x line)", note


SOURCES = {
    "UBUNTU": ubuntu,
    "GCC": gcc,
    "OPENMPI": lambda: github_tags("open-mpi/ompi"),
    "HDF5": lambda: github_release("HDFGroup/hdf5"),
    "NVHPC": nvhpc,
    "NVHPC_NG": nvhpc_ng,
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
    "LFORTRAN": lambda: git_describe_main("lfortran/lfortran"),
}
# pinned for CI only (scripts/wsl-versions.sh's ci_only): compared from their versions.env pins, not from WSL. Only those
# with a readable upstream; the AFAR drop has none
CI_ONLY = ("LFORTRAN",)
NOTES = {
    "CUDA": "bundled with NVHPC: follows it",
    "CUDA_NG": "bundled with NVHPC_NG: follows it",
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


def pins() -> dict[str, str]:
    with open(os.path.join(ROOT, "versions.env"), encoding="utf-8") as stream:
        return dict(
            line.strip().split("=", 1)
            for line in stream
            if re.match(r"^[A-Z0-9_]+=", line)
        )


def compare(key: str, local: str) -> dict[str, str]:
    row = {
        "component": key,
        "wsl": local or "-",
        "upstream": "-",
        "status": "",
        "source": "",
        "note": NOTES.get(key, ""),
    }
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
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit 1 when a component has a newer upstream release",
    )
    parser.add_argument(
        "--install",
        nargs="+",
        metavar="NAME[=VERSION]",
        help="install components on WSL (see --yes)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="run the installs (without it, the plan is printed)",
    )
    args = parser.parse_args(argv)
    local = installed()
    if args.install:
        return install(args.install, args.yes, local)
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda key: compare(key, local[key]), local))
        pinned = pins()
        ci_rows = list(pool.map(lambda key: compare(key, pinned.get(key, "")), CI_ONLY))
    for row in ci_rows:  # the WSL column holds the pin
        row["note"] = "; ".join(
            part for part in ("CI-only: the versions.env pin", row["note"]) if part
        )
    rows += ci_rows
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        print(
            f"{'COMPONENT':<12} {'WSL':<12} {'UPSTREAM':<12} {'STATUS':<15} SOURCE / NOTE"
        )
        for row in rows:
            where = "; ".join(part for part in (row["source"], row["note"]) if part)
            print(
                f"{row['component']:<12} {row['wsl']:<12} {row['upstream']:<12} {row['status']:<15} {where}"
            )
    newer = [row["component"] for row in rows if row["status"] == "NEWER UPSTREAM"]
    if not args.json:
        print(
            f"\n{len(newer)} component(s) with a newer upstream release"
            + (f": {', '.join(newer)}" if newer else "")
        )
    return 1 if args.strict and newer else 0


# -- installing ---------------------------------------------------------------------------------------------------------

LOCAL_BIN = os.environ.get("LOCAL_BIN", os.path.expanduser("~/.local/bin"))
MODULES = os.path.realpath(
    os.path.expanduser(os.environ.get("MODULES_DIR", "~/.modules"))
)
LOGS = os.path.expanduser("~/.cache/fortran-toolchains/install")
JOBS = max(1, (os.cpu_count() or 2) // 2)  # half the cores: the box is shared


class NotInstallable(Exception):
    """The component is not installed by this script: the message says how."""


def _modulefile(family: str, new: str, replace: dict[str, str]) -> str:
    """Shell lines writing an Lmod modulefile for *new*, made from the newest existing one of *family* (its version
    strings replaced)."""
    directory = os.path.join(MODULES, family)
    existing = (
        sorted(
            (f[:-4] for f in os.listdir(directory) if f.endswith(".lua")),
            key=version_key,
        )
        if os.path.isdir(directory)
        else []
    )
    if not existing:
        return f"echo 'no modulefile in {directory} to copy: write {family}/{new}.lua by hand'"
    template = os.path.join(directory, existing[-1] + ".lua")
    expressions = " ".join(
        f"-e 's|{re.escape(old)}|{value}|g'" for old, value in replace.items()
    )
    target = os.path.join(directory, new + ".lua")
    return f"test -e {target} || sed {expressions} {template} > {target}"


def _pipx(package: str, version: str) -> list[tuple[str, str]]:
    return [
        (f"pipx: {package} {version}", f"pipx install --force '{package}=={version}'")
    ]


def _binary(
    url: str, name: str, checksum_url: str = "", archive_member: str = ""
) -> list[tuple[str, str]]:
    tmp = "$(mktemp -d)"
    steps = f"set -e; d={tmp}; cd \"$d\"; curl -fsSLo download '{url}'"
    if checksum_url:
        steps += f"; echo \"$(curl -fsSL '{checksum_url}' | awk '{{print $1}}')  download\" | sha256sum -c -"
    if archive_member:
        steps += f"; tar -xf download; cp '{archive_member}' '{LOCAL_BIN}/{name}'"
    else:
        steps += f"; cp download '{LOCAL_BIN}/{name}'"
    steps += f"; chmod 755 '{LOCAL_BIN}/{name}'; rm -rf \"$d\""
    return [
        (
            f"{name} release binary into {LOCAL_BIN}",
            f"mkdir -p '{LOCAL_BIN}' && ( {steps} )",
        )
    ]


def _fpm(version: str) -> list[tuple[str, str]]:
    """fpm's Linux x86_64 binary: its name carries the gcc that built it, which changes between releases (gcc-12 for
    0.13.0, gcc-14 for 0.14.0): read from the release's assets, the newest gcc when there are several."""
    assets = [
        a["name"]
        for a in github(f"repos/fortran-lang/fpm/releases/tags/v{version}")["assets"]
    ]
    binaries = [
        a
        for a in assets
        if re.fullmatch(rf"fpm-{re.escape(version)}-linux-x86_64-gcc-\d+", a)
    ]
    if not binaries:
        raise NotInstallable(f"fpm {version} has no linux-x86_64 binary")
    name = max(binaries, key=version_key)
    base = f"https://github.com/fortran-lang/fpm/releases/download/v{version}/{name}"
    return _binary(base, "fpm", checksum_url=base + ".sha256")


def _apt_upgrade(package: str) -> list[tuple[str, str]]:
    return [
        (
            f"apt: {package}",
            f"sudo apt-get update -q && sudo apt-get install -y --only-upgrade {package}",
        )
    ]


def _gcc(version: str) -> list[tuple[str, str]]:
    prefix = f"/opt/gcc/bin/{version}"
    build = os.path.expanduser(f"~/.cache/fortran-toolchains/build/gcc-{version}")
    newest = (
        sorted(os.listdir("/opt/gcc/bin"), key=version_key)[-1]
        if os.path.isdir("/opt/gcc/bin")
        else ""
    )
    return [
        (
            f"download gcc {version}",
            f"mkdir -p {build} && cd {build} && {{ test -d gcc-{version} || "
            f"curl -fsSL https://ftp.gnu.org/gnu/gcc/gcc-{version}/gcc-{version}.tar.xz | tar -xJ; }}",
        ),
        (
            "its prerequisites (gmp, mpfr, mpc, isl)",
            f"cd {build}/gcc-{version} && ./contrib/download_prerequisites",
        ),
        (
            f"configure, build with {JOBS} jobs (15-45 min) and install into {prefix}",
            f"mkdir -p {build}/obj && cd {build}/obj && ../gcc-{version}/configure --prefix={prefix} "
            "--enable-languages=c,c++,fortran --disable-multilib --enable-checking=release "
            f"&& nice -n 19 make -j {JOBS} && make install",
        ),
        (
            f"Lmod module gcc/{version}",
            _modulefile("gcc", version, {newest: version} if newest else {}),
        ),
    ]


def _openmpi(version: str) -> list[tuple[str, str]]:
    gcc_version = sorted(os.listdir("/opt/gcc/bin"), key=version_key)[-1]
    gcc_root = f"/opt/gcc/bin/{gcc_version}"
    prefix = f"/opt/openmpi/bin/{version}/gnu/{gcc_version}"
    series = ".".join(version.split(".")[:2])
    build = os.path.expanduser(f"~/.cache/fortran-toolchains/build/openmpi-{version}")
    page = fetch(f"https://www.open-mpi.org/software/ompi/v{series}/").decode(
        "utf-8", "replace"
    )
    match = re.search(
        rf"openmpi-{re.escape(version)}\.tar\.bz2.*?SHA256:&nbsp;([0-9a-f]{{64}})",
        page,
        re.DOTALL,
    )
    if not match:
        raise NotInstallable(f"no SHA256 of openmpi-{version}.tar.bz2 on open-mpi.org")
    env = f"export PATH={gcc_root}/bin:$PATH LD_LIBRARY_PATH={gcc_root}/lib64:{gcc_root}/lib:${{LD_LIBRARY_PATH:-}}"
    modules = os.path.join(MODULES, "openmpi")
    template = (
        sorted(
            (f[:-4] for f in os.listdir(modules) if f.endswith(".lua")), key=version_key
        )[-1]
        if (os.path.isdir(modules))
        else ""
    )
    old_version, _, old_gcc = template.partition("-gnu")
    return [
        (
            f"download openmpi {version} (sha256 of open-mpi.org)",
            f"mkdir -p {build} && cd {build} && curl -fsSLO "
            f"https://download.open-mpi.org/release/open-mpi/v{series}/openmpi-{version}.tar.bz2 && "
            f"echo '{match.group(1)}  openmpi-{version}.tar.bz2' | sha256sum -c - && tar -xjf openmpi-{version}.tar.bz2",
        ),
        (
            f"configure with gfortran {gcc_version}, build with {JOBS} jobs and install into {prefix}",
            f"{env} && cd {build}/openmpi-{version} && ./configure --prefix={prefix} --enable-mpi-fortran=all "
            "--with-pmix=internal --with-hwloc=internal CC=gcc CXX=g++ FC=gfortran "
            f"&& nice -n 19 make -j {JOBS} && make install && {prefix}/bin/mpifort --version | head -1",
        ),
        (
            f"Lmod module openmpi/{version}-gnu{gcc_version}",
            _modulefile(
                "openmpi",
                f"{version}-gnu{gcc_version}",
                {old_version: version, old_gcc: gcc_version},
            )
            if template
            else f"echo 'no openmpi modulefile to copy in {modules}'",
        ),
    ]


def _nvhpc(version: str) -> list[tuple[str, str]]:
    packages = "https://developer.download.nvidia.com/hpc-sdk/ubuntu/amd64/"
    text = fetch(packages + "Packages").decode("utf-8", "replace")
    name = "nvhpc-" + version.replace(".", "-")
    stanza = next(
        (
            s
            for s in text.split("\n\n")
            if re.search(rf"^Package: {name}$", s, re.MULTILINE)
        ),
        "",
    )
    filename = re.search(r"^Filename: \./(\S+)$", stanza, re.MULTILINE)
    digest = re.search(r"^SHA256: (\S+)$", stanza, re.MULTILINE)
    if not (filename and digest):
        raise NotInstallable(f"{name} is not in NVIDIA's apt repository")
    deb = os.path.expanduser(f"~/.cache/fortran-toolchains/build/{filename.group(1)}")
    newest = (
        sorted(
            (
                f[:-4]
                for f in os.listdir(os.path.join(MODULES, "nvhpc"))
                if re.fullmatch(r"\d+\.\d+\.lua", f)
            ),
            key=version_key,
        )[-1]
        if os.path.isdir(os.path.join(MODULES, "nvhpc"))
        else ""
    )
    return [
        (
            f"download {filename.group(1)} (several GB, sha256 of the repository)",
            f"mkdir -p {os.path.dirname(deb)} && curl -fsSLo {deb} {packages}{filename.group(1)} && "
            f"echo '{digest.group(1)}  {deb}' | sha256sum -c -",
        ),
        (
            f"install into /opt/nvidia/hpc_sdk/Linux_x86_64/{version} (sudo)",
            f"sudo apt-get install -y {deb}",
        ),
        (
            f"Lmod module nvhpc/{version}",
            _modulefile("nvhpc", version, {newest: version} if newest else {}),
        ),
    ]


def _intel(packages: tuple[str, ...], version: str) -> list[tuple[str, str]]:
    """Intel's apt packages of the version's series, each at that exact version: the compiler's Fortran and C/C++ parts
    (ifx and icx) move together, as the runtime and the development files of Intel MPI."""
    series = ".".join(version.split(".")[:2])
    names = [f"{package}-{series}" for package in packages]
    # the exact package version (2026.2.1-990) of each: apt picks it among the repository's builds of that version
    exact = " ".join(
        f"\"{name}=$(apt-cache madison {name} | awk '{{print $3}}' | grep -E '^{re.escape(version)}-' | head -1)\""
        for name in names
    )
    return [
        (
            f"apt (Intel): {', '.join(names)} at {version}",
            f"sudo apt-get update -q && sudo apt-get install -y {exact}",
        )
    ]


def _node(version: str) -> list[tuple[str, str]]:
    return [
        (
            f"nvm: node {version}, the default",
            f"source ~/.nvm/nvm.sh && nvm install {version} && nvm alias default {version}",
        )
    ]


def _never(how: str):
    def recipe(version: str) -> list[tuple[str, str]]:
        raise NotInstallable(how)

    return recipe


RECIPES = {
    "FOBIS": lambda v: _pipx("FoBiS.py", v),
    "FORD": lambda v: _pipx("ford", v),
    "FORMAL": lambda v: _pipx("formal-ford2vitepress", v),
    "CMAKE": lambda v: _pipx("cmake", v),
    "NINJA": lambda v: _pipx("ninja", v),
    "FPM": lambda v: _fpm(v),
    "SHELLCHECK": lambda v: _binary(
        f"https://github.com/koalaman/shellcheck/releases/download/v{v}/shellcheck-v{v}.linux.x86_64.tar.xz",
        "shellcheck",
        archive_member=f"shellcheck-v{v}/shellcheck",
    ),
    "FISH": lambda v: _apt_upgrade("fish"),
    "PWSH": lambda v: _apt_upgrade("powershell"),
    "NODE": _node,
    "IFX": lambda v: _intel(
        ("intel-oneapi-compiler-fortran", "intel-oneapi-compiler-dpcpp-cpp"), v
    ),
    "INTEL_MPI": lambda v: _intel(("intel-oneapi-mpi", "intel-oneapi-mpi-devel"), v),
    "NVHPC": _nvhpc,
    "GCC": _gcc,
    "OPENMPI": _openmpi,
    "CUDA": _never("CUDA comes with NVHPC: install NVHPC"),
    "NVHPC_NG": _never(
        "the beta is installed by hand, from the tarball of developer.nvidia.com/hpc-sdk/releases/ngbeta (its own "
        "/opt/nvidia/hpc_sdk/Linux_x86_64/<version>)"
    ),
    "CUDA_NG": _never("CUDA comes with NVHPC_NG: install NVHPC_NG"),
    "UBUNTU": _never(
        "a distribution upgrade (do-release-upgrade) is yours to run, and the images follow WSL's Ubuntu"
    ),
    "ZSH": _never("zsh is Ubuntu's package: apt upgrades it"),
    "HDF5": _never(
        "HDF5 is ADAM's develop build: ADAM's scripts/hdf5_build.sh (see its toolchain notes)"
    ),
    "NUMPY": _never(
        "numpy lives in ADAM's regression venv (exe/.regression-venv): upgrade it there"
    ),
    "H5PY": _never(
        "h5py lives in ADAM's regression venv (exe/.regression-venv): upgrade it there"
    ),
}


def install(requests: list[str], yes: bool, local: dict[str, str]) -> int:
    """Print the plan of each requested component and, with *yes*, run it; exit status 1 when one fails."""
    failed = 0
    if [r.lower() for r in requests] == [
        "all"
    ]:  # every component with a newer upstream release
        with ThreadPoolExecutor(max_workers=6) as pool:
            rows = list(pool.map(lambda key: compare(key, local[key]), local))
        requests = [
            row["component"] for row in rows if row["status"] == "NEWER UPSTREAM"
        ]
        print(f"newer upstream: {', '.join(requests) or 'nothing'}\n")
    for request in requests:
        key, _, version = request.partition("=")
        key = key.upper()
        if key not in RECIPES:
            print(f"{key}: unknown component (one of {', '.join(sorted(RECIPES))})")
            failed = 1
            continue
        try:
            if not version:
                row = compare(key, local.get(key, ""))
                if row["status"] == "unknown":
                    raise NotInstallable(
                        f"the upstream version cannot be read: {row['note']}"
                    )
                version = row["upstream"]
                if row["status"] in ("current", "ahead"):
                    print(
                        f"{key}: WSL has {local.get(key)}, upstream {version}: nothing to install"
                    )
                    continue
            steps = RECIPES[key](version)
        except NotInstallable as error:
            print(f"{key}: not installed by this script: {error}")
            continue
        except Exception as error:  # noqa: BLE001 - a source read by a recipe
            print(f"{key}: cannot plan the install: {type(error).__name__}: {error}")
            failed = 1
            continue
        print(f"{key} {local.get(key) or '-'} -> {version}")
        os.makedirs(LOGS, exist_ok=True)
        log = os.path.join(LOGS, f"{key.lower()}-{version}.log")
        for description, command in steps:
            print(f"  - {description}\n      {command}")
            if not yes:
                continue
            with open(log, "a", encoding="utf-8") as out:
                out.write(f"\n$ {command}\n")
                out.flush()
                run = subprocess.run(
                    ["bash", "-c", f"set -euo pipefail; {command}"],
                    stdout=out,
                    stderr=out,
                    check=False,
                )
            if run.returncode != 0:
                print(f"    failed (exit {run.returncode}): see {log}")
                failed = 1
                break
        else:
            if yes:
                print(f"  installed ({log}); then: scripts/wsl-versions.sh --write")
    if not yes:
        print("\nnothing was run: add --yes to install")
    return failed


if __name__ == "__main__":
    sys.exit(main())
