#!/usr/bin/env python
"""Benchmark 02, ice: MCMC, LRDMC and derivative timings on the stored, fixed wave functions (AiiDA).

Input: the fixed wave functions, built once per jQMC ID by bench_aiida.fixed_hamiltonian:
01_ice_Ih_gamma/ice_ccecp_ccpvtz_sphe.h5 (pyscf LDA TREXIO, made in place by scripts/run_dft.py 01_ice_Ih_gamma)
converted by jqmc-tool trexio convert-to (sphe, or cart with --ao-conv-to cart), with the stored VMC-optimized
Jastrow 01_ice_Ih_gamma/jastrow_{sphe,cart}.json put back (it is not re-optimized here). The runs (lrdmc_tau -> mcmc -> lrdmc_bra, the derivative and stress benchmarks, each in full
and mixed precision) are defined in scripts/bench_aiida.py.

Usage:  python run_benchmark.py <machine> --run <N> --jqmc <YYYYMMDD_hash>
        machine = genkai-c (CPU) | miyabi-g (GPU) (configured in local/aiida/config.toml)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from bench_aiida import GPU_NW_SWEEP, STANDARD_NW, STANDARD_PARAMS, Case, code_label, fixed_hamiltonian, main  # noqa: E402

# as when the Jastrow was optimized: J2 (pade, 1.0) + J3 (ao-small), no J1; the stored Jastrow then replaces it
CONVERT = {"sphe": {"-j2": 1.0, "-j3": "ao-small"}, "cart": {"-j2": 1.0, "-j3": "ao-small", "--ao-conv-to": "cart"}}


def hamiltonian(system, orb, ctx):
    from aiida import orm

    code = orm.load_code(code_label(ctx.config["codes"]["tool"], ctx.jqmc_id))
    return fixed_hamiltonian("02_ice", system, orb, ctx.jqmc_id, code, ctx.config["options"]["tool"],
                             "trexio convert-to", CONVERT[orb], os.path.join(HERE, system, f"jastrow_{orb}.json"),
                             input_file=os.path.join(HERE, system, "ice_ccecp_ccpvtz_sphe.h5"))


CASE = Case(
    key="02_ice",
    periodic=True,
    systems=["01_ice_Ih_gamma"],
    orbitals=["sphe", "cart"],
    nw=dict(STANDARD_NW, **{"miyabi-g": GPU_NW_SWEEP}),  # GPU: full walker sweep, max throughput is used
    # J2 Pade + J3: the Jastrow terms of these wave functions
    params=dict(STANDARD_PARAMS, mcmc_dt=2.0, opt_flags=dict(opt_J1_param=False, opt_J2_param=True, opt_J3_param=True)),
    hamiltonian=hamiltonian,
)

if __name__ == "__main__":
    main(CASE)
