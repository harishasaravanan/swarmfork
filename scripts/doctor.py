"""Environment and readiness diagnostics for SwarmFork (`python -m swarmfork doctor`)."""

from __future__ import annotations

import importlib
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

REQUIRED_MODULES = [
    "numpy",
    "networkx",
    "pydantic",
    "jsonschema",
    "yaml",
    "fastapi",
    "uvicorn",
    "httpx",
    "websockets",
    "matplotlib",
    "pytest",
    "ruff",
]

OPTIONAL_MODULES = [
    "sklearn",
    "pandas",
]

REQUIRED_CONTRACTS = [
    "contracts/event.schema.json",
    "contracts/bundle.schema.json",
    "contracts/autowin.schema.json",
]


def check_python() -> tuple[bool, str]:
    """Verify Python >= 3.10 (AGENTS.md §2)."""
    ver = sys.version_info
    ok = (ver.major, ver.minor) >= (3, 10)
    return ok, f"Python {ver.major}.{ver.minor}.{ver.micro} (require >= 3.10)"


def check_packages() -> tuple[bool, str]:
    """Verify core imports and `pip check`."""
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
    missing = []
    for mod in REQUIRED_MODULES:
        try:
            importlib.import_module(mod)
        except Exception as exc:
            missing.append(f"{mod} ({exc})")

    opt_status = []
    for mod in OPTIONAL_MODULES:
        try:
            importlib.import_module(mod)
            opt_status.append(f"{mod}=ok")
        except Exception:
            opt_status.append(f"{mod}=missing(fallback_ready)")

    pip_ok = True
    pip_msg = "pip check ok"
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "check"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            pip_ok = False
            pip_msg = proc.stdout.strip() or proc.stderr.strip() or "pip check failed"
    except Exception as exc:
        pip_ok = False
        pip_msg = f"pip check error: {exc}"

    ok = (not missing) and pip_ok
    detail = (
        f"missing={missing or 'none'}, {pip_msg}, optional=[{', '.join(opt_status)}]"
    )
    return ok, detail


def check_port(port: int = 8000) -> tuple[bool, str]:
    """Check whether TCP port 8000 is free to bind."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
            return True, f"port {port} is free"
        except OSError as exc:
            return False, f"port {port} unavailable: {exc}"


def check_disk(min_gb: float = 2.0) -> tuple[bool, str]:
    """Check available disk space in the repository directory."""
    usage = shutil.disk_usage(Path.cwd())
    free_gb = usage.free / (1024**3)
    return free_gb >= min_gb, f"{free_gb:.1f} GB free (require >= {min_gb:.1f} GB)"


def check_llm_mode(root: Path) -> tuple[bool, str]:
    """Read config.yaml if present and report LLM mode (never fails without key)."""
    cfg_path = root / "config.yaml"
    if not cfg_path.exists():
        return True, "config.yaml not yet created (expected before T0.2); default mode=off"
    try:
        import yaml

        data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        mode = (data.get("llm") or {}).get("mode", "off")
        return True, f"llm.mode={mode} (offline-safe, no API key required)"
    except Exception as exc:
        return False, f"failed to parse config.yaml: {exc}"


def check_contracts(root: Path) -> tuple[bool, str]:
    """Report presence of frozen schemas (informational before T0.2)."""
    missing = [rel for rel in REQUIRED_CONTRACTS if not (root / rel).exists()]
    if not missing:
        return True, "all 3 schema contracts present"
    return True, f"pending T0.2 contracts: {missing}"


def run_doctor(root: Path | None = None) -> int:
    """Run all device and workspace checks and return exit code 0 if all pass."""
    repo_root = root or Path.cwd()
    checks = [
        ("python", check_python()),
        ("packages", check_packages()),
        ("port_8000", check_port(8000)),
        ("disk", check_disk(2.0)),
        ("llm", check_llm_mode(repo_root)),
        ("contracts", check_contracts(repo_root)),
    ]
    all_ok = True
    print("SwarmFork Doctor")
    print("=" * 40)
    for name, (ok, msg) in checks:
        status = "PASS" if ok else "FAIL"
        if not ok:
            all_ok = False
        print(f"[{status}] {name:10s}: {msg}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(run_doctor())
