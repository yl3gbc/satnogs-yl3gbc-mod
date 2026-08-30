from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLCHAINS = ROOT / "toolchains"

def _run(args: tuple[str, ...], *, cwd: Path | None = None, env: dict[str, str] | None = None) -> None:
    print("RUN:", " ".join(args), flush=True)
    subprocess.run(args, check=True, cwd=cwd, env=env)

def _capture(args: tuple[str, ...]) -> str:
    return subprocess.run(args, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout.strip()

def install_uv(version: str) -> None:
    cargo = shutil.which("cargo")
    if cargo is None:
        raise RuntimeError("cargo is not available")
    _run((cargo, "install", "--locked", "--force", "--version", version, "uv"))

def sync_workspace(python: Path) -> None:
    uv = shutil.which("uv")
    if uv is None:
        raise RuntimeError("uv is not available")
    env = os.environ.copy()
    env["UV_PYTHON"] = str(python)
    _run((uv, "lock", "--upgrade"), cwd=ROOT, env=env)
    _run((uv, "sync", "--all-packages"), cwd=ROOT, env=env)

def _activate_python(prefix: Path) -> None:
    current = TOOLCHAINS / "prefix" / "python-current"
    temporary = TOOLCHAINS / "prefix" / ".python-current.next"
    if current.exists() and not current.is_symlink():
        raise RuntimeError(f"refusing to replace non-symlink: {current}")
    if temporary.is_symlink():
        temporary.unlink()
    elif temporary.exists():
        raise RuntimeError(f"unsafe temporary path: {temporary}")
    temporary.symlink_to(prefix.name, target_is_directory=True)
    os.replace(temporary, current)

def build_python(version: str) -> Path:
    minor = ".".join(version.split(".")[:2])
    source = TOOLCHAINS / "src" / f"Python-{version}"
    build = TOOLCHAINS / "build" / f"python-{version}"
    prefix = TOOLCHAINS / "prefix" / f"python-{version}"
    executable = prefix / "bin" / f"python{minor}"
    if executable.is_file():
        if _capture((str(executable), "--version")) != f"Python {version}":
            raise RuntimeError(f"invalid existing Python installation: {executable}")
        _activate_python(prefix)
        return executable
    if not source.exists():
        _run(("git", "clone", "--depth", "1", "--branch", f"v{version}", "https://github.com/python/cpython.git", str(source)))
    build.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["PKG_CONFIG_PATH"] = "/usr/local/lib/pkgconfig:/usr/local/lib64/pkgconfig:"
    env["CPPFLAGS"] = "-I/usr/local/include"
    env["LDFLAGS"] = f"-L/usr/local/lib -Wl,-rpath,{prefix}/lib -Wl,-rpath,/usr/local/lib"
    if not (build / "Makefile").is_file():
        _run((str(source / "configure"), f"--prefix={prefix}", "--enable-shared", "--enable-optimizations", "--with-lto=full", "--with-ensurepip=install", "--enable-loadable-sqlite-extensions"), cwd=build, env=env)
    _run(("make", f"-j{max(1, os.cpu_count() or 1)}"), cwd=build, env=env)
    _run(("make", "install"), cwd=build, env=env)
    if _capture((str(executable), "--version")) != f"Python {version}":
        raise RuntimeError(f"Python verification failed: {executable}")
    _activate_python(prefix)
    return executable
