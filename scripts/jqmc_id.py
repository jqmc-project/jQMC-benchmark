#!/usr/bin/env python3
"""Print the campaign ID of a jQMC checkout: <YYYYMMDD>_<short hash> (commit date + hash).

Usage: python scripts/jqmc_id.py /path/to/jQMC [--long]
The ID names the work/ and results/ directories of one campaign; IDs sort chronologically by commit date.
"""
import argparse, subprocess, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", help="path to the jQMC git checkout under test")
    ap.add_argument("--long", action="store_true", help="use the full 40-character hash")
    a = ap.parse_args()
    fmt = "%cd_%H" if a.long else "%cd_%h"
    try:
        out = subprocess.check_output(["git", "-C", a.repo, "log", "-1", f"--format={fmt}", "--date=format:%Y%m%d"], text=True).strip()
        dirty = subprocess.run(["git", "-C", a.repo, "diff", "--quiet", "HEAD"]).returncode != 0
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        sys.exit(f"not a git checkout: {a.repo} ({e})")
    if dirty:
        print("warning: working tree has uncommitted changes; the ID names the last commit only", file=sys.stderr)
    print(out)


if __name__ == "__main__":
    main()
