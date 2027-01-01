#!/usr/bin/env python3
"""
Environment diagnostics for ComfyUI-StalkerVr.

Checks, in order:
    1. Python interpreter version.
    2. PyTorch availability.
    3. PyTorch version.
    4. CUDA availability through PyTorch.
    5. Expected project directories.

The script is strictly read-only: it installs nothing, imports no project code,
loads no ComfyUI host module and writes nothing to disk.

Usage:
    /mnt/ai/ComfyUI/.venv/bin/python scripts/check_environment.py

Exit status:
    0 - no critical failure, warnings are allowed
    1 - at least one critical check failed
"""

import importlib.util
import platform
import re
import sys
from pathlib import Path
from typing import NamedTuple, Optional

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# ComfyUI declares requires-python = ">=3.10" in its own pyproject.toml.
MINIMUM_PYTHON = (3, 10)

# Directories this pack needs at runtime; data/ is created on demand.
REQUIRED_DIRS = ("nodes", "common", "config", "web")

OK = "OK"
WARN = "WARN"
FAIL = "FAIL"
INFO = "INFO"


class CheckResult(NamedTuple):
    status: str
    title: str
    details: str
    critical: bool


def report(result: CheckResult) -> None:
    print(f"[{result.status:<4}] {result.title}: {result.details}")


def check_python() -> CheckResult:
    minimum = ".".join(str(part) for part in MINIMUM_PYTHON)
    details = f"Python {platform.python_version()} ({platform.python_implementation()}), required >= {minimum}"
    if sys.version_info[:2] < MINIMUM_PYTHON:
        return CheckResult(FAIL, "python version", details, True)
    return CheckResult(OK, "python version", details, False)


def check_torch_availability() -> CheckResult:
    spec = importlib.util.find_spec("torch")
    if spec is None:
        return CheckResult(FAIL, "pytorch available", "torch is not installed", True)
    return CheckResult(OK, "pytorch available", f"torch found at {spec.origin}", False)


def import_torch():
    """Import torch. Returns (module, None) or (None, error message)."""
    try:
        import torch
    except (ImportError, OSError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    return torch, None


def check_torch_version(torch_module) -> CheckResult:
    version = getattr(torch_module, "__version__", None)
    if not version:
        return CheckResult(FAIL, "pytorch version", "torch was imported but exposes no __version__", True)
    cuda_build = torch_build_cuda(torch_module)
    details = str(version)
    details += f" (CUDA build {cuda_build})" if cuda_build else " (this build has no CUDA support)"
    return CheckResult(OK, "pytorch version", details, False)


def torch_build_cuda(torch_module) -> Optional[str]:
    return getattr(getattr(torch_module, "version", None), "cuda", None)


def check_cuda(torch_module) -> CheckResult:
    build = torch_build_cuda(torch_module)
    try:
        available = bool(torch_module.cuda.is_available())
    except (AttributeError, RuntimeError, OSError) as exc:
        return CheckResult(WARN, "cuda available", f"CUDA probe failed: {type(exc).__name__}: {exc}", False)
    if not available:
        if build:
            return CheckResult(
                WARN,
                "cuda available",
                f"torch is a CUDA {build} build, but no usable CUDA device was found; expect CPU inference",
                False,
            )
        return CheckResult(WARN, "cuda available", "this PyTorch build has no CUDA support; expect CPU inference", False)
    names = []
    for index in range(torch_module.cuda.device_count()):
        try:
            names.append(torch_module.cuda.get_device_name(index))
        except RuntimeError as exc:
            names.append(f"device {index}: unreadable ({exc})")
    devices = ", ".join(names) if names else "none reported"
    return CheckResult(OK, "cuda available", f"CUDA {build or 'unknown'} on {len(names)} device(s): {devices}", False)


def check_project_dirs() -> CheckResult:
    missing = [name for name in REQUIRED_DIRS if not (PROJECT_ROOT / name).is_dir()]
    if missing:
        return CheckResult(FAIL, "project directories", f"missing: {', '.join(missing)}", True)
    return CheckResult(OK, "project directories", f"{PROJECT_ROOT.name} contains {', '.join(REQUIRED_DIRS)}", False)


def comfyui_host_info() -> CheckResult:
    """Informational only: ComfyUI version taken from the host version file."""
    host_root = PROJECT_ROOT.parent.parent
    version_file = host_root / "comfyui_version.py"
    if not version_file.is_file():
        return CheckResult(INFO, "comfyui host", f"no comfyui_version.py found in {host_root}", False)
    try:
        text = version_file.read_text(encoding="utf-8")
    except OSError as exc:
        return CheckResult(INFO, "comfyui host", f"cannot read {version_file}: {exc}", False)
    match = re.search(r"__version__\s*=\s*[\"']([^\"']+)[\"']", text)
    if not match:
        return CheckResult(INFO, "comfyui host", f"{version_file} declares no __version__", False)
    return CheckResult(INFO, "comfyui host", f"ComfyUI {match.group(1)} at {host_root}", False)


def main() -> int:
    print("ComfyUI-StalkerVr environment diagnostics")
    print(f"  interpreter : {sys.executable}")
    print(f"  project root: {PROJECT_ROOT}")
    print(f"  platform    : {platform.platform()}")
    print()

    results = [check_python(), check_torch_availability()]

    torch_module, import_error = (None, None)
    if results[-1].status == OK:
        torch_module, import_error = import_torch()
        if torch_module is None:
            results.append(CheckResult(FAIL, "pytorch import", f"import failed: {import_error}", True))

    if torch_module is None:
        results.append(CheckResult(FAIL, "pytorch version", "PyTorch is unavailable", True))
        results.append(CheckResult(FAIL, "cuda available", "PyTorch is unavailable", True))
    else:
        results.append(check_torch_version(torch_module))
        results.append(check_cuda(torch_module))

    results.append(check_project_dirs())
    results.append(comfyui_host_info())

    for result in results:
        report(result)

    critical_failures = [result for result in results if result.status == FAIL and result.critical]
    warnings = [result for result in results if result.status == WARN]
    print()
    print(f"critical failures: {len(critical_failures)}, warnings: {len(warnings)}")
    for result in critical_failures:
        print(f"  critical: {result.title} - {result.details}")
    for result in warnings:
        print(f"  warning : {result.title} - {result.details}")

    return 1 if critical_failures else 0


if __name__ == "__main__":
    sys.exit(main())
