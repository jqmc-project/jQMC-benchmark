#!/usr/bin/env python3
"""Check the format of the result JSON that the README and the documentation are made from.

    python scripts/check_results.py [--root DIR]

results/validation/<ID>/<check>.json
    {check, jqmc_id, collected, source, entries: [entry]}; an entry has system, variant, device, machine, status,
    energy, energy_error, ref_energy, ref_energy_error, ref_label, version, git_hash, note (optional: completed_at,
    extrapolation); a PES / force entry (kind "pes_force") also has max_sigma, mean_sigma, n_points, points.
results/benchmark/<case>/<ID>/run<N>_<machine>.json
    {case, jqmc_id, run, machine, device, source, collected, version, git_hash, systems, rejected_outputs};
    systems = {system: {"Ne": int, "<kind>/<orbitals>[/mixed]": measurement}}, where a measurement is
    {best_nw, by_nw: {nw: run}, failed (optional): {nw: reason}} or {status: "unsupported", note}.

A missing value is null (a table shows it as "—"). Exit status 1 when a file does not follow this format.
"""
import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from suite import BENCH_VMC_OPT, BENCHMARK, DEVICES, ID_RE, VALIDATION, case_kinds  # noqa: E402

NUM = (int, float)
OPT_NUM = (int, float, type(None))
OPT_STR = (str, type(None))
STR_OR_LIST = (str, list, type(None))

VALIDATION_TOP = {"check", "jqmc_id", "collected", "source", "entries"}
VALIDATION_ENTRY = {"system": str, "variant": str, "device": str, "machine": OPT_STR, "status": OPT_STR,
                    "energy": OPT_NUM, "energy_error": OPT_NUM, "ref_energy": OPT_NUM, "ref_energy_error": OPT_NUM,
                    "ref_label": OPT_STR, "version": OPT_STR, "git_hash": STR_OR_LIST, "note": OPT_STR}
VALIDATION_OPTIONAL = {"completed_at": OPT_STR, "extrapolation": (dict, type(None)), "kind": str}
PES_ENTRY = {"max_sigma": OPT_NUM, "mean_sigma": OPT_NUM, "n_points": OPT_NUM, "points": (list, type(None))}

BENCH_TOP = {"case", "jqmc_id", "run", "machine", "device", "source", "collected", "version", "git_hash", "systems",
             "rejected_outputs"}
BENCH_RUN = {"nw_per_proc": int, "nproc": int, "steps": int, "warmup": int, "net_sec": NUM, "throughput": NUM,
             "E": OPT_NUM, "dE": OPT_NUM, "t_1mHa_sec": OPT_NUM, "rss_peak_gb": OPT_NUM, "device_peak_gb": OPT_NUM,
             "moves_per_step": OPT_NUM, "ms_per_step": dict, "n_outputs": int, "version": OPT_STR,
             "git_hash": OPT_STR}
BENCH_OPT_RUN = {"opt_ms": OPT_NUM, "opt_ms_per_step": dict, "n_params": OPT_NUM, "sr_solves": list}


def fields(where, d, required, optional=None):
    """Errors for missing, unknown and wrongly typed fields of the dict d."""
    optional = optional or {}
    errs = [f"{where}: missing {k}" for k in required if k not in d]
    errs += [f"{where}: unknown field {k}" for k in d if k not in required and k not in optional]
    for k, t in {**required, **optional}.items():
        if k in d and not isinstance(d[k], t):
            errs.append(f"{where}: {k} = {d[k]!r} has the wrong type")
    return errs


def check_validation(path):
    d = json.load(open(path))
    errs = [f"{path}: top-level fields {sorted(d)} != {sorted(VALIDATION_TOP)}"] if set(d) != VALIDATION_TOP else []
    checks = {c["key"] for c in VALIDATION}
    if d.get("check") not in checks:
        errs.append(f"{path}: unknown check {d.get('check')!r}")
    if not re.fullmatch(ID_RE, str(d.get("jqmc_id"))):
        errs.append(f"{path}: jqmc_id {d.get('jqmc_id')!r} is not <YYYYMMDD>_<hash>")
    for i, e in enumerate(d.get("entries", [])):
        where = f"{path}: entry {i} ({e.get('system')}, {e.get('variant')}, {e.get('device')})"
        pes = e.get("kind") == "pes_force"
        errs += fields(where, e, {**VALIDATION_ENTRY, **(PES_ENTRY if pes else {})}, VALIDATION_OPTIONAL)
        if e.get("device") not in DEVICES:
            errs.append(f"{where}: device must be one of {DEVICES}")
    return errs


def check_benchmark(path):
    d = json.load(open(path))
    errs = [f"{path}: top-level fields {sorted(d)} != {sorted(BENCH_TOP)}"] if set(d) != BENCH_TOP else []
    case = BENCHMARK.get(d.get("case"))
    if case is None:
        return errs + [f"{path}: unknown case {d.get('case')!r}"]
    if not re.fullmatch(ID_RE, str(d.get("jqmc_id"))):
        errs.append(f"{path}: jqmc_id {d.get('jqmc_id')!r} is not <YYYYMMDD>_<hash>")
    if d.get("device") not in DEVICES:
        errs.append(f"{path}: device must be one of {DEVICES}")
    kinds = {k for k, _ in case_kinds(case)}
    key_re = re.compile(rf"({'|'.join(map(re.escape, kinds))})/({'|'.join(map(re.escape, case['orbitals']))})(/mixed)?")
    systems = {s for s, *_ in case["systems"]}
    for sysname, entries in d.get("systems", {}).items():
        if sysname not in systems:
            errs.append(f"{path}: unknown system {sysname!r}")
            continue
        if not isinstance(entries.get("Ne"), int):
            errs.append(f"{path}: {sysname}: Ne must be an integer")
        for key, m in entries.items():
            if key == "Ne":
                continue
            where = f"{path}: {sysname}: {key}"
            km = key_re.fullmatch(key)
            if not km:
                errs.append(f"{where}: not a <kind>/<orbitals>[/mixed] of {d['case']}")
                continue
            if m.get("status") == "unsupported":
                errs += fields(where, m, {"status": str, "note": str})
                continue
            errs += fields(where, m, {"best_nw": (int, type(None)), "by_nw": dict}, {"failed": dict})
            for nw, run in m.get("by_nw", {}).items():
                opt = BENCH_OPT_RUN if km.group(1) in BENCH_VMC_OPT else {}
                errs += fields(f"{where}: nw {nw}", run, BENCH_RUN, opt)
                if str(run.get("nw_per_proc")) != nw:
                    errs.append(f"{where}: nw {nw}: nw_per_proc = {run.get('nw_per_proc')}")
            if m.get("best_nw") is not None and str(m["best_nw"]) not in m.get("by_nw", {}):
                errs.append(f"{where}: best_nw {m['best_nw']} is not in by_nw")
            for nw, why in m.get("failed", {}).items():
                if not nw.isdigit() or not isinstance(why, str):
                    errs.append(f"{where}: failed must map walker counts to reasons")
                elif nw in m.get("by_nw", {}):
                    errs.append(f"{where}: nw {nw} is both measured and failed")
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.join(HERE, ".."), help="repository root (default: this checkout)")
    a = ap.parse_args()
    errs, n = [], 0
    for path in sorted(glob.glob(os.path.join(a.root, "results", "validation", "*", "*.json"))):
        errs += check_validation(path)
        n += 1
    for path in sorted(glob.glob(os.path.join(a.root, "results", "benchmark", "*", "*", "run*_*.json"))):
        errs += check_benchmark(path)
        n += 1
    for e in errs:
        print(e)
    print(f"{n} result files, {len(errs)} problems")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
