#!/usr/bin/env python3
"""Download the pseudopotentials (UPF) of pseudopotentials.toml into the data tree; they are not kept in git.

    python scripts/fetch_pseudopotentials.py [--manifest pseudopotentials.toml]

Each file is downloaded once from its ``url``, checked against its ``sha256`` and written at every path of its
``locations`` (relative to the manifest). A location that already holds the right file is left alone.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str) -> bytes:
    """urllib, or curl when Python's certificate store does not verify the server (curl uses the system's)."""
    try:
        with urllib.request.urlopen(url, timeout=120) as response:
            return response.read()
    except urllib.error.URLError:
        if not shutil.which("curl"):
            raise
        return subprocess.run(["curl", "-fsSL", "--max-time", "120", url], check=True, capture_output=True).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=os.path.join(ROOT, "pseudopotentials.toml"))
    a = ap.parse_args()
    base = os.path.dirname(os.path.abspath(a.manifest))
    with open(a.manifest, "rb") as handle:
        entries = tomllib.load(handle)["pseudopotential"]
    for entry in entries:
        paths = [os.path.join(base, p) for p in entry["locations"]]
        missing = [p for p in paths if not (os.path.isfile(p) and sha256(open(p, "rb").read()) == entry["sha256"])]
        if not missing:
            continue
        data = download(entry["url"])
        if sha256(data) != entry["sha256"]:
            sys.exit(f"{entry['name']}: {entry['url']} does not match its sha256 (upstream file changed?)")
        for path in missing:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
        print(f"{entry['name']}: {len(missing)} location(s)")


if __name__ == "__main__":
    main()
