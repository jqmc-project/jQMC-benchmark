#!/usr/bin/env python
"""Benchmark 03, silicon: MCMC, LRDMC and derivative timings on the stored, fixed wave functions (AiiDA).

Input: the fixed wave functions, built once per jQMC ID by bench_aiida.fixed_hamiltonian: jqmc-tool qe of
<NN_SiN>/qe/silicon.save (plain pw.x, made in place by run_qe.sh or scripts/run_dft.py <NN_SiN>/qe), as B-spline
(bspline) or pGTO + PW (pgtopw) orbitals, with the stored VMC-optimized J_DTN <NN_SiN>/jastrow_{bspline,pgtopw}.json
put back (it is not re-optimized here). The B-spline Hamiltonian is up to ~4 GB.
The runs (lrdmc_tau -> mcmc -> lrdmc_bra, the derivative and stress benchmarks, each in full and mixed precision)
are defined in scripts/bench_aiida.py.

Usage:  python run_benchmark.py <machine> [NN_SiN ...] --run <N> --jqmc <YYYYMMDD_hash>
        machine = genkai-c (CPU) | miyabi-g (GPU) (configured in local/aiida/config.toml; the rebuild uses the code
        "tool" of that file, whose computer must see <NN_SiN>/qe)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from bench_aiida import GPU_NW_SWEEP, STANDARD_NW, STANDARD_PARAMS, Case, code_label, fixed_hamiltonian, main  # noqa: E402

# jqmc-tool qe settings: as when the Jastrow was optimized (J_DTN u_chi_f, cutoff ratios 0.95); the stored J_DTN
# then replaces the converter's one
DTN = {"--jastrow-dtn": "u_chi_f", "--dtn-cutoff-ratio-u": 0.95, "--dtn-cutoff-ratio-chi": 0.95,
       "--dtn-cutoff-ratio-f": 0.95, "-u": "Si=pw/Si.ccECP.upf"}
CONVERT = {"bspline": {"--kind": "bspline", **DTN}, "pgtopw": {"--kind": "pgto+pw", "--ecutwfc": "auto", **DTN}}


def hamiltonian(system, orb, ctx):
    from aiida import orm

    code = orm.load_code(code_label(ctx.config["codes"]["tool"], ctx.jqmc_id))
    return fixed_hamiltonian("03_silicon", system, orb, ctx.jqmc_id, code, ctx.config["options"]["tool"], "qe",
                             CONVERT[orb], os.path.join(HERE, system, f"jastrow_{orb}.json"),
                             qe_dir=os.path.join(HERE, system, "qe"), save="silicon.save")


CASE = Case(
    key="03_silicon",
    periodic=True,
    systems=["01_Si2", "02_Si8", "03_Si16", "04_Si32", "05_Si64"],
    orbitals=["bspline", "pgtopw"],
    nw=dict(STANDARD_NW, **{"miyabi-g": GPU_NW_SWEEP}),  # GPU: full walker sweep, max throughput is used
    # J_DTN u/chi/f: the Jastrow of these wave functions
    params=dict(STANDARD_PARAMS, mcmc_dt=1.5,
                opt_flags=dict(opt_J1_param=False, opt_J2_param=False, opt_J3_param=False, opt_JDTN_u_param=True,
                               opt_JDTN_chi_param=True, opt_JDTN_f_param=True)),
    hamiltonian=hamiltonian,
)

if __name__ == "__main__":
    main(CASE)
