#!/usr/bin/env python3
"""Collect the TurboRVB reference runs of benchmark 01 (water clusters) into one JSON file.

The TurboRVB runs are those of the jQMC v0.2.2 paper code comparison (Genkai): the same wave function as the jQMC
benchmark (pyscf LDA orbitals, the TurboRVB-optimized J2 + J3 Jastrow stored in data/benchmark/01_water_clusters),
spherical GTOs, full precision, VMC and LRDMC (T-move, a = 0.3, fixed-number branching). Their raw output is not part
of this repository; this script reads the already reblocked files of each run directory. Only the CPU runs are
used (the TurboRVB GPU runs are not):

    <compound>/turbo_sphe_cpu/{vmc-workflow,lrdmc-tmove-workflow-bra}       Genkai-C, 1 node

    out_vmc_1 / out_fn_1   "Total time with no initialization = t"   -> elapsed_s
    pip0.d / pip0_fn.d     last "Energy = E dE", "number of bins read = n"  (forcevmc.sh 10 5 1 / forcefn.sh 10 5 5 1)

    python scripts/extract_turborvb.py <comparison dir> [-o data/benchmark/01_water_clusters/turborvb_reference.json]

Only what the comparison uses is kept (as in the paper notebook): the energy and its error, the elapsed time and
the generation counts, from which the time to reach sigma(E) = 1 mHa is projected,
(energy_error / 1 mHa)^2 * elapsed_s * n_net / n_total.
"""
import argparse
import json
import os
import re

SYSTEMS = {  # comparison directory -> benchmark system
    "01water": "01_H2O_1", "02water_water": "02_H2O_2", "03water_cluster_4": "03_H2O_4",
    "04water_cluster_6": "04_H2O_6", "05water_cluster_8": "05_H2O_8", "06water_cluster_20": "06_H2O_20",
}
DEVICES = {
    "cpu": ("turbo_sphe_cpu", "genkai-c", "1 node: 120 MPI ranks x 1 thread, 1 walker per rank"),
}
KINDS = {  # kind -> (run dir, output, reblocked file, bin length, first bin used)
    "mcmc": ("vmc-workflow", "out_vmc_1", "pip0.d", 10, 5),
    "lrdmc_bra": ("lrdmc-tmove-workflow-bra", "out_fn_1", "pip0_fn.d", 10, 5),
}
NUM = r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)"
TIME_RE = re.compile(rf"^\s*Total time with no initialization\s*=\s*{NUM}\s*$")
ENERGY_RE = re.compile(rf"^\s*Energy\s*=\s*{NUM}\s+{NUM}\s*$")
NBINS_RE = re.compile(r"^\s*number of bins read\s*=\s*(\d+)\s*$")
VERSION_RE = re.compile(r"TurboRVB version\s+(\S+)\s+git rev\.\s+(\w+)")


def last_match(path, regex):
    found = None
    with open(path, errors="replace") as f:
        for line in f:
            m = regex.search(line)
            if m:
                found = m.groups()
    return found


def entry(run_dir, kind):
    sub, out, pip, bin_length, init_bin = KINDS[kind]
    wd = os.path.join(run_dir, sub)
    elapsed = last_match(os.path.join(wd, out), TIME_RE)
    energy = last_match(os.path.join(wd, pip), ENERGY_RE)
    nbins = last_match(os.path.join(wd, pip), NBINS_RE)
    version = last_match(os.path.join(wd, out), VERSION_RE)
    if not (elapsed and energy and nbins):
        return dict(kind=kind, status="missing")
    n_net = int(nbins[0]) * bin_length
    n_total = (int(nbins[0]) + init_bin - 1) * bin_length
    return dict(kind=kind, status="completed", energy=float(energy[0]), energy_error=float(energy[1]),
                elapsed_s=float(elapsed[0]), n_total=n_total, n_net=n_net,
                turborvb_version=f"{version[0]} ({version[1]})" if version else None)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("root", help="comparison directory holding 01water ... 06water_cluster_20")
    ap.add_argument("-o", "--output", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data",
                                                           "benchmark", "01_water_clusters", "turborvb_reference.json"))
    a = ap.parse_args()
    entries = []
    for comp, system in SYSTEMS.items():
        for device, (sub, _, _) in DEVICES.items():
            run_dir = os.path.join(a.root, comp, sub)
            for kind in KINDS:
                en = entry(run_dir, kind)
                entries.append(dict(system=system, device=device, **en))
    doc = dict(
        code="TurboRVB",
        description="TurboRVB reference runs of benchmark 01 (jQMC v0.2.2 paper code comparison, Genkai): same wave "
                    "function as the jQMC benchmark (spherical GTOs), VMC and LRDMC (T-move, a = 0.3, fixed-number "
                    "branching). elapsed_s excludes initialization; n_total/n_net are generations with/without the "
                    "discarded warm-up bins.",
        orbitals="sphe", precision="fp64",
        machines={dev: dict(machine=m, layout=lay) for dev, (_, m, lay) in DEVICES.items()},
        reblocking=dict(mcmc="forcevmc.sh 10 5 1", lrdmc_bra="forcefn.sh 10 5 5 1"),
        entries=entries,
    )
    with open(a.output, "w") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    done = sum(e["status"] == "completed" for e in entries)
    print(f"{a.output}: {done}/{len(entries)} entries")


if __name__ == "__main__":
    main()
