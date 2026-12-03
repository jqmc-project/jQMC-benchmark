#!/usr/bin/env python
"""Validation check 05 (AiiDA): QE PW LDA (general k) -> jQMC conversion branches -> MCMC with a fixed Jastrow.

General k point: each pw.in has one explicit k = (1/4, 1/4, 1/4) (crystal) with nosym/noinv, so the orbitals are
complex Bloch functions; jqmc-tool qe converts that single k point (no twist averaging, no tiling).

Every system runs the same Jastrow-Slater wave function (determinant from QE, Jastrow fixed, not optimized) through
three ``jqmc-tool qe`` conversion branches and one MCMC each. Per system:
    dft                pw.x of <NN_system>/qe-pbc/<pw.in>, run once by scripts/run_dft.py (UPF files from
                       scripts/fetch_pseudopotentials.py)
    wf_<branch>        jqmc-tool qe of the QE save directory
    mcmc_<branch>      MCMC to 1 mHa (aiida-jqmc, continued to the target)
Branches:
    qe-pw              kind pw: lossless plane waves -> the REFERENCE
    qe-bspline         kind bspline: B-spline (lossless up to the grid), must match the reference within 3 sigma
    qe-pgto_pw_auto    kind pgto+pw: pGTO + PW residual, ecutwfc auto (the converter picks the cutoff)
The QE LDA total energy is not a reference (MCMC with a Jastrow includes correlation).
Usage: python run_validation.py <machine> [NN_system ...] --jqmc <ID>.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from valid_aiida import MCMC_TARGET_ERROR, Validation, main_args  # noqa: E402

CHECK = "05_PW_Spline_general_LDA"
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-c: 1 node, 1 process x 120 rayon threads, 240 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 256 walkers on the GPU, 30 min jobs chained by continuation
LAYOUTS = {
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=240, wall=86400),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=256, wall=1800,
                     max_extensions=99),
}
MAX_EXTENSIONS = 19  # jobs after the production run (miyabi-g: 99, see LAYOUTS)

# jqmc-tool qe Jastrow options (fixed, not optimized)
J2_ONLY = {"-j2": 1.0}  # ECP systems: J2 = 1.0
# all-electron H: DTN u+chi; the e-N Kato cusp is enforced automatically for non-ECP nuclei (cutoff ratios: the
# jqmc-tool defaults, 0.95)
DTN_U_CHI_AE = {"--jastrow-dtn": "u_chi"}
# (system, QE input in <system>/qe-pbc, MCMC Dt, default walkers per rank, Jastrow options)
SYSTEMS = [
    ("01_methane", "pw.in", 1.5, 4, J2_ONLY),
    ("02_silicon", "pw.in", 1.5, 4, J2_ONLY),
    ("03_H2", "h_scf.in", 1.0, 1, DTN_U_CHI_AE),
    ("04_oxygen", "pw.in", 1.0, 4, J2_ONLY),
]
# (branch = suite variant, jqmc-tool qe options); the first is the reference
BRANCHES = [
    ("qe-pw", {"-k": "pw"}),
    ("qe-bspline", {"-k": "bspline"}),
    ("qe-pgto_pw_auto", {"-k": "pgto+pw", "--ecutwfc": "auto"}),
]
REFERENCE = "qe-pw"


def main():
    a = main_args(CHECK, [s for s, *_ in SYSTEMS])
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for system, input_file, dt, nw_default, jastrow in SYSTEMS:
        if system not in a.systems:
            continue
        qe_dir = os.path.join(HERE, system, "qe-pbc")
        for branch, kind in BRANCHES:
            options = {**kind, **jastrow, "--verbosity": "high"}
            wf = v.qe_to_hamiltonian(system, qe_dir, options, step=f"wf_{branch}", input_file=input_file)
            parameters = {
                "control": {"job_type": "mcmc", "number_of_walkers": v.nw or nw_default, "verbosity": "high"},
                "mcmc": {"num_mcmc_steps": 100, "num_mcmc_warmup_steps": 30, "num_mcmc_bin_blocks": 10, "Dt": dt},
            }
            role = "reference" if branch == REFERENCE else "result"
            mcmc = v.sample(system, f"mcmc_{branch}", parameters, (wf, "output_hamiltonian"), MCMC_TARGET_ERROR,
                            pilot_steps=100, max_extensions=v.layout.get("max_extensions", MAX_EXTENSIONS),
                            role=role, variant=branch)
            steps += [wf, mcmc]
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
