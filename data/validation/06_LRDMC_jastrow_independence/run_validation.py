#!/usr/bin/env python
"""Validation check 06 (AiiDA): the a -> 0 LRDMC energy must not depend on the Jastrow factor.

The Jastrow factor is strictly positive and does not move the nodes of the trial wavefunction, so the a -> 0
extrapolated fixed-node LRDMC energy must be the same, within statistics, with and without a Jastrow; only the
finite-a bias and the variance may differ. A significant gap indicts the LRDMC layer (lattice regularization x ECP
/ T-move handling / Jastrow-dependent pieces of the Green function).

ECP non-local move: tmove for the no-Jastrow runs, dltmove (determinant-localized T-move) for the Jastrow runs.
With plain tmove the localization of the non-local ECP would involve the Jastrow and the a -> 0 limits would
legitimately differ; dltmove restores the exact Jastrow independence (tmove == dltmove without a Jastrow).

Systems (validated against HF at the no-Jastrow MCMC level in checks 01 / 02; same run_pyscf.py):
    01_water          water, ccECP cc-pVQZ cart, RHF; Jastrow: J2 = 1.0, exp form
    02_Si_primitive   Si primitive diamond cell (2 atoms), Gamma, ccECP cc-pVDZ cart, RHF;
                      Jastrow: DTN preset u_chi (e-e u + e-N chi, no f; no e-N cusp for ECP nuclei)
Per system:
    dft                       <NN_system>/run_pyscf.py, run once by scripts/run_dft.py: TREXIO file
    00_wf_<jas>               jqmc-tool trexio convert-to, per Jastrow variant (nojas, j2exp / jdtn)
    <NN>_lrdmc_<jas>/a<alat>  LRDMC GFMC_t (tau = 0.1) to 1 mHa at alat = 0.30, 0.25, 0.20, 0.10 bohr (aiida-jqmc)
    <NN>_lrdmc_<jas>          jqmc-tool lrdmc extrapolate-energy over the four checkpoints (a^2 -> 0, quadratic);
                              01_lrdmc_nojas is the reference, 02_lrdmc_<jas> the result
Usage: python run_validation.py <machine> [NN_system ...] --jqmc <ID>.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from valid_aiida import Validation, main_args  # noqa: E402

CHECK = "06_LRDMC_jastrow_independence"
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-c: 1 node, 1 process x 120 rayon threads, 480 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 1024 walkers on the GPU, 30 min jobs chained by continuation
LAYOUTS = {
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=480, wall=86400),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=1024, wall=1800),
}
ALATS = (0.30, 0.25, 0.20, 0.10)  # bohr
TARGET_ERROR = 1.0e-3  # Ha, per alat
LRDMC = {"tau": 0.1, "num_gfmc_warmup_steps": 30, "num_gfmc_bin_blocks": 10, "num_gfmc_collect_steps": 20}
POLYNOMIAL_ORDER = 2  # in a^2
# (system, TREXIO file written by run_pyscf.py, pyscf log = mol.output,
#  [(LRDMC step = suite variant, jqmc-tool trexio convert-to options, non-local move), ...]; the first is the reference)
SYSTEMS = [
    ("01_water", "water_ccecp_ccpvqz_cart.h5", "water.out", [
        ("01_lrdmc_nojas", {}, "tmove"),
        ("02_lrdmc_j2exp", {"-j2": 1.0, "--jastrow-2b-type": "exp"}, "dltmove"),
    ]),
    ("02_Si_primitive", "Si_primitive_ccecp_ccpvdz_cart.h5", "Si.out", [
        ("01_lrdmc_nojas", {}, "tmove"),
        ("02_lrdmc_jdtn", {"--jastrow-dtn": "u_chi"}, "dltmove"),
    ]),
]


def main():
    a = main_args(CHECK, [s for s, *_ in SYSTEMS])
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for system, trexio, log, variants in SYSTEMS:
        if system not in a.systems:
            continue
        for i, (variant, options, non_local_move) in enumerate(variants):
            wf = v.trexio_to_hamiltonian(system, os.path.join(HERE, system), trexio, options, step=f"00_wf_{variant.split('_')[-1]}")
            runs = {}
            for alat in ALATS:
                parameters = {
                    "control": {"job_type": "lrdmc-tau"},
                    "lrdmc-tau": {"num_mcmc_steps": 100, "alat": alat, "non_local_move": non_local_move, **LRDMC},
                    "precision": {"mode": "full"},
                }
                runs[f"a{alat:.3f}".replace(".", "_")] = v.sample(
                    system, f"{variant}/a{alat:.3f}", parameters, (wf, "output_hamiltonian"), TARGET_ERROR,
                    pilot_steps=100, max_extensions=2, role=None)
            options = {"-p": POLYNOMIAL_ORDER, "-b": LRDMC["num_gfmc_bin_blocks"],
                       "-w": LRDMC["num_gfmc_warmup_steps"], "-c": LRDMC["num_gfmc_collect_steps"]}
            extrapolation = v.qmc_tool(system, variant, "lrdmc extrapolate-energy", runs, options,
                                       role="result" if i else "reference", variant=variant)
            steps += [wf, *runs.values(), extrapolation]
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
