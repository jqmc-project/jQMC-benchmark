#!/usr/bin/env python3
"""Print the software environment of a jQMC build as JSON (for the documentation site).

Run it with the Python of the environment the jobs use, after the same module loads as the jobs (e.g. on Genkai:
module load gcc ompi; conda activate <env>), and save the output as results/environment/<jqmc ID>/<machine>.json:

    python scripts/probe_environment.py --machine genkai-c > results/environment/<ID>/genkai-c.json

Only versions are recorded, no paths or host names. Hardware is not probed here: the documentation site gives the
public specifications of each machine.
"""
import argparse
import importlib
import json
import platform
import re
import shutil
import subprocess
import sys


def version(module):
    try:
        return getattr(importlib.import_module(module), "__version__", None)
    except Exception:  # noqa: BLE001  (a missing or broken package is recorded as null)
        return None


def dist_version(*names):
    """Installed version of the first distribution found (for packages without __version__)."""
    from importlib import metadata
    for name in names:
        try:
            return metadata.version(name)
        except metadata.PackageNotFoundError:
            continue
    return None


def command(*args):
    if not shutil.which(args[0]):
        return None
    try:
        out = subprocess.run(args, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception:  # noqa: BLE001
        return None
    return out.splitlines()[0].strip() if out else None


def mpi_library():
    try:
        from mpi4py import MPI
        # first line up to the first comma: "Open MPI v4.1.6" (the rest names the packager's user and build host)
        return MPI.Get_library_version().replace("\0", "").strip().splitlines()[0].split(",")[0].strip()
    except Exception:  # noqa: BLE001
        return None


def jax_backend():
    try:
        import jax
        devs = jax.devices()
        return dict(backend=jax.default_backend(), devices=sorted({d.device_kind for d in devs}))
    except Exception:  # noqa: BLE001
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--machine", required=True)
    a = ap.parse_args()
    jqmc_info = command("jqmc", "--version")
    rustc = command("rustc", "--version")
    nvidia = command("nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader")
    cuda_plugin = dist_version("jax-cuda12-plugin", "jax-cuda13-plugin")
    env = {
        "machine": a.machine,
        "jqmc": re.sub(r"^version\s*=\s*", "", jqmc_info) if jqmc_info else None,
        "python": platform.python_version(),
        "jax": version("jax"),
        "jaxlib": version("jaxlib"),
        "jax_cuda_plugin": cuda_plugin,
        "numpy": version("numpy"),
        "mpi4py": version("mpi4py"),
        "mpi_library": mpi_library(),
        "rustc": re.sub(r"\s*\(.*\)$", "", rustc) if rustc else None,
        "nvidia_driver": nvidia.split(",")[1].strip() if nvidia and "," in nvidia else None,
        "jax_devices": jax_backend(),
        "os": f"{platform.system()} {platform.release().split('-')[0]}",
    }
    json.dump(env, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
