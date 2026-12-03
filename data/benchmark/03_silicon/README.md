# 03_silicon: diamond silicon, 2 to 64 atoms, one general k-point

Energy benchmark (MCMC and LRDMC) on fixed wave functions. Each cell is computed directly by QE (no tiling of a
smaller cell); one general (Baldereschi-type) k-point per cell, so the orbitals are complex.

| system | cell | atoms / electrons | k-point (crystal) |
|---|---|---|---|
| `01_Si2` | fcc primitive | 2 / 8 | (0.14765, 0.31115, 0.45880) = fcc Baldereschi point (2π/a)(0.6223, 0.2953, 0) |
| `02_Si8` | 1×1×1 conventional | 8 / 32 | (1/4, 1/4, 1/4) = simple-cubic Baldereschi point |
| `03_Si16` | 2×1×1 conventional | 16 / 64 | (1/4, 1/4, 1/4) (tetragonal cell: Baldereschi-type approximant) |
| `04_Si32` | 2×2×1 conventional | 32 / 128 | (1/4, 1/4, 1/4) (tetragonal cell: Baldereschi-type approximant) |
| `05_Si64` | 2×2×2 conventional | 64 / 256 | (1/4, 1/4, 1/4) = simple-cubic Baldereschi point |

| item | value |
|---|---|
| lattice | diamond, a = 5.381 Å (as validation 04, 05, 08) |
| trial orbitals | QE LDA (PZ), 100 Ry, `nosym`/`noinv` (the single k-point is kept as given) |
| pseudopotential | ccECP (`Si.ccECP.upf`, with the Gaussian `[Gaussinfo]` block used for the jQMC ECP) |
| orbital representation | `bspline` (orbitals on a B-spline / blip mesh, `kind="bspline"`) and `pgtopw` (periodic GTOs + plane waves, `kind="pgto+pw"`, `ecutwfc="auto"`) |
| Jastrow | J_DTN, preset `u_chi_f` (cutoff ratios 0.95); optimized once by VMC, then fixed |

## Files

- `make_qe_inputs.py` — writes `<NN_SiN>/qe/pw.in` (and copies `Si.ccECP.upf`, downloaded by
  `scripts/fetch_pseudopotentials.py`); `run_qe.sh <pw.x> <np>` runs QE.
  The QE `.save` directories are not stored.
- `<NN_SiN>/jastrow_{bspline,pgtopw}.json` — the fixed, optimized J_DTN of the B-spline / pGTO + PW wave function:
  a lossless copy of the HDF5 group `/wavefunction_data/jastrow_data` (`scripts/transplant_jastrow.py`). It was
  optimized once by VMC (QE orbitals, J_DTN u, χ, f); the benchmark does not repeat it. The Si32 and Si64 Jastrow
  factors are not fully converged; the benchmark measures speed, not energies.
- The Hamiltonians themselves are not stored (the B-spline one is 5 MB for Si2 up to ~4 GB for Si64).
  `run_benchmark.py` builds them once per jQMC version (`bench_aiida.fixed_hamiltonian`): `jqmc-tool qe` of
  `qe/silicon.save` (`run_qe.sh` or `scripts/run_dft.py <NN_SiN>/qe`), then this Jastrow put back
  (`scripts/transplant_jastrow.py inject`, which checks that the structure matches).
- `run_benchmark.py <machine> [NN_SiN ...] --run <N> --jqmc <ID>` — the benchmark, through AiiDA
  (`scripts/bench_aiida.py`): `LRDMC_TAU → MCMC → LRDMC_BRA` and the derivative / stress benchmarks per cell and
  orbital representation, full and mixed precision, with a fixed number of steps. `machine` = `genkai-c` (CPU)
  or `miyabi-g` (GPU), configured in the git-ignored `local/aiida/config.toml`.

Memory: the 64-atom B-spline table is about 20 GB per MPI rank (validation 08).

## Reproduce

```bash
# benchmark of one jQMC commit, run N (AiiDA daemon running; restart the command to resume)
python data/benchmark/03_silicon/run_benchmark.py genkai-c --run 1 --jqmc $ID
```
