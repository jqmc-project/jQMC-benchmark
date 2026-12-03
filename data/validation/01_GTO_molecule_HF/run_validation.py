#!/usr/bin/env python
"""Validation check 01 (AiiDA): pyscf HF (molecule, GTO) vs jQMC MCMC with no Jastrow.

The MCMC energy of the bare HF determinant must equal the pyscf HF total energy within 3 sigma. Per system:
    dft   <NN_system>/run_pyscf.py, run once by scripts/run_dft.py: TREXIO file + log, whose HF energy is the
          reference
    wf    jqmc-tool trexio convert-to (no Jastrow)
    01_mcmc_fp64_fp32, 02_mcmc_fp64   MCMC to 1 mHa (aiida-jqmc, continued to the target), mixed and full precision
Usage: python run_validation.py <machine> [NN_system ...] --jqmc <ID>.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from valid_aiida import MCMC_TARGET_ERROR, Validation, main_args  # noqa: E402

CHECK = "01_GTO_molecule_HF"
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-c: 1 node, 1 process x 120 rayon threads, 480 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 1024 walkers on the GPU, 30 min jobs chained by continuation
LAYOUTS = {
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=480, wall=10800),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=1024, wall=1800),
}
# (system, TREXIO file written by run_pyscf.py, pyscf log = mol.output: the reference energy)
SYSTEMS = [
    ("01_water_sGTO_RHF", "water_ccecp_ccpvqz_sphe.h5", "water.out"),
    ("02_water_pGTO_RHF", "water_ccecp_ccpvqz_cart.h5", "water.out"),
    ("03_O2_sGTO_UHF", "O2_ccecp_ccpvqz_sphe.h5", "O2.out"),
    ("04_O2_pGTO_UHF", "O2_ccecp_ccpvqz_cart.h5", "O2.out"),
    ("05_O2_sGTO_ROHF", "O2_ccecp_ccpvqz_sphe.h5", "O2.out"),
    ("06_O2_pGTO_ROHF", "O2_ccecp_ccpvqz_cart.h5", "O2.out"),
    ("07_N_sGTO_UHF", "N_ccecp_ccpvqz_sphe.h5", "N.out"),
    ("08_N_pGTO_UHF", "N_ccecp_ccpvqz_cart.h5", "N.out"),
    ("09_N_sGTO_ROHF", "N_ccecp_ccpvqz_sphe.h5", "N.out"),
    ("10_N_pGTO_ROHF", "N_ccecp_ccpvqz_cart.h5", "N.out"),
    ("11_Ar_sGTO_RHF", "Ar_ccecp_ccpvqz_sphe.h5", "Ar.out"),
    ("12_Ar_pGTO_RHF", "Ar_ccecp_ccpvqz_cart.h5", "Ar.out"),
]
MCMC_VARIANTS = [("01_mcmc_fp64_fp32", "mixed"), ("02_mcmc_fp64", "full")]


def main():
    a = main_args(CHECK, [s for s, *_ in SYSTEMS])
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for system, trexio, log in SYSTEMS:
        if system not in a.systems:
            continue
        wf = v.trexio_to_hamiltonian(system, os.path.join(HERE, system), trexio)
        steps.append(wf)
        for variant, precision in MCMC_VARIANTS:
            parameters = {
                "control": {"job_type": "mcmc"},
                "mcmc": {"num_mcmc_steps": 200, "num_mcmc_warmup_steps": 50, "num_mcmc_bin_blocks": 100},
                "precision": {"mode": precision},
            }
            steps.append(v.sample(system, variant, parameters, (wf, "output_hamiltonian"), MCMC_TARGET_ERROR,
                                  pilot_steps=200, max_extensions=19, variant=variant))
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
