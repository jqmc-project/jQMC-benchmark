#!/usr/bin/env python
"""Validation check 08, case 02 (AiiDA): full = mixed precision MCMC energies of silicon supercells.

Each diamond silicon supercell (LDA, 8 to 64 atoms) runs two MCMC jobs that differ only in the precision mode, on one
fixed wave function: QE orbitals on B-splines (jqmc-tool qe --kind bspline) and a fixed J2 = 1.0, not optimized.
    gamma  one QE scf of the 8-atom cubic cell on the unreduced 2x2x2 k mesh (00_qe) feeds every supercell through
           orbital tiling (1x1x1 ... 2x2x2, supertwist Gamma): the B-spline tables stay on the 8-atom cell
    t025   the supercell twist t = (1/4, 1/4, 1/4) (complex orbitals) for Si8, Si16 and Si32, each tiled from an
           8-atom scf on exactly the k coset of t (00_qe_t025/<system>)
Per case (<system> at Gamma, <system>_t025 at t):
    dft          pw.x of 00_qe/pw.in (shared by the Gamma cases) or of 00_qe_t025/<system>/pw.in, run once by
                 scripts/run_dft.py (UPF from scripts/fetch_pseudopotentials.py)
    wf           jqmc-tool qe --tiling <tiling> --supertwist <t> (B-spline, J2 = 1.0)
    mcmc_fp64    MCMC to 0.1 mHa per atom, precision "full"  -> the reference
    mcmc_mixed   MCMC to 0.1 mHa per atom, precision "mixed" -> the result
The two jobs use different seeds, as in case 01: with one seed the difference says nothing about its quoted error.

Pass criterion (each case): |E_mixed - E_fp64| <= 3 sigma, sigma^2 = err_mixed^2 + err_fp64^2.

Usage: python run_validation.py <machine> [case ...] --jqmc <ID> [--twists gamma t025]; case = 01_Si8, 01_Si8_t025, ...
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "scripts"))
from valid_aiida import Validation, main_args  # noqa: E402

CHECK = "08_comparison_mixed_and_full"  # one group for both cases (01water_clusters, 02silicons)
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-c: 1 node, 1 process x 120 rayon threads, 240 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 256 walkers on the GPU, 6 h jobs
LAYOUTS = {
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=240, wall=86400),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=256,
                     wall=1800),  # 30 min debug-g jobs; a longer run continues in the next job
}
# (system, tiling, atoms, MCMC moves per measurement); moves follow the water clusters of case 01 by electron count
SYSTEMS = [
    ("01_Si8", "1 1 1", 8, 103),     # Ne =  32
    ("02_Si16", "2 1 1", 16, 299),   # Ne =  64
    ("03_Si32", "2 2 1", 32, 600),   # Ne = 128
    ("04_Si64", "2 2 2", 64, 1200),  # Ne = 256
]
# supertwist label: (supertwist, systems)
TWISTS = {
    "gamma": ("0.0 0.0 0.0", ["01_Si8", "02_Si16", "03_Si32", "04_Si64"]),
    "t025": ("0.25 0.25 0.25", ["01_Si8", "02_Si16", "03_Si32"]),
}
# (variant = step suffix, precision mode, seed, role)
VARIANTS = [("fp64", "full", 34456, "reference"), ("mixed", "mixed", 34457, "result")]
Dt = 1.5
TARGET_ERROR_PER_ATOM = 1.0e-4  # Ha per atom (0.1 mHa/atom)
PILOT_STEPS = 100
MAX_EXTENSIONS = 19  # up to 20 jobs per MCMC step


def case_name(system: str, twist: str) -> str:
    return system if twist == "gamma" else f"{system}_{twist}"


CASES = [case_name(s, t) for t, (_, systems) in TWISTS.items() for s in systems]


def main():
    a = main_args(CHECK, CASES, extra={"--twists": dict(nargs="+", choices=list(TWISTS), default=list(TWISTS),
                                                         help="supercell twists (default: all)")})
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for twist in a.twists:
        supertwist, twist_systems = TWISTS[twist]
        for system, tiling, atoms, per_meas in SYSTEMS:
            case = case_name(system, twist)
            if system not in twist_systems or case not in a.systems:
                continue
            qe_dir = os.path.join(HERE, "00_qe") if twist == "gamma" else os.path.join(HERE, f"00_qe_{twist}", system)
            options = {"--kind": "bspline", "--tiling": tiling, "--supertwist": supertwist, "-j2": 1.0}
            wf = v.qe_to_hamiltonian(case, qe_dir, options, step="wf")
            steps.append(wf)
            for variant, precision, seed, role in VARIANTS:
                parameters = {
                    "control": {"job_type": "mcmc", "mcmc_seed": seed},
                    "mcmc": {"num_mcmc_steps": PILOT_STEPS, "num_mcmc_warmup_steps": 50, "num_mcmc_bin_blocks": 10,
                             "Dt": Dt, "num_mcmc_per_measurement": per_meas},
                    "precision": {"mode": precision},
                }
                steps.append(v.sample(case, f"mcmc_{variant}", parameters, (wf, "output_hamiltonian"),
                                      TARGET_ERROR_PER_ATOM * atoms, pilot_steps=PILOT_STEPS,
                                      max_extensions=MAX_EXTENSIONS, role=role, variant=variant))
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
