#!/usr/bin/env python
"""Benchmark 04 (VMC optimizer): make the two Hamiltonians once, through AiiDA.

Per system:
    dft   <NN_system>/run_pyscf.py, run once by scripts/run_dft.py: rMD17 frame 0, ccECP ccecp-cc-pVDZ (Cartesian), LDA
    wf    jqmc-tool trexio convert-to with J2 (exp, 1.0) + J3 (ao-small); the Jastrow values are the converter's
          initial ones and are not optimized (the solver time depends on the parameter and sample counts only)
The steps are kept in the AiiDA group jqmc-bench/prepare/04_naphthalene_aspirin/<ID>/<machine>.

Usage:
    python run_prepare.py <machine> [NN_system ...] --jqmc <ID>           submit and wait (resumable)
    python run_prepare.py <machine> [NN_system ...] --jqmc <ID> --fetch   copy the Hamiltonians to
                                         <NN_system>/hamiltonian_data_cart.h5 (git-ignored)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "..", "..", "scripts")
sys.path.insert(0, SCRIPTS)
from aiida_dag import EXTRA  # noqa: E402
from valid_aiida import Validation, main_args  # noqa: E402

CASE = "04_naphthalene_aspirin"
# (system, TREXIO file and pyscf log written by run_pyscf.py)
SYSTEMS = [
    ("01_naphthalene", "naphthalene_ccecp_ccpvdz_cart.h5", "naphthalene.out"),
    ("02_aspirin", "aspirin_ccecp_ccpvdz_cart.h5", "aspirin.out"),
]
CONVERT = {"-j2": 1.0, "--jastrow-2b-type": "exp", "-j3": "ao-small"}
# only the pyscf and jqmc-tool steps run; the layout is required by Validation but not used
LAYOUT = {"resources": {"num_machines": 1, "num_mpiprocs_per_machine": 1}, "nw": 1, "wall": 3600}


def fetch(v, systems):
    group = v.orm.load_group(v.group)
    nodes = {(n.base.extras.get(EXTRA, {}).get("system"), n.base.extras.get(EXTRA, {}).get("step")): n
             for n in group.nodes}
    for system in systems:
        node = nodes.get((system, "wf"))
        if node is None or not node.is_finished_ok:
            sys.exit(f"{system}: the wf step is missing or not finished ok in {v.group}")
        out = os.path.join(HERE, system, "hamiltonian_data_cart.h5")
        with node.outputs.output_hamiltonian.open(mode="rb") as src, open(out, "wb") as dst:
            dst.write(src.read())
        print(f"{system}: {out} (wf step pk {node.pk})")


def main():
    a = main_args(CASE, [s for s, *_ in SYSTEMS], extra={"--fetch": dict(action="store_true")})
    v = Validation(CASE, a.machine, a.jqmc, {a.machine: LAYOUT})
    v.group = f"jqmc-bench/prepare/{CASE}/{a.jqmc}/{a.machine}"
    if a.fetch:
        fetch(v, a.systems)
        return
    steps = []
    for system, trexio, log in SYSTEMS:
        if system not in a.systems:
            continue
        steps.append(v.trexio_to_hamiltonian(system, os.path.join(HERE, system), trexio, CONVERT, step="wf"))
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
