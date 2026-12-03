# 02_ice: ice Ih, primitive cell (4 H2O, 12 atoms), Gamma point

Energy benchmark (MCMC and LRDMC) on a fixed wave function. No supercell, no twist.

| item | value |
|---|---|
| structure | `01_ice_Ih_gamma/ice.POSCAR`: ice Ih primitive cell, 4 H2O, proton-ordered (as validation 02 `05_ice_RHF`) |
| trial orbitals | pyscf PBC LDA (Slater + PZ81) at Gamma, Gaussian density fitting (`01_ice_Ih_gamma/run_pyscf.py`) |
| basis / pseudopotential | ccecp-ccpvtz / ccECP (O, H) |
| AO representation | `sphe` (spherical GTOs, as pyscf) and `cart` (converted with `--ao-conv-to cart`) |
| Jastrow | J2 (Pade) + J3 (`ao-small`), no J1; optimized once by VMC, then fixed |

## Files

- `01_ice_Ih_gamma/run_pyscf.py`, `ice.POSCAR` — trial-orbital input.
- `01_ice_Ih_gamma/jastrow_{sphe,cart}.json` — the fixed, optimized Jastrow: a lossless copy of the HDF5 group
  `/wavefunction_data/jastrow_data` (`scripts/transplant_jastrow.py`). It was optimized once (pyscf orbitals, then a
  VMC optimization of J2 + J3, 150 steps, σ(E) = 3 mHa per step); the benchmark does not repeat it.
- The Hamiltonians themselves are not stored. `run_benchmark.py` builds them once per jQMC version
  (`bench_aiida.fixed_hamiltonian`): the TREXIO file of `run_pyscf.py` (made in place by
  `scripts/run_dft.py 01_ice_Ih_gamma`) converted by `jqmc-tool trexio convert-to` (`--ao-conv-to cart` for the
  Cartesian one), then this Jastrow put back (`scripts/transplant_jastrow.py inject`).
- `run_benchmark.py <machine> --run <N> --jqmc <ID>` — the benchmark, through AiiDA (`scripts/bench_aiida.py`):
  `LRDMC_TAU → MCMC → LRDMC_BRA` and the derivative / stress benchmarks per AO representation, full and mixed
  precision, with a fixed number of steps (as benchmark 01). `machine` = `genkai-c` (CPU) or `miyabi-g` (GPU,
  walker sweep), configured in the git-ignored `local/aiida/config.toml`.

## Reproduce

```bash
# benchmark of one jQMC commit, run N (AiiDA daemon running; restart the command to resume)
python data/benchmark/02_ice/run_benchmark.py genkai-c --run 1 --jqmc $ID
```
