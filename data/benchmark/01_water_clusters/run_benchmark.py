#!/usr/bin/env python
"""Benchmark 01, water clusters: MCMC, LRDMC and derivative timings on the stored, fixed wave functions (AiiDA).

Input: the fixed wave functions, built once per jQMC ID by bench_aiida.fixed_hamiltonian: <NN_H2O_n>/trexio.h5
(pyscf LDA, made in place by scripts/run_dft.py <NN_H2O_n>) converted by jqmc-tool trexio convert-to (sphe, or cart
with --ao-conv-to cart), with the stored TurboRVB-optimized Jastrow <NN_H2O_n>/jastrow_{sphe,cart}.json put back.
validation 08 (01water_clusters) uses the same cart Hamiltonians (water_hamiltonian below). The runs (lrdmc_tau -> mcmc -> lrdmc_bra, the derivative benchmarks, each in full and
mixed precision) are defined in scripts/bench_aiida.py; the stress benchmarks are skipped (open systems).

Usage:  python run_benchmark.py <machine> [NN_H2O_n ...] --run <N> --jqmc <YYYYMMDD_hash>
        machine = genkai-c (CPU) | miyabi-g (GPU) (configured in local/aiida/config.toml)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
from bench_aiida import GPU_NW_SWEEP, STANDARD_NW, STANDARD_PARAMS, Case, code_label, fixed_hamiltonian, main  # noqa: E402

# the converter's Jastrow is replaced by the stored one; J2 + J3 keep the converted file's layout the same
CONVERT = {"sphe": {"-j2": 1.0, "-j3": "ao-small"}, "cart": {"-j2": 1.0, "-j3": "ao-small", "--ao-conv-to": "cart"}}


def water_hamiltonian(system, orb, jqmc_id, code, tool_options):
    return fixed_hamiltonian("01_water_clusters", system, orb, jqmc_id, code, tool_options, "trexio convert-to",
                             CONVERT[orb], os.path.join(HERE, system, f"jastrow_{orb}.json"),
                             input_file=os.path.join(HERE, system, "trexio.h5"))


def hamiltonian(system, orb, ctx):
    from aiida import orm

    code = orm.load_code(code_label(ctx.config["codes"]["tool"], ctx.jqmc_id))
    return water_hamiltonian(system, orb, ctx.jqmc_id, code, ctx.config["options"]["tool"])


CASE = Case(
    key="01_water_clusters",
    periodic=False,
    systems=["01_H2O_1", "02_H2O_2", "03_H2O_4", "04_H2O_6", "05_H2O_8", "06_H2O_20"],
    orbitals=["sphe", "cart"],
    # GPU (miyabi-g, 1 GH200): the full walker sweep of the v0.2.2 paper, capped per system as the paper's H100 runs
    nw=dict(STANDARD_NW, **{"miyabi-g": GPU_NW_SWEEP + [16384, 32768]}),
    nw_cap={"miyabi-g": {"01_H2O_1": 32768, "02_H2O_2": 32768, "03_H2O_4": 8192, "04_H2O_6": 4096, "05_H2O_8": 2048,
                         "06_H2O_20": 1024}},
    # J2 Pade + J3: the Jastrow terms of these wave functions
    params=dict(STANDARD_PARAMS, mcmc_dt=2.0, opt_flags=dict(opt_J1_param=False, opt_J2_param=True, opt_J3_param=True)),
    hamiltonian=hamiltonian,
)

if __name__ == "__main__":
    main(CASE)
