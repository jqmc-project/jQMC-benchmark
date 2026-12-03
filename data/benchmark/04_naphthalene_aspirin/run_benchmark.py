#!/usr/bin/env python
"""Benchmark 04, VMC optimizer: time of one SR / LM optimization step (AiiDA), without the MCMC sampling.

The systems are chosen for the optimizer, not shared with the MCMC / LRDMC cases. Naphthalene and aspirin are
taken from the rMD17 frame 0 geometry, with ccECP ccecp-cc-pVDZ (Cartesian), LDA orbitals and J2 + J3 on the
AO basis. Two parameter sets per molecule, on the same Hamiltonian (the "orbitals" axis of the tables), with
jQMC's "Number of variational parameters" / "real optimization coordinates" (the solver size):
    j     J2 + J3                       naphthalene  7141 /  3655, aspirin 10507 /  5356
    jmo   J2 + J3 + MO coefficients     naphthalene 11461 /  7975, aspirin 18055 / 12904
The parameter values need not be optimized: the solver time depends on the number of parameters and samples, not on their values.
The input of both sets is <NN_system>/hamiltonian_data_cart.h5 (made by run_prepare.py; see README.md).
Per system and precision, scripts/bench_aiida.py vmc_opt_runs submits one optimization step each of
    vmc_sr        SR (stochastic reconfiguration), CG solver
    vmc_lm        linear method, subspace dimension 20
    vmc_lm_full   linear method, full
with a fixed TOTAL sample count (VMC_TOTAL_SAMPLES = walkers x ranks x measurements) on every machine.
The result is jQMC's optimizer timers: opt_ms = gF + optimizer + parameter update (sampling and E are recorded).

Usage:  python run_benchmark.py <machine> [NN_system ...] --run <N> --jqmc <YYYYMMDD_hash>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from bench_aiida import STANDARD_NW, STANDARD_PARAMS, Case, main  # noqa: E402

J2_J3 = dict(opt_J1_param=False, opt_J2_param=True, opt_J3_param=True)


def hamiltonian(system, orb, ctx):
    path = os.path.join(HERE, system, "hamiltonian_data_cart.h5")  # j and jmo: same Hamiltonian
    if not os.path.isfile(path):
        sys.exit(f"missing {path}: see README.md")
    return path


CASE = Case(
    key="04_naphthalene_aspirin",
    periodic=False,
    systems=["01_naphthalene", "02_aspirin"],
    orbitals=["j", "jmo"],  # parameter sets (see the docstring)
    nw=STANDARD_NW,
    params=dict(STANDARD_PARAMS, mcmc_dt=2.0, vmc_total_samples=16384, vmc_warmup=10, vmc_bin_blocks=10,
                vmc_num_mcmc_per_measurement=40, lm_subspace_dim=20, opt_flags=J2_J3,
                opt_flags_by_orb={"j": J2_J3, "jmo": dict(J2_J3, opt_geminal=True)}),
    hamiltonian=hamiltonian,
    vmc_opt=True,
)

if __name__ == "__main__":
    main(CASE)
