#!/usr/bin/env python
"""Validation check 08, case 01 (AiiDA): full = mixed precision MCMC energies of water clusters.

Each (H2O)n, n = 1, 2, 4, 6, runs two MCMC jobs that differ only in the precision mode, "full" (fp64
everywhere) and "mixed" (fp32 in the low-risk zones), on the same fixed wave function (LDA determinant, Cartesian GTOs,
optimized J2 + J3): the cart Hamiltonians of benchmark 01 (data/benchmark/01_water_clusters/run_benchmark.py,
water_hamiltonian: its <system>/trexio.h5 converted by jqmc-tool, with its stored Jastrow), the same AiiDA nodes as
the benchmark uses. Per system:
    mcmc_fp64    MCMC to 0.16 mHa, precision "full"  -> the reference
    mcmc_mixed   MCMC to 0.16 mHa, precision "mixed" -> the result
The two jobs use different seeds. With one seed the mixed walkers follow the full ones until rounding separates them,
the difference is then far below its quoted error and the test says nothing. Independent seeds make sigma meaningful.

Pass criterion (each system): |E_mixed - E_fp64| <= 3 sigma, sigma^2 = err_mixed^2 + err_fp64^2.

Usage: python run_validation.py <machine> [NN_H2O_n ...] --jqmc <ID>.
       (H2O)8 and (H2O)20 are not part of this check: at this target one job needs ~14 and ~500-750 GH200 hours.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "scripts"))
from valid_aiida import Validation, main_args  # noqa: E402

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "bench01", os.path.join(HERE, "..", "..", "..", "benchmark", "01_water_clusters", "run_benchmark.py"))
bench01 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bench01)

CHECK = "08_comparison_mixed_and_full"  # one group for both cases (01water_clusters, 02silicons)
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-g: 1 node x 4 MPI ranks (one per H100), 1024 walkers per rank
#   genkai-c: 1 node, 1 process x 120 rayon threads, 480 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 1024 walkers on the GPU, 30 min jobs
LAYOUTS = {
    "genkai-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 4, "num_gpus": 4}, nw=1024, wall=84000),
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=480, wall=86400),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=1024,
                     wall=1800),  # 30 min debug-g jobs; a longer run continues in the next job
}
# (system, MCMC moves per measurement, from the 98old runs)
SYSTEMS = [("01_H2O_1", 26), ("02_H2O_2", 51), ("03_H2O_4", 103), ("04_H2O_6", 154)]
# (variant = step suffix, precision mode, seed, role)
VARIANTS = [("fp64", "full", 34456, "reference"), ("mixed", "mixed", 34457, "result")]
Dt = 2.0
TARGET_ERROR = 1.6e-4  # Ha, 0.1 kcal/mol
PILOT_STEPS = 100
MAX_EXTENSIONS = 19  # up to 20 jobs per MCMC step


def main():
    a = main_args(CHECK, [s for s, _ in SYSTEMS])
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for system, per_meas in SYSTEMS:
        if system not in a.systems:
            continue
        hamiltonian = bench01.water_hamiltonian(system, "cart", a.jqmc, v.code("tool"), v.site_options("tool"))
        for variant, precision, seed, role in VARIANTS:
            parameters = {
                "control": {"job_type": "mcmc", "mcmc_seed": seed},
                "mcmc": {"num_mcmc_steps": PILOT_STEPS, "num_mcmc_warmup_steps": 50, "num_mcmc_bin_blocks": 10,
                         "Dt": Dt, "num_mcmc_per_measurement": per_meas},
                "precision": {"mode": precision},
            }
            steps.append(v.sample(system, f"mcmc_{variant}", parameters, hamiltonian, TARGET_ERROR,
                                  pilot_steps=PILOT_STEPS, max_extensions=MAX_EXTENSIONS, role=role, variant=variant))
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
