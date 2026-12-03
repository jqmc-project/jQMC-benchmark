#!/usr/bin/env python
"""Validation check 09 (AiiDA): a supercell built by orbital tiling gives the energy of the same supercell computed directly.

The 16-atom diamond silicon cell (LDA, 2x1x1 conventional) at the supercell twists t = (0, 0, 0) and (1/4, 1/4, 1/4)
is converted twice on QE orbitals (jqmc-tool qe --kind bspline, fixed J2 = 1.0, not optimized):
    tiled   the 8-atom cell scf on exactly the k coset of t (00_qe/tiled_<t>), tiled 2x1x1 at supertwist t; the
            B-spline tables stay on the 8-atom cell
    direct  the 16-atom cell scf at k = t (00_qe/direct_<t>)
Both scf runs sample the same Bloch states, so the two Slater determinants span the same occupied space and are the
same function up to a constant: the MCMC energies must agree. Per twist (system Si16_<t>):
    dft_tiled, dft_direct     pw.x of 00_qe/<build>_<t>/pw.in (written by make_qe_inputs.py), run once by
                              scripts/run_dft.py
    wf_tiled, wf_direct       jqmc-tool qe (B-spline, J2 = 1.0; tiled: --tiling 2 1 1 --supertwist t)
    mcmc_direct               MCMC to 0.1 mHa per atom -> the reference
    mcmc_tiled                MCMC to 0.1 mHa per atom -> the result
The two jobs use different seeds, so the difference carries its quoted error.

Pass criterion (each twist): |E_tiled - E_direct| <= 3 sigma, sigma^2 = err_tiled^2 + err_direct^2.

Usage: python run_validation.py <machine> [Si16_gamma Si16_t025] --jqmc <ID>.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from valid_aiida import Validation, main_args  # noqa: E402

CHECK = "09_comparison_tiled_and_direct"
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-c: 1 node, 1 process x 120 rayon threads, 240 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 256 walkers on the GPU, 6 h jobs
LAYOUTS = {
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=240, wall=86400),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=256,
                     wall=1800),  # 30 min debug-g jobs; a longer run continues in the next job
}
NUM_ATOMS = 16
TILING = "2 1 1"
TWISTS = {"gamma": "0.0 0.0 0.0", "t025": "0.25 0.25 0.25"}  # system Si16_<twist>: supertwist
# (build = variant, seed, role)
BUILDS = [("direct", 47732, "reference"), ("tiled", 47731, "result")]
NUM_MCMC_PER_MEASUREMENT = 299  # as Si16 of check 08 case 02
Dt = 1.5
TARGET_ERROR_PER_ATOM = 1.0e-4  # Ha per atom (0.1 mHa/atom)
PILOT_STEPS = 100
MAX_EXTENSIONS = 19  # up to 20 jobs per MCMC step


def main():
    a = main_args(CHECK, [f"Si16_{t}" for t in TWISTS])
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for twist, supertwist in TWISTS.items():
        system = f"Si16_{twist}"
        if system not in a.systems:
            continue
        for build, seed, role in BUILDS:
            qe_dir = os.path.join(HERE, "00_qe", f"{build}_{twist}")
            if not os.path.isfile(os.path.join(qe_dir, "pw.in")):
                sys.exit(f"missing {qe_dir}/pw.in: run make_qe_inputs.py first")
            options = {"--kind": "bspline", "-j2": 1.0}
            if build == "tiled":
                options.update({"--tiling": TILING, "--supertwist": supertwist})
            wf = v.qe_to_hamiltonian(system, qe_dir, options, step=f"wf_{build}")
            parameters = {
                "control": {"job_type": "mcmc", "mcmc_seed": seed},
                "mcmc": {"num_mcmc_steps": PILOT_STEPS, "num_mcmc_warmup_steps": 50, "num_mcmc_bin_blocks": 10,
                         "Dt": Dt, "num_mcmc_per_measurement": NUM_MCMC_PER_MEASUREMENT},
                "precision": {"mode": "full"},
            }
            mcmc = v.sample(system, f"mcmc_{build}", parameters, (wf, "output_hamiltonian"),
                            TARGET_ERROR_PER_ATOM * NUM_ATOMS, pilot_steps=PILOT_STEPS, max_extensions=MAX_EXTENSIONS,
                            role=role, variant=build)
            steps += [wf, mcmc]
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
