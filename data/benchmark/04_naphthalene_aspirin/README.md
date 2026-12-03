# 04_naphthalene_aspirin: naphthalene and aspirin, VMC optimizer (one SR / LM step)

Measures the time of one VMC wave-function optimization step **without the MCMC sampling**: the generalized
forces (gF), the SR / linear-method solve and the parameter update. The systems are chosen for the optimizer,
with thousands of variational coordinates, and are not shared with the MCMC / LRDMC cases. Each molecule is run with
a small and a large parameter set, so the scaling with the number of coordinates is visible.

| item | value |
|---|---|
| structures | `01_naphthalene/structure.xyz` (C10H8, 48 valence electrons), `02_aspirin/structure.xyz` (C9H8O4, 68 valence electrons): frame 0 of rMD17 [1] |
| trial orbitals | pyscf restricted LDA (Slater + PZ81), neutral singlet (`<NN_system>/run_pyscf.py`) |
| basis / pseudopotential | ccecp-cc-pVDZ, Cartesian GTOs / ccECP (C, H, O) |
| Jastrow | J2 (exp, initial parameter 1.0) + J3 (`ao-small`), no J1. The values are the converter's initial ones and are not optimized: the solver time depends on the number of coordinates and samples, not on their values |
| optimized blocks | two sizes per molecule, on the same Hamiltonian: `j` = J2 + J3 (small), `jmo` = J2 + J3 + MO coefficients (large) |
| size (variational parameters / real optimization coordinates) | naphthalene `j` 7141 / 3655, `jmo` 11461 / 7975; aspirin `j` 10507 / 5356, `jmo` 18055 / 12904 |
| kinds | `vmc_sr` (SR, CG), `vmc_lm` (linear method, subspace dimension 20), `vmc_lm_full` (linear method, full); one optimization step each, full and mixed precision |
| samples | fixed total per step on every machine (walkers x ranks x measurements, see `run_benchmark.py`) |
| headline | `opt_ms` = gF + optimizer + parameter update per step (sampling and E are recorded, not counted) |

## Files

- `<NN_system>/structure.xyz`, `run_pyscf.py`: trial-orbital input.
- `<NN_system>/hamiltonian_data_cart.h5`: the jQMC Hamiltonian (benchmark input). It is not shipped (git-ignored): make it with `run_prepare.py` below.
- `run_prepare.py <machine> --jqmc <ID>`: made the Hamiltonians once. pyscf is run first by
  `scripts/run_dft.py <NN_system>`; then `jqmc-tool trexio convert-to -j2 1.0 --jastrow-2b-type exp -j3 ao-small` runs
  through aiida-jqmc, with group
  `jqmc-bench/prepare/04_naphthalene_aspirin/<ID>/<machine>`. Then `--fetch` copies the results here.
- `run_benchmark.py <machine> --run <N> --jqmc <ID>`: the benchmark, through AiiDA (`scripts/bench_aiida.py`).

## Reproduce

```bash
python data/benchmark/04_naphthalene_aspirin/run_prepare.py pbs --jqmc $ID            # pyscf + conversion (resumable)
python data/benchmark/04_naphthalene_aspirin/run_prepare.py pbs --jqmc $ID --fetch    # -> <NN_system>/hamiltonian_data_cart.h5
python data/benchmark/04_naphthalene_aspirin/run_benchmark.py genkai-c --run 1 --jqmc $ID
```

## Reference

[1] A. S. Christensen and O. A. von Lilienfeld, "On the role of gradients for machine learning of molecular
energies and forces", Mach. Learn.: Sci. Technol. 1, 045018 (2020); revised MD17 data set,
doi:10.6084/m9.figshare.12672038 (CC0).
