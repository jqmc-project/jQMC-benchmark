# 01_water_clusters: (H2O)n, n = 1, 2, 4, 6, 8, 20 (01_H2O_1 ... 06_H2O_20)

Per system:

- `struc.xyz`, `run_pyscf.py` — geometry and pyscf input (ccECP, ccecp-ccpvtz, LDA PZ, density fitting) used to build the TREXIO file.
- `run_turboworkflows_jastrow_opt.py` — TurboRVB workflow that optimized the Jastrow (J2 Pade + J3 on the listed Jastrow basis). The Jastrow is **not** re-optimized in the benchmark. Its first step runs on the machine named by `TURBOWORKFLOWS_SERVER` / `TURBOWORKFLOWS_QUEUE` (a turboworkflows machine and queue of your site).
- `jastrow_sphe.json`, `jastrow_cart.json` — the fixed, optimized Jastrow of the spherical / Cartesian GTO wave function: a lossless copy of the HDF5 group `/wavefunction_data/jastrow_data` (`scripts/transplant_jastrow.py`). Only the Jastrow comes from TurboRVB; the orbitals are the pyscf ones.
- The Hamiltonians themselves are not stored. `run_benchmark.py` builds them once per jQMC version (`bench_aiida.fixed_hamiltonian`): `trexio.h5` of `run_pyscf.py` (made in place by `scripts/run_dft.py <NN_H2O_n>`) converted by `jqmc-tool trexio convert-to` (`--ao-conv-to cart` for the Cartesian one), then this Jastrow put back (`scripts/transplant_jastrow.py inject`). Validation 08 uses the same Cartesian Hamiltonians.
- `make_hamiltonian_from_turbo_wf.py` — how the Hamiltonians whose Jastrow is stored here were first made from the TurboRVB `fort.10` (provenance; not needed to run the benchmark).

`run_benchmark.py <machine> [NN_H2O_n ...] --run <N> --jqmc <ID>` (machine = genkai-c | genkai-c-mpi | miyabi-g) runs the benchmark through AiiDA (`scripts/bench_aiida.py`, settings in `local/aiida/config.toml`): `LRDMC_TAU → MCMC → LRDMC_BRA` and the derivative benchmarks per system and GTO representation, full and mixed precision, like benchmarks 02 and 03 (genkai-c: 1 process x 120 Rayon threads, nw = 120; genkai-c-mpi: 120 MPI ranks x 1 thread, nw = 1/rank; miyabi-g: 1 GH200, nw sweep). The results are in `results/benchmark/01_water_clusters/` (format: `scripts/check_results.py`).
