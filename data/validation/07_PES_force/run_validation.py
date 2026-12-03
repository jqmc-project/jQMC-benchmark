#!/usr/bin/env python
"""Validation check 07 (AiiDA): VMC atomic forces of CO must match the derivative of the VMC potential-energy surface.

For 11 bond lengths R around the equilibrium distance (C at -R/2, O at +R/2 on z), per R (step prefix R_<R>/):
    dft              01_CO/R_<R>/run_pyscf.py, run once by scripts/run_dft.py: LDA, ccECP, ccecp-ccpvtz, spherical
                     GTOs -> TREXIO
    wf               jqmc-tool trexio convert-to: J2 (exp, 1.0) + J3 (ao-small), no J1 (ECP nuclei)
    02_vmc_j2j3      optimize J2 + J3, determinant fixed to the LDA orbitals (aiida-jqmc; a fixed number of
                     steps, samples per step from a short pilot)
    03_vmc_j2j3mo    optimize J2 + J3 + MO coefficients together, from the step-02 wave function
    04_mcmc          MCMC with atomic forces on the step-03 wave function, to 0.1 mHa (aiida-jqmc)
Pass criteria (each R, 3 sigma), recorded in results/validation/<ID>/07_PES_force.json:
    (a) F_C + F_O = 0                  (translational invariance, all three components)
    (b) F_bond(R) = -dE/dR             (F_bond = (F_O,z - F_C,z) / 2; dE/dR from a weighted quartic fit of the
                                        11 MCMC energies, suite.py fit_degree)
The energy and the forces of each R are in the outputs of R_<R>/04_mcmc: output_parameters.energy / energy_error
(Ha) and output_parameters.atomic_forces (Ha/bohr; label, Fx, Fx_err, Fy, Fy_err, Fz, Fz_err per atom).
Usage: python run_validation.py <machine> [01_CO] --jqmc <ID> [--R 1.108 1.128 ...].
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from valid_aiida import Validation, main_args  # noqa: E402

CHECK = "07_PES_force"
SYSTEM = "01_CO"
# Process layout per machine (site options such as accounts and queues are in local/aiida/config.toml).
#   genkai-c: 1 node, 1 process x 120 rayon threads, 480 walkers
#   miyabi-g: 1 GH200 = 1 MPI rank, 1024 walkers on the GPU, 30 min jobs (a run continues on max_time in the next job)
LAYOUTS = {
    "genkai-c": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=480, wall=86400),
    "miyabi-g": dict(resources={"num_machines": 1, "num_mpiprocs_per_machine": 1}, nw=1024,
                     wall=1800),  # 30 min debug-g jobs; a longer run continues in the next job
}
R_VALUES = [round(1.028 + 0.02 * i, 3) for i in range(11)]  # Angstrom, R_e(CO) ~ 1.128
TREXIO = "CO_ccecp_ccpvtz_sphe.h5"
WF_OPTIONS = {"-j2": 1.0, "--jastrow-2b-type": "exp", "-j3": "ao-small"}
DT = 1.5
VMC = {"Dt": DT, "wf_dump_freq": 20, "num_mcmc_warmup_steps": 30, "num_mcmc_bin_blocks": 10,
       "opt_J1_param": False, "opt_J2_param": True, "opt_J3_param": True,
       "optimizer_kwargs": {"method": "sr", "delta": 0.300, "epsilon": 0.010, "use_lm": True}}
VMC_PILOT = dict(pilot_opt_steps=20, pilot_mcmc_steps=50)  # sets the samples per optimization step
# (step, optimization steps per run, opt_geminal = MO coefficients, target error per optimization step in Ha)
VMC_STEPS = [("02_vmc_j2j3", 200, False, 1.0e-3),
             ("03_vmc_j2j3mo", 300, True, 2.0e-3)]  # 447 parameters
MCMC_TARGET_ERROR = 1.0e-4  # Ha: the PES slope over +-0.1 A needs ~0.1 mHa energies


def main():
    a = main_args(CHECK, [SYSTEM], extra={"--R": dict(type=float, nargs="+", default=R_VALUES,
                                                      help="bond lengths in Angstrom (default: all 11)")})
    unknown = [r for r in a.R if r not in R_VALUES]
    if unknown:
        sys.exit(f"unknown R {unknown}; {CHECK} has {R_VALUES}")
    v = Validation(CHECK, a.machine, a.jqmc, LAYOUTS, a.target_scale)
    steps = []
    for R in a.R:
        tag = f"R_{R:.3f}"
        wf = v.trexio_to_hamiltonian(SYSTEM, os.path.join(HERE, SYSTEM, tag), TREXIO, WF_OPTIONS, step=f"{tag}/wf")
        steps.append(wf)
        hamiltonian = (wf, "output_hamiltonian")
        for step, num_opt_steps, opt_mo, target_error in VMC_STEPS:
            parameters = {"control": {"job_type": "vmc"},
                          "vmc": {**VMC, "num_opt_steps": num_opt_steps, "opt_geminal": opt_mo},
                          "precision": {"mode": "full"}}
            vmc = v.vmc(SYSTEM, f"{tag}/{step}", parameters, hamiltonian, target_error, **VMC_PILOT)
            steps.append(vmc)
            hamiltonian = (vmc, "output_hamiltonian")
        parameters = {"control": {"job_type": "mcmc"},
                      "mcmc": {"num_mcmc_steps": 200, "num_mcmc_warmup_steps": 50, "num_mcmc_bin_blocks": 100,
                               "Dt": DT, "atomic_force": True},
                      "precision": {"mode": "full"}}
        steps.append(v.sample(SYSTEM, f"{tag}/04_mcmc", parameters, hamiltonian, MCMC_TARGET_ERROR,
                              pilot_steps=200, max_extensions=19, variant="04_mcmc"))
    sys.exit(v.run(steps, a.poll, a.retry_failed))


if __name__ == "__main__":
    main()
