# jQMC validation and benchmark

Validation and benchmark results of [jQMC](https://github.com/jqmc-project/jQMC).

**Detailed validation results** (all entries, per-machine tables) are on the documentation site:
https://jqmc-project.github.io/jQMC-benchmark/

- **Validation** — checks that jQMC gives the energies and forces that the physics requires. Each check compares
  jQMC with an exact or independent reference and passes when the two agree within 3σ.
- **Benchmark** — speed and memory of the main QMC calculations on CPU and GPU machines, for each jQMC version.

Every result is labelled with the jQMC version (commit) it was computed with. Results are being computed;
⏳ marks those not yet available (last updated 2026-12-03).

Legend: ✅ within 3σ (or the criterion the row names) · ❌ outside it · ℹ️ reported, no pass criterion · ⏳ not yet available · 🚫 result rejected (computed with a different jQMC version) · — not applicable. "ref: GPU" ("ref: CPU"): judged against the other device's reference while this device's reference run is still running.
"ΔE" is jQMC − reference in mHa, with the combined 1σ error in parentheses.

## Machines

| name | type | spec | used for |
|---|---|---|---|
| genkai-c | CPU | Kyushu U. Genkai, 120-core node, 1 process x 120 Rust/rayon threads | validation and benchmark (CPU) |
| genkai-c-mpi | CPU | the same Genkai node, 120 MPI ranks x 1 Rust thread, 1 walker per rank (as TurboRVB) | benchmark (CPU, second layout) |
| miyabi-g | GPU | U. Tokyo Miyabi-G, 1× NVIDIA GH200 (96 GB HBM3), 1 MPI rank per GPU | validation and benchmark (GPU) |

## Validation

Each row compares a jQMC energy with its reference: ✅ when |ΔE| ≤ 3σ, ❌ otherwise. CPU and GPU runs are
validated separately.

### 01 GTO (molecule): pyscf HF vs jQMC MCMC (no Jastrow)

**What is tested.** Without a Jastrow factor the trial wave function is exactly the Hartree–Fock Slater determinant, so its MCMC (VMC) energy must equal the pyscf HF energy the determinant was built from. Tested: molecular GTO basis sets (spherical sGTO and Cartesian pGTO), ECPs, and RHF / UHF / ROHF determinants.

| System | Spin (2S = N↑ − N↓) | Variant / branch | Reference (pyscf HF) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|---|
| 01_water_sGTO_RHF | RHF, 2S = 0 | MCMC fp64 | -16.944902 | ✅ ΔE=0.4(10) mHa (0.4σ) | ✅ ΔE=-0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 01_water_sGTO_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -16.944902 | ✅ ΔE=0.5(10) mHa (0.5σ) | ✅ ΔE=-0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_water_pGTO_RHF | RHF, 2S = 0 | MCMC fp64 | -16.945031 | ✅ ΔE=0.9(10) mHa (0.9σ) | ✅ ΔE=-0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_water_pGTO_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -16.945031 | ✅ ΔE=1.0(10) mHa (1.0σ) | ✅ ΔE=-0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_O2_sGTO_UHF | UHF, 2S = 2 | MCMC fp64 | -31.445792 | ✅ ΔE=1.17(99) mHa (1.2σ) | ✅ ΔE=-0.2(10) mHa (0.2σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_O2_sGTO_UHF | UHF, 2S = 2 | MCMC mixed fp64/fp32 | -31.445792 | ✅ ΔE=1.17(99) mHa (1.2σ) | ✅ ΔE=-0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_O2_pGTO_UHF | UHF, 2S = 2 | MCMC fp64 | -31.446772 | ✅ ΔE=-0.3(10) mHa (0.3σ) | ✅ ΔE=-0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_O2_pGTO_UHF | UHF, 2S = 2 | MCMC mixed fp64/fp32 | -31.446772 | ✅ ΔE=-0.1(10) mHa (0.1σ) | ✅ ΔE=-0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 05_O2_sGTO_ROHF | ROHF, 2S = 2 | MCMC fp64 | -31.421945 | ✅ ΔE=-0.5(10) mHa (0.5σ) | ✅ ΔE=0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 05_O2_sGTO_ROHF | ROHF, 2S = 2 | MCMC mixed fp64/fp32 | -31.421945 | ✅ ΔE=-0.2(10) mHa (0.2σ) | ✅ ΔE=-0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 06_O2_pGTO_ROHF | ROHF, 2S = 2 | MCMC fp64 | -31.422863 | ✅ ΔE=-1.5(10) mHa (1.5σ) | ✅ ΔE=-0.7(10) mHa (0.7σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 06_O2_pGTO_ROHF | ROHF, 2S = 2 | MCMC mixed fp64/fp32 | -31.422863 | ✅ ΔE=-1.5(10) mHa (1.5σ) | ✅ ΔE=-0.5(10) mHa (0.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 07_N_sGTO_UHF | UHF, 2S = 3 | MCMC fp64 | -9.638558 | ✅ ΔE=1.6(10) mHa (1.6σ) | ✅ ΔE=0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 07_N_sGTO_UHF | UHF, 2S = 3 | MCMC mixed fp64/fp32 | -9.638558 | ✅ ΔE=1.5(10) mHa (1.5σ) | ✅ ΔE=0.5(10) mHa (0.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 08_N_pGTO_UHF | UHF, 2S = 3 | MCMC fp64 | -9.638586 | ✅ ΔE=-0.27(94) mHa (0.3σ) | ✅ ΔE=1.2(10) mHa (1.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 08_N_pGTO_UHF | UHF, 2S = 3 | MCMC mixed fp64/fp32 | -9.638586 | ✅ ΔE=-0.42(94) mHa (0.5σ) | ✅ ΔE=1.2(10) mHa (1.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 09_N_sGTO_ROHF | ROHF, 2S = 3 | MCMC fp64 | -9.633866 | ✅ ΔE=0.3(10) mHa (0.3σ) | ✅ ΔE=0.9(10) mHa (0.8σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 09_N_sGTO_ROHF | ROHF, 2S = 3 | MCMC mixed fp64/fp32 | -9.633866 | ✅ ΔE=0.4(10) mHa (0.4σ) | ✅ ΔE=0.9(10) mHa (0.9σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 10_N_pGTO_ROHF | ROHF, 2S = 3 | MCMC fp64 | -9.633869 | ✅ ΔE=1.1(10) mHa (1.1σ) | ✅ ΔE=0.8(10) mHa (0.8σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 10_N_pGTO_ROHF | ROHF, 2S = 3 | MCMC mixed fp64/fp32 | -9.633869 | ✅ ΔE=1.1(10) mHa (1.1σ) | ✅ ΔE=0.8(10) mHa (0.8σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 11_Ar_sGTO_RHF | RHF, 2S = 0 | MCMC fp64 | -20.779663 | ✅ ΔE=-0.15(99) mHa (0.1σ) | ✅ ΔE=-0.4(10) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 11_Ar_sGTO_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -20.779663 | ✅ ΔE=-0.18(99) mHa (0.2σ) | ✅ ΔE=-0.3(10) mHa (0.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 12_Ar_pGTO_RHF | RHF, 2S = 0 | MCMC fp64 | -20.779664 | ✅ ΔE=1.7(10) mHa (1.7σ) | ✅ ΔE=-1.1(10) mHa (1.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 12_Ar_pGTO_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -20.779664 | ✅ ΔE=1.7(10) mHa (1.7σ) | ✅ ΔE=-1.1(10) mHa (1.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 02 pGTO (Γ point): pyscf-pbc HF vs jQMC MCMC (no Jastrow)

**What is tested.** The same test for crystals at the Γ point: the MCMC energy of the pyscf-pbc HF determinant (no Jastrow) must equal the pyscf-pbc HF energy. Tested: periodic GTOs, the Ewald sums and ECPs in a periodic cell.

| System | Spin (2S = N↑ − N↓) | Variant / branch | Reference (pyscf HF) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|---|
| 01_H2O_RHF | RHF, 2S = 0 | MCMC fp64 | -16.968122 | ✅ ΔE=2.1(10) mHa (2.1σ) | ✅ ΔE=0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 01_H2O_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -16.968122 | ✅ ΔE=2.1(10) mHa (2.1σ) | ✅ ΔE=-0.0(10) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_O2_solid_UHF | UHF, 2S = 4 | MCMC fp64 | -62.965426 | ✅ ΔE=0.5(10) mHa (0.5σ) | ✅ ΔE=-0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_O2_solid_UHF | UHF, 2S = 4 | MCMC mixed fp64/fp32 | -62.965426 | ✅ ΔE=-0.4(10) mHa (0.4σ) | ✅ ΔE=-0.1(10) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_Si_primitive_RHF | RHF, 2S = 0 | MCMC fp64 | -7.147060 | ✅ ΔE=-1.73(99) mHa (1.7σ) | ✅ ΔE=0.9(10) mHa (0.9σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_Si_primitive_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -7.147060 | ✅ ΔE=-2.1(10) mHa (2.1σ) | ✅ ΔE=0.9(10) mHa (0.9σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_Si_conventional_RHF | RHF, 2S = 0 | MCMC fp64 | -30.205525 | ✅ ΔE=-0.7(10) mHa (0.7σ) | ✅ ΔE=-1.5(10) mHa (1.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_Si_conventional_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -30.205525 | ✅ ΔE=-0.7(10) mHa (0.7σ) | ✅ ΔE=-1.0(10) mHa (1.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 05_ice_RHF | RHF, 2S = 0 | MCMC fp64 | -67.905357 | ✅ ΔE=0.0(10) mHa (0.0σ) | ✅ ΔE=0.8(10) mHa (0.8σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 05_ice_RHF | RHF, 2S = 0 | MCMC mixed fp64/fp32 | -67.905357 | ✅ ΔE=0.0(10) mHa (0.0σ) | ✅ ΔE=0.7(10) mHa (0.7σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 03 pGTO (general k): pyscf-pbc HF vs jQMC MCMC (no Jastrow)

**What is tested.** The same test as 02 at a general k point (twisted boundary conditions, complex orbitals): the MCMC energy of the k-point HF determinant must equal the pyscf-pbc k-point HF energy. On this path the mixed mode has no fp32 zone in use (the Bloch-summed AOs of a general k point stay fp64, and there is no Jastrow factor), so a mixed row repeats its fp64 run with the same seed and shows the same energy: it checks that the mode runs, not fp32 accuracy (see 08).

| System | Spin (2S = N↑ − N↓) | Variant / branch | Reference (pyscf HF) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|---|
| 01_H2O_kRHF | kRHF, 2S = 0 | MCMC fp64 | -16.970467 | ✅ ΔE=1.1(10) mHa (1.1σ) | ✅ ΔE=0.5(10) mHa (0.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 01_H2O_kRHF | kRHF, 2S = 0 | MCMC mixed fp64/fp32 | -16.970467 | ✅ ΔE=1.1(10) mHa (1.1σ) | ✅ ΔE=0.5(10) mHa (0.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_O2_solid_kUHF | kUHF, 2S = 4 | MCMC fp64 | -62.985937 | ✅ ΔE=0.1(14) mHa (0.1σ) | ✅ ΔE=1.0(10) mHa (0.9σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_O2_solid_kUHF | kUHF, 2S = 4 | MCMC mixed fp64/fp32 | -62.985937 | ✅ ΔE=-0.6(10) mHa (0.6σ) | ✅ ΔE=1.0(10) mHa (0.9σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_Si_primitive_kRHF | kRHF, 2S = 0 | MCMC fp64 | -7.554721 | ✅ ΔE=-0.8(10) mHa (0.8σ) | ✅ ΔE=1.40(99) mHa (1.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_Si_primitive_kRHF | kRHF, 2S = 0 | MCMC mixed fp64/fp32 | -7.554721 | ✅ ΔE=-0.8(10) mHa (0.8σ) | ✅ ΔE=1.40(99) mHa (1.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_ice_kRHF | kRHF, 2S = 0 | MCMC fp64 | -67.911366 | ✅ ΔE=-0.8(18) mHa (0.5σ) | ✅ ΔE=-2.3(10) mHa (2.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_ice_kRHF | kRHF, 2S = 0 | MCMC mixed fp64/fp32 | -67.911366 | ✅ ΔE=-0.8(18) mHa (0.5σ) | ✅ ΔE=-2.3(10) mHa (2.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 04 QE PW → B-spline / pGTO+PW (Γ point, LDA): jQMC MCMC, reference = lossless `qe-pw` branch

**What is tested.** Quantum ESPRESSO plane-wave orbitals can be used in jQMC as they are (`qe-pw`, lossless) or converted to B-splines (`qe-bspline`) or to pGTO + plane waves (`qe-pgto_pw_auto`). With the same Jastrow factor the three represent the same wave function, so their MCMC energies must agree; `qe-pw` is the reference. Γ point.

| System | Spin (2S = N↑ − N↓) | Variant / branch | Reference (qe-pw) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|---|
| 01_methane | LDA, 2S = 0 | qe-pw | -7.8049(10) | ✅ ΔE=0.0(14) mHa (0.0σ) | ✅ ΔE=0.0(14) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless) |
| 01_methane | LDA, 2S = 0 | qe-bspline | -7.8049(10) | ✅ ΔE=0.2(14) mHa (0.2σ) | ✅ ΔE=0.1(14) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 01_methane | LDA, 2S = 0 | qe-pgto_pw_auto | -7.8049(10) | ✅ ΔE=3.0(14) mHa (2.2σ) | ✅ ΔE=3.0(14) mHa (2.2σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_silicon | LDA, 2S = 0 | qe-pw | -7.2877(10) | ✅ ΔE=0.0(14) mHa (0.0σ) | ✅ ΔE=0.0(14) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless) |
| 02_silicon | LDA, 2S = 0 | qe-bspline | -7.2877(10) | ✅ ΔE=0.2(14) mHa (0.2σ) | ✅ ΔE=0.1(14) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_silicon | LDA, 2S = 0 | qe-pgto_pw_auto | -7.2877(10) | ✅ ΔE=-0.1(15) mHa (0.0σ) | ✅ ΔE=2.3(14) mHa (1.7σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_H2 | LDA, 2S = 0 | qe-pw | -1.0700(10) | ✅ ΔE=0.0(15) mHa (0.0σ) | ✅ ΔE=0.0(14) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless) |
| 03_H2 | LDA, 2S = 0 | qe-bspline | -1.0700(10) | ✅ ΔE=-0.3(15) mHa (0.2σ) | ✅ ΔE=-0.1(14) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_H2 | LDA, 2S = 0 | qe-pgto_pw_auto | -1.0700(10) | ✅ ΔE=0.6(14) mHa (0.5σ) | ✅ ΔE=-1.9(14) mHa (1.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_H32_molecular | LDA, 2S = 0 | qe-pw | -16.13525(99) | ⏳ | ✅ ΔE=0.0(14) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless) |
| 04_H32_molecular | LDA, 2S = 0 | qe-bspline | -16.13525(99) | ✅ ΔE=0.5(14) mHa (0.4σ, ref: GPU) | ✅ ΔE=-2.1(14) mHa (1.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_H32_molecular | LDA, 2S = 0 | qe-pgto_pw_auto | -16.13525(99) | ❌ ΔE=-8.8(14) mHa (6.2σ, ref: GPU) | ❌ ΔE=-8.5(14) mHa (6.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 05_H32_atomic | LDA, 2S = 0 | qe-pw | -15.43492(99) | ⏳ | ✅ ΔE=0.0(14) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless) |
| 05_H32_atomic | LDA, 2S = 0 | qe-bspline | -15.43492(99) | ✅ ΔE=1.8(14) mHa (1.3σ, ref: GPU) | ✅ ΔE=1.9(14) mHa (1.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 05_H32_atomic | LDA, 2S = 0 | qe-pgto_pw_auto | -15.43492(99) | ❌ ΔE=-6.5(14) mHa (4.6σ, ref: GPU) | ❌ ΔE=-7.0(14) mHa (5.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 06_oxygen | LSDA, 2S = 4 | qe-pw | -62.37562(99) | ✅ ΔE=0.0(14) mHa (0.0σ) | ✅ ΔE=0.0(14) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless) |
| 06_oxygen | LSDA, 2S = 4 | qe-bspline | -62.37562(99) | ✅ ΔE=0.4(14) mHa (0.3σ) | ✅ ΔE=2.2(14) mHa (1.5σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 06_oxygen | LSDA, 2S = 4 | qe-pgto_pw_auto | -62.37562(99) | ❌ ΔE=7.3(14) mHa (5.2σ) | ❌ ΔE=8.7(14) mHa (6.2σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 05 QE PW → B-spline / pGTO+PW (general k, LDA): reference = lossless `qe-pw` branch

**What is tested.** The same test as 04 at a general k point, k = (¼,¼,¼) (complex Bloch orbitals).

| System | Spin (2S = N↑ − N↓) | Variant / branch | Reference (qe-pw) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|---|
| 01_methane | LDA, 2S = 0 | qe-pw | -7.80448(97) | ✅ ΔE=0.0(14) mHa (0.0σ) | — not supported (see note) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) | reference (lossless); GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 01_methane | LDA, 2S = 0 | qe-bspline | -7.80448(97) | ✅ ΔE=-0.1(14) mHa (0.1σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 01_methane | LDA, 2S = 0 | qe-pgto_pw_auto | -7.80448(97) | ✅ ΔE=1.2(14) mHa (0.9σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 02_silicon | LDA, 2S = 0 | qe-pw | -7.6779(10) | ✅ ΔE=0.0(14) mHa (0.0σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | reference (lossless); GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 02_silicon | LDA, 2S = 0 | qe-bspline | -7.6779(10) | ✅ ΔE=0.1(14) mHa (0.1σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 02_silicon | LDA, 2S = 0 | qe-pgto_pw_auto | -7.6779(10) | ✅ ΔE=-0.5(14) mHa (0.3σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 03_H2 | LDA, 2S = 0 | qe-pw | -2.2363(10) | ✅ ΔE=0.0(15) mHa (0.0σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | reference (lossless); GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 03_H2 | LDA, 2S = 0 | qe-bspline | -2.2363(10) | ✅ ΔE=0.1(15) mHa (0.1σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 03_H2 | LDA, 2S = 0 | qe-pgto_pw_auto | -2.2363(10) | ✅ ΔE=0.5(14) mHa (0.4σ) | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 04_oxygen | LSDA, 2S = 4 | qe-pw | — | ⏳ | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | reference (lossless); GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 04_oxygen | LSDA, 2S = 4 | qe-bspline | — | ⏳ (ref missing) E=-62.38965 | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |
| 04_oxygen | LSDA, 2S = 4 | qe-pgto_pw_auto | — | ⏳ (ref missing) E=-62.38217 | — not supported (see note) | genkai-c/- | 0.3.0a1 (34909e7) | GPU: GPU not run with this jQMC build: 01_methane qe-pw ran out of memory on one GH200 (96 GB), in the ECP non-local term (55.5 GiB intermediate, quadrature points x plane waves) |

### 06 LRDMC a→0 extrapolation: Jastrow vs no-Jastrow (fixed-node energy must agree)

**What is tested.** As the lattice spacing a → 0 the LRDMC energy tends to the fixed-node DMC energy, which depends only on the nodes of the trial wave function. A Jastrow factor is positive and does not move the nodes, so the a → 0 energies with and without a Jastrow must be equal; the Jastrow only lowers the variance and the finite-a error. The figure on the documentation site shows E against a² and the quadratic extrapolation to a = 0 for both.

| System | Variant / branch | Reference (no-Jastrow a→0) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|
| 01_water | a→0 J2(exp) vs no-Jastrow | -17.2347(14) | ✅ ΔE=0.5(20) mHa (0.3σ) | ✅ ΔE=0.1(22) mHa (0.0σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_Si_primitive | a→0 J_DTN(u,χ) vs no-Jastrow | -7.3601(10) | ✅ ΔE=-2.6(22) mHa (1.2σ) | ✅ ΔE=-0.7(19) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 07 PES = force (CO, ccECP, ccecp-ccpvtz, LDA → J2 + J3 (small AO basis) opt → J2 + J3 + MO opt): VMC forces vs −dE/dR

**What is tested.** When all variational parameters (Jastrow and molecular-orbital coefficients) are optimized, the VMC energy is stationary with respect to them, and the VMC atomic forces equal the derivative of the potential energy surface, F = −dE/dR; with a fixed determinant the forces carry a self-consistency bias ([K. Nakano et al., Phys. Rev. B **109**, 205151 (2024)](https://doi.org/10.1103/PhysRevB.109.205151); [K. Nakano, S. Battaglia, and J. Hutter, J. Chem. Phys. **164**, 124113 (2026)](https://doi.org/10.1063/5.0311160)). CO is optimized (J2 + J3 + MO) at 11 bond lengths; the bond force is compared with −dE/dR from a quartic fit of the energies, and F_C + F_O = 0 (translational invariance) is checked at every bond length. The figure on the documentation site shows the PES and the two forces.

| System | Variant / branch | Reference (0 / −dE/dR (quartic fit, 11 R)) F (Ha/bohr) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|
| 01_CO | F_C + F_O = 0 (11 R) | — | ✅ max 0.0σ, mean 0.0σ (11 R) | ✅ max 0.0σ, mean 0.0σ (11 R) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 01_CO | F_bond = −dE/dR (11 R) | — | ✅ max 2.8σ, mean 1.3σ (11 R) | ✅ max 3.0σ, mean 1.0σ (11 R) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 08 mixed (fp64/fp32) vs full (fp64) precision MCMC, same wave function, different seeds

**What is tested.** Mixed precision (fp64/fp32) must give the same energy as full fp64 precision: the same wave function is sampled in both modes with independent seeds. Water clusters, and silicon supercells at Γ and at the twist (¼,¼,¼).

| System | Variant / branch | Reference (MCMC full (fp64)) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|
| 01_H2O_1 | mixed vs full | -17.21760(16) | ✅ ΔE=-0.19(23) mHa (0.8σ) | ⏳ | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_H2O_2 | mixed vs full | -34.43310(16) | ✅ ΔE=0.00(23) mHa (0.0σ) | ⏳ | genkai-c/- | 0.3.0a1 (34909e7) |  |
| 03_H2O_4 | mixed vs full | -68.86274(16) | ✅ ΔE=0.22(23) mHa (1.0σ) | ⏳ | genkai-c/- | 0.3.0a1 (34909e7) |  |
| 04_H2O_6 | mixed vs full | -103.28592(16) | ✅ ΔE=0.10(23) mHa (0.4σ) | ⏳ | genkai-c/- | 0.3.0a1 (34909e7) |  |
| 01_Si8 | mixed vs full | -30.82705(80) | ✅ ΔE=-1.7(11) mHa (1.5σ) | ✅ ΔE=0.7(11) mHa (0.6σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_Si16 | mixed vs full | -61.8490(16) | ✅ ΔE=0.4(23) mHa (0.2σ) | ✅ ΔE=-1.0(23) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_Si32 | mixed vs full | -123.9356(33) | ✅ ΔE=1.8(45) mHa (0.4σ) | ✅ ΔE=0.6(45) mHa (0.1σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 04_Si64 | mixed vs full | -247.7373(64) | ✅ ΔE=0.3(91) mHa (0.0σ) | ✅ ΔE=-2.3(91) mHa (0.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 01_Si8_t025 | mixed vs full | -31.20659(81) | ✅ ΔE=-0.0(11) mHa (0.0σ) | ✅ ΔE=1.6(11) mHa (1.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 02_Si16_t025 | mixed vs full | -62.1205(16) | ✅ ΔE=-6.4(23) mHa (2.8σ) | ✅ ΔE=-3.1(24) mHa (1.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| 03_Si32_t025 | mixed vs full | -124.0277(31) | ✅ ΔE=0.5(45) mHa (0.1σ) | ✅ ΔE=3.5(45) mHa (0.8σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

### 09 Si16 (B-spline): 8-atom orbitals tiled 2x1x1 vs the 16-atom cell computed directly, MCMC

**What is tested.** A supercell wave function can be built by tiling primitive-cell orbitals at the k points that fold onto the supercell twist. These orbitals span the same occupied space as the orbitals of the supercell computed directly at that twist, and a Slater determinant does not change under a unitary rotation of its occupied orbitals, so the tiled and the direct Si16 (2×1×1) wave functions must give the same MCMC energy. At Γ and at the twist (¼,¼,¼).

| System | Variant / branch | Reference (MCMC direct) E (Ha) | CPU | GPU | machine (CPU/GPU) | jQMC | Note |
|---|---|---|---|---|---|---|---|
| Si16_gamma | tiled vs direct | -61.8394(16) | ✅ ΔE=-0.7(23) mHa (0.3σ) | ✅ ΔE=0.7(23) mHa (0.3σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |
| Si16_t025 | tiled vs direct | -62.1230(16) | ✅ ΔE=-2.2(23) mHa (1.0σ) | ✅ ΔE=-1.0(23) mHa (0.4σ) | genkai-c/miyabi-g | 0.3.0a1 (34909e7) |  |

## Benchmark

Speed of jQMC's main calculations on fixed wave functions, on one node of each machine: MCMC (VMC sampling), LRDMC
(GFMC_t: fixed time step; GFMC_n: fixed number of projections), the same with atomic forces and, for crystals, with
the stress tensor, and one step of wave-function optimization. Each is run in full (fp64) and mixed (fp64/fp32)
precision. A cell gives the throughput (walkers × steps per second; higher is faster) and the peak memory; on GPU
the walker count with the best throughput is shown. `vs prev` is the change from the previous jQMC version
(↘︎ = faster). Each version is measured once on each machine.

### 01 water clusters (H2O)n, n = 1–20 (ccECP, cc-pVTZ, LDA orbitals)

Latest: jQMC `0.3.0a1 (34909e7)` (runs: genkai-c ✅, genkai-c-mpi ✅, miyabi-g ✅) · no previous version

#### MCMC: throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 73171 · 0.7 GB | — | 40268 · 0.4 GB | — | 441617 (nw=32768) · 2.4 GB | — | 27 |
| H2O (8) | sphe | mixed | 45455 · 0.7 GB | — | 48387 · 0.4 GB | — | ⏳ | — | 27 |
| H2O (8) | cart | full | 45455 · 0.8 GB | — | 43478 · 0.4 GB | — | 570474 (nw=32768) · 1.8 GB | — | 27 |
| H2O (8) | cart | mixed | 61856 · 0.7 GB | — | 34286 · 0.4 GB | — | ⏳ | — | 27 |
| (H2O)2 (16) | sphe | full | 42553 · 1.1 GB | — | 7299 · 0.4 GB | — | 16327 (nw=256) · 0.2 GB | — | 52 |
| (H2O)2 (16) | sphe | mixed | 32432 · 1.0 GB | — | 17751 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | cart | full | 31915 · 1.1 GB | — | 17291 · 0.4 GB | — | 156187 (nw=32768) · 5.0 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | 40268 · 1.1 GB | — | 17391 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)4 (32) | sphe | full | 13393 · 1.4 GB | — | 9724 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | 13953 · 1.3 GB | — | 10327 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | cart | full | 13072 · 1.4 GB | — | 9419 · 0.4 GB | — | 30517 (nw=8192) · 4.7 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | 11516 · 1.4 GB | — | 9646 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)6 (48) | sphe | full | 5859 · 1.6 GB | — | 5440 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | 6889 · 1.6 GB | — | 5660 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | cart | full | 5396 · 1.5 GB | — | 5046 · 0.4 GB | — | 11060 (nw=4096) · 5.5 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | 5505 · 1.6 GB | — | 5277 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)8 (64) | sphe | full | 2890 · 1.9 GB | — | 3170 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | 3593 · 1.9 GB | — | 3254 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | cart | full | 2428 · 1.7 GB | — | 2859 · 0.4 GB | — | 5411 (nw=2048) · 4.7 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | 2583 · 1.8 GB | — | 2975 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)20 (160) | sphe | full | 324 · 2.6 GB | — | 339 · 0.4 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | 327 · 2.5 GB | — | 343 · 0.4 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | cart | full | 293 · 2.9 GB | — | 291 · 0.4 GB | — | 462 (nw=1024) · 14.3 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | 294 · 2.9 GB | — | 309 · 0.4 GB | — | ⏳ | — | 514 |

#### GFMC_n (LRDMC, a = 0.30, tmove): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 9236 · 1.0 GB | — | 7441 · 0.4 GB | — | 95361 (nw=32768) · 4.2 GB | — | 27 |
| H2O (8) | sphe | mixed | 9585 · 1.0 GB | — | 7557 · 0.4 GB | — | ⏳ | — | 27 |
| H2O (8) | cart | full | 9119 · 1.1 GB | — | 8178 · 0.4 GB | — | 101120 (nw=32768) · 3.5 GB | — | 27 |
| H2O (8) | cart | mixed | 9950 · 1.1 GB | — | 8637 · 0.4 GB | — | ⏳ | — | 27 |
| (H2O)2 (16) | sphe | full | 4439 · 1.8 GB | — | 3752 · 0.4 GB | — | 4611 (nw=256) · 0.2 GB | — | 52 |
| (H2O)2 (16) | sphe | mixed | 4677 · 1.8 GB | — | 3677 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | cart | full | 4521 · 1.9 GB | — | 3748 · 0.4 GB | — | 20341 (nw=32768) · 13.1 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | 4892 · 1.9 GB | — | 3818 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)4 (32) | sphe | full | 1397 · 2.8 GB | — | 1326 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | 1411 · 2.8 GB | — | 1321 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | cart | full | 1317 · 2.9 GB | — | 1341 · 0.4 GB | — | 3163 (nw=8192) · 13.2 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | 1337 · 2.8 GB | — | 1338 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)6 (48) | sphe | full | 526 · 2.8 GB | — | 577 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | 571 · 2.8 GB | — | 512 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | cart | full | 568 · 2.9 GB | — | 558 · 0.4 GB | — | 1030 (nw=4096) · 13.3 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | 563 · 2.9 GB | — | 569 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)8 (64) | sphe | full | 264 · 3.1 GB | — | 281 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | 276 · 3.1 GB | — | 276 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | cart | full | 269 · 3.2 GB | — | 265 · 0.4 GB | — | 482 (nw=2048) · 11.7 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | 266 · 3.2 GB | — | 285 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)20 (160) | sphe | full | 25.8 · 7.1 GB | — | 27.4 · 0.5 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | 25 · 7.2 GB | — | 27.9 · 0.5 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | cart | full | 24.1 · 7.8 GB | — | 25.7 · 0.5 GB | — | 31 (nw=1024) · 33.8 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | 24.8 · 7.8 GB | — | 26.2 · 0.5 GB | — | ⏳ | — | 514 |

#### GFMC_t (LRDMC, a = 0.30, τ = 0.10, tmove): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 11542 · 0.9 GB | — | 10830 · 0.3 GB | — | 58928 (nw=32768) · 5.1 GB | — | 27 |
| H2O (8) | sphe | mixed | 12496 · 0.9 GB | — | 12346 · 0.3 GB | — | ⏳ | — | 27 |
| H2O (8) | cart | full | 14634 · 1.0 GB | — | 11700 · 0.3 GB | — | 63017 (nw=32768) · 4.8 GB | — | 27 |
| H2O (8) | cart | mixed | 14337 · 1.0 GB | — | 13177 · 0.3 GB | — | ⏳ | — | 27 |
| (H2O)2 (16) | sphe | full | 5024 · 1.7 GB | — | 4533 · 0.3 GB | — | 10536 (nw=4096) · 2.6 GB | — | 52 |
| (H2O)2 (16) | sphe | mixed | 5252 · 1.7 GB | — | 4391 · 0.3 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | cart | full | 5653 · 1.8 GB | — | 4489 · 0.3 GB | — | 13711 (nw=32768) · 16.8 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | 5446 · 1.8 GB | — | 4525 · 0.3 GB | — | ⏳ | — | 52 |
| (H2O)4 (32) | sphe | full | 1346 · 2.7 GB | — | 1337 · 0.3 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | 1339 · 2.7 GB | — | 1333 · 0.3 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | cart | full | 1393 · 2.7 GB | — | 1336 · 0.3 GB | — | 2398 (nw=4096) · 8.5 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | 1375 · 2.7 GB | — | 1341 · 0.3 GB | — | ⏳ | — | 104 |
| (H2O)6 (48) | sphe | full | 559 · 2.7 GB | — | 563 · 0.3 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | 555 · 2.7 GB | — | 512 · 0.3 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | cart | full | 516 · 2.8 GB | — | 499 · 0.3 GB | — | 844 (nw=4096) · 16.9 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | 524 · 2.8 GB | — | 544 · 0.3 GB | — | ⏳ | — | 155 |
| (H2O)8 (64) | sphe | full | 273 · 3.0 GB | — | 264 · 0.3 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | 264 · 3.0 GB | — | 267 · 0.3 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | cart | full | 252 · 2.9 GB | — | 269 · 0.3 GB | — | 395 (nw=2048) · 16.5 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | 263 · 2.9 GB | — | 260 · 0.3 GB | — | ⏳ | — | 206 |
| (H2O)20 (160) | sphe | full | 23.6 · 7.0 GB | — | 27 · 0.4 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | 24.6 · 7.0 GB | — | 26.5 · 0.4 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | cart | full | 21.3 · 7.6 GB | — | 24.6 · 0.4 GB | — | 28.6 (nw=1024) · 48.7 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | 22.7 · 7.7 GB | — | 25 · 0.4 GB | — | ⏳ | — | 514 |

#### MCMC + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 9302 · 0.9 GB | — | 6154 · 0.4 GB | — | ⏳ | — | 27 |
| H2O (8) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| H2O (8) | cart | full | 8696 · 0.8 GB | — | 6977 · 0.4 GB | — | 270810 (nw=32768) · 7.5 GB | — | 27 |
| H2O (8) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | sphe | full | 6857 · 1.2 GB | — | 3030 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | cart | full | 8108 · 1.3 GB | — | 3692 · 0.4 GB | — | 82477 (nw=32768) · 7.3 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | sphe | full | 2892 · 2.0 GB | — | 2020 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | cart | full | 5333 · 1.9 GB | — | 2649 · 0.4 GB | — | 18467 (nw=8192) · 5.0 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | sphe | full | 1583 · 2.5 GB | — | 1335 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | cart | full | 2765 · 2.6 GB | — | 2087 · 0.4 GB | — | 6904 (nw=4096) · 5.8 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | sphe | full | 957 · 3.2 GB | — | 863 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | cart | full | 1413 · 2.8 GB | — | 1390 · 0.4 GB | — | 3660 (nw=2048) · 4.8 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | sphe | full | 140 · 6.1 GB | — | 146 · 0.5 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | cart | full | 204 · 5.7 GB | — | 215 · 0.5 GB | — | 363 (nw=1024) · 14.4 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### VMC, one SR step of the Jastrow parameters (d ln Ψ/dc): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 6780 · 0.9 GB | — | 3279 · 0.4 GB | — | ⏳ | — | 27 |
| H2O (8) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| H2O (8) | cart | full | 5581 · 1.0 GB | — | 2759 · 0.4 GB | — | 429463 (nw=32768) · 10.3 GB | — | 27 |
| H2O (8) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | sphe | full | 5195 · 1.6 GB | — | 1456 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | cart | full | 4688 · 1.7 GB | — | 1554 · 0.4 GB | — | 126566 (nw=32768) · 37.6 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | sphe | full | 2516 · 3.4 GB | — | 283 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | cart | full | 2746 · 3.7 GB | — | 281 · 0.4 GB | — | 25908 (nw=8192) · 36.2 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | sphe | full | 1535 · 5.9 GB | — | 282 · 0.5 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | cart | full | 1552 · 6.2 GB | — | 299 · 0.5 GB | — | 8663 (nw=2048) · 20.4 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | sphe | full | 898 · 9.1 GB | — | 242 · 0.5 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | cart | full | 894 · 10.0 GB | — | 274 · 0.5 GB | — | 4809 (nw=2048) · 36.0 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | sphe | full | 130 · 47.5 GB | — | ⏳ | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | cart | full | 129 · 52.6 GB | — | ⏳ | — | 358 (nw=256) · 27.8 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### VMC, one SR + LM step of the Jastrow parameters (d ln Ψ/dc and dE_L/dc): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 4688 · 1.1 GB | — | 2632 · 0.4 GB | — | ⏳ | — | 27 |
| H2O (8) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| H2O (8) | cart | full | 4380 · 1.2 GB | — | 2505 · 0.4 GB | — | 227556 (nw=32768) · 10.2 GB | — | 27 |
| H2O (8) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | sphe | full | 3315 · 1.9 GB | — | 1354 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | cart | full | 2837 · 2.1 GB | — | 1448 · 0.4 GB | — | 63234 (nw=32768) · 37.6 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | sphe | full | 1300 · 4.7 GB | — | 271 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | cart | full | 1316 · 4.8 GB | — | 302 · 0.4 GB | — | 13704 (nw=8192) · 36.2 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | sphe | full | 705 · 8.9 GB | — | 250 · 0.5 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | cart | full | 667 · 9.5 GB | — | 264 · 0.5 GB | — | 4973 (nw=2048) · 20.5 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | sphe | full | 405 · 14.1 GB | — | 206 · 0.5 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | cart | full | 391 · 15.5 GB | — | 225 · 0.5 GB | — | 2896 (nw=2048) · 35.9 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | sphe | full | 52.3 · 77.7 GB | — | ⏳ | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | cart | full | 50.3 · 86.8 GB | — | ⏳ | — | 272 (nw=256) · 27.8 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_t + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 6490 · 1.0 GB | — | 5717 · 0.3 GB | — | ⏳ | — | 27 |
| H2O (8) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| H2O (8) | cart | full | 8929 · 1.0 GB | — | 5764 · 0.3 GB | — | 56537 (nw=32768) · 7.9 GB | — | 27 |
| H2O (8) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | sphe | full | 3388 · 2.1 GB | — | 2038 · 0.3 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | cart | full | 4049 · 2.1 GB | — | 2677 · 0.3 GB | — | 12690 (nw=32768) · 16.8 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | sphe | full | 1023 · 2.9 GB | — | 905 · 0.3 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | cart | full | 1124 · 2.9 GB | — | 1029 · 0.3 GB | — | 2269 (nw=8192) · 16.3 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | sphe | full | 427 · 3.2 GB | — | 437 · 0.3 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | cart | full | 481 · 3.0 GB | — | 378 · 0.3 GB | — | 805 (nw=4096) · 17.0 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | sphe | full | 221 · 3.8 GB | — | 232 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | cart | full | 237 · 3.6 GB | — | 246 · 0.3 GB | — | 382 (nw=2048) · 16.4 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | sphe | full | 19.6 · 8.9 GB | — | 22.3 · 0.5 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | cart | full | 19.1 · 9.4 GB | — | 22.3 · 0.4 GB | — | 27.6 (nw=1024) · 48.5 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_n + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| H2O (8) | sphe | full | 3651 · 1.1 GB | — | 2940 · 0.4 GB | — | ⏳ | — | 27 |
| H2O (8) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| H2O (8) | cart | full | 4878 · 1.1 GB | — | 3444 · 0.4 GB | — | 86359 (nw=32768) · 6.6 GB | — | 27 |
| H2O (8) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | sphe | full | 2845 · 2.2 GB | — | 1621 · 0.4 GB | — | ⏳ | — | 52 |
| (H2O)2 (16) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)2 (16) | cart | full | 3127 · 2.3 GB | — | 1935 · 0.4 GB | — | 18371 (nw=32768) · 12.9 GB | — | 52 |
| (H2O)2 (16) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | sphe | full | 949 · 3.0 GB | — | 804 · 0.4 GB | — | ⏳ | — | 104 |
| (H2O)4 (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)4 (32) | cart | full | 1074 · 2.9 GB | — | 939 · 0.4 GB | — | 2950 (nw=8192) · 13.2 GB | — | 104 |
| (H2O)4 (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | sphe | full | 431 · 3.4 GB | — | 417 · 0.4 GB | — | ⏳ | — | 155 |
| (H2O)6 (48) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)6 (48) | cart | full | 499 · 3.2 GB | — | 465 · 0.4 GB | — | 972 (nw=4096) · 13.1 GB | — | 155 |
| (H2O)6 (48) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | sphe | full | 215 · 3.9 GB | — | 230 · 0.4 GB | — | ⏳ | — | 206 |
| (H2O)8 (64) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)8 (64) | cart | full | 224 · 3.8 GB | — | 251 · 0.4 GB | — | 462 (nw=2048) · 11.8 GB | — | 206 |
| (H2O)8 (64) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | sphe | full | 22.3 · 8.7 GB | — | 22.7 · 0.5 GB | — | ⏳ | — | 514 |
| (H2O)20 (160) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| (H2O)20 (160) | cart | full | 22.2 · 8.4 GB | — | 22 · 0.5 GB | — | 30 (nw=1024) · 34.0 GB | — | 514 |
| (H2O)20 (160) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

### 02 ice Ih, 4 H2O, Γ point (ccECP, ccecp-ccpvtz pGTO, pyscf LDA orbitals, VMC-optimized J2 + J3)

Latest: jQMC `0.3.0a1 (34909e7)` (runs: genkai-c ✅, genkai-c-mpi ✅, miyabi-g ✅) · no previous version

#### MCMC: throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 2003 · 1.6 GB | — | 1886 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | 1530 · 1.7 GB | — | 1963 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | full | 1768 · 1.6 GB | — | 1684 · 0.5 GB | — | 4207 (nw=8192) · 31.3 GB | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | 2026 · 1.6 GB | — | 1881 · 0.5 GB | — | ⏳ | — | 104 |

#### GFMC_n (LRDMC, a = 0.30, tmove): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 210 · 3.8 GB | — | 222 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | 208 · 3.8 GB | — | 220 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | full | 203 · 4.0 GB | — | 212 · 0.5 GB | — | 741 (nw=4096) · 21.9 GB | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | 209 · 4.0 GB | — | 217 · 0.6 GB | — | ⏳ | — | 104 |

#### GFMC_t (LRDMC, a = 0.30, τ = 0.10, tmove): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 204 · 3.6 GB | — | 207 · 0.4 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | 208 · 3.5 GB | — | 206 · 0.4 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | full | 203 · 3.7 GB | — | 205 · 0.4 GB | — | 650 (nw=4096) · 12.1 GB | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | 203 · 3.7 GB | — | 204 · 0.4 GB | — | ⏳ | — | 104 |

#### MCMC + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 206 · 2.3 GB | — | 223 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 489 · 2.1 GB | — | 390 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### VMC, one SR step of the Jastrow parameters (d ln Ψ/dc): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 429 · 2.5 GB | — | 181 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 422 · 2.4 GB | — | 227 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### VMC, one SR + LM step of the Jastrow parameters (d ln Ψ/dc and dE_L/dc): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 168 · 3.3 GB | — | 124 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 165 · 3.3 GB | — | 139 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### MCMC + stress tensor and pressure (dE/dε): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 146 · 3.3 GB | — | 158 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 533 · 2.1 GB | — | 496 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_t + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 109 · 3.2 GB | — | 112 · 0.4 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 155 · 3.2 GB | — | 165 · 0.4 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_n + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 111 · 3.4 GB | — | 111 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 150 · 3.4 GB | — | 151 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_t + stress tensor and pressure (dE/dε): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 92.7 · 3.4 GB | — | 93.7 · 0.4 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 158 · 3.3 GB | — | 160 · 0.4 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_n + stress tensor and pressure (dE/dε): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| ice Ih (4 H2O) (32) | sphe | full | 91.7 · 3.8 GB | — | 91.8 · 0.6 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | sphe | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| ice Ih (4 H2O) (32) | cart | full | 156 · 3.5 GB | — | 162 · 0.5 GB | — | ⏳ | — | 104 |
| ice Ih (4 H2O) (32) | cart | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

### 03 silicon, k = (¼,¼,¼) (ccECP, QE LDA orbitals as B-spline or pGTO+PW, VMC-optimized J_DTN u χ f)

Latest: jQMC `0.3.0a1 (34909e7)` (runs: genkai-c ✅, genkai-c-mpi ✅, miyabi-g ✅) · no previous version

#### MCMC: throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 43796 · 0.8 GB | — | 34682 · 0.3 GB | — | 34709 (nw=8192) · 1.2 GB | — | 27 |
| Si2 (8) | bspline | mixed | 29126 · 0.8 GB | — | 27027 · 0.3 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | full | 13986 · 0.9 GB | — | 13761 · 0.3 GB | — | 12083 (nw=8192) · 3.2 GB | — | 27 |
| Si2 (8) | pgtopw | mixed | 14184 · 1.0 GB | — | 12170 · 0.4 GB | — | ⏳ | — | 27 |
| Si8 (32) | bspline | full | 8253 · 1.0 GB | — | 6079 · 0.4 GB | — | 2935 (nw=4096) · 28.4 GB | — | 106 |
| Si8 (32) | bspline | mixed | 6881 · 1.0 GB | — | 5698 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | full | 2379 · 1.8 GB | — | 2553 · 0.4 GB | — | 1930 (nw=4096) · 28.2 GB | — | 106 |
| Si8 (32) | pgtopw | mixed | 2472 · 1.8 GB | — | 2732 · 0.4 GB | — | ⏳ | — | 106 |
| Si16 (64) | bspline | full | 1414 · 2.1 GB | — | 1465 · 0.9 GB | — | 895 (nw=2048) · 16.5 GB | — | 212 |
| Si16 (64) | bspline | mixed | 1420 · 2.1 GB | — | 1487 · 0.9 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | full | 590 · 2.5 GB | — | 614 · 0.4 GB | — | 557 (nw=512) · 9.9 GB | — | 212 |
| Si16 (64) | pgtopw | mixed | 637 · 2.5 GB | — | 685 · 0.4 GB | — | ⏳ | — | 212 |
| Si32 (128) | bspline | full | 358 · 4.0 GB | — | 417 · 2.9 GB | — | 202 (nw=512) · 13.3 GB | — | 423 |
| Si32 (128) | bspline | mixed | 370 · 4.0 GB | — | 130 · 3.4 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | full | 100 · 4.1 GB | — | 96.4 · 0.4 GB | — | 143 (nw=256) · 19.6 GB | — | 423 |
| Si32 (128) | pgtopw | mixed | 106 · 4.0 GB | — | 102 · 0.5 GB | — | ⏳ | — | 423 |
| Si64 (256) | bspline | full | 82.9 · 10.2 GB | — | ⏳ | — | 26.6 (nw=32) · 8.5 GB | — | 845 |
| Si64 (256) | bspline | mixed | 80.1 · 10.2 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | full | 15.2 · 12.2 GB | — | 11.4 · 0.8 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | 16.6 · 12.3 GB | — | 11.6 · 0.7 GB | — | ⏳ | — | 845 |

#### GFMC_n (LRDMC, a = 0.30, tmove): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 7223 · 0.9 GB | — | 5622 · 0.4 GB | — | 35790 (nw=8192) · 1.4 GB | — | 27 |
| Si2 (8) | bspline | mixed | 5581 · 0.9 GB | — | 4913 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | full | 2769 · 2.0 GB | — | 2016 · 0.4 GB | — | 6940 (nw=2048) · 1.4 GB | — | 27 |
| Si2 (8) | pgtopw | mixed | 2788 · 2.1 GB | — | 2793 · 0.5 GB | — | ⏳ | — | 27 |
| Si8 (32) | bspline | full | 1490 · 1.5 GB | — | 1242 · 0.8 GB | — | 1666 (nw=4096) · 27.4 GB | — | 106 |
| Si8 (32) | bspline | mixed | 1415 · 1.6 GB | — | 1151 · 0.8 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | full | 426 · 3.1 GB | — | 448 · 0.5 GB | — | 612 (nw=4096) · 27.3 GB | — | 106 |
| Si8 (32) | pgtopw | mixed | 441 · 3.0 GB | — | 523 · 0.5 GB | — | ⏳ | — | 106 |
| Si16 (64) | bspline | full | 350 · 3.8 GB | — | 332 · 2.0 GB | — | 259 (nw=2048) · 15.9 GB | — | 212 |
| Si16 (64) | bspline | mixed | 311 · 3.0 GB | — | 320 · 1.8 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | full | 106 · 5.6 GB | — | 120 · 0.5 GB | — | 155 (nw=256) · 5.8 GB | — | 212 |
| Si16 (64) | pgtopw | mixed | 111 · 5.5 GB | — | 129 · 0.5 GB | — | ⏳ | — | 212 |
| Si32 (128) | bspline | full | 58.5 · 11.2 GB | — | ⏳ | — | 35.7 (nw=512) · 14.3 GB | — | 423 |
| Si32 (128) | bspline | mixed | 57 · 8.8 GB | — | ⏳ | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | full | 21.8 · 11.5 GB | — | 24.1 · 0.6 GB | — | 28.1 (nw=128) · 10.3 GB | — | 423 |
| Si32 (128) | pgtopw | mixed | 24.5 · 11.4 GB | — | 25.8 · 0.6 GB | — | ⏳ | — | 423 |
| Si64 (256) | bspline | full | 10 · 34.5 GB | — | ⏳ | — | 4.33 (nw=32) · 9.2 GB | — | 845 |
| Si64 (256) | bspline | mixed | 9.46 · 25.1 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | full | 3.96 · 39.0 GB | — | 3.61 · 1.1 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | 4.05 · 41.3 GB | — | 3.69 · 1.1 GB | — | ⏳ | — | 845 |

#### GFMC_t (LRDMC, a = 0.30, τ = 0.10, tmove): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 9429 · 0.8 GB | — | 8517 · 0.3 GB | — | 21752 (nw=8192) · 2.2 GB | — | 27 |
| Si2 (8) | bspline | mixed | 7998 · 0.8 GB | — | 7299 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | full | 2845 · 1.9 GB | — | 2789 · 0.4 GB | — | 5727 (nw=4096) · 2.1 GB | — | 27 |
| Si2 (8) | pgtopw | mixed | 2781 · 2.0 GB | — | 2753 · 0.4 GB | — | ⏳ | — | 27 |
| Si8 (32) | bspline | full | 1634 · 1.2 GB | — | 1300 · 0.4 GB | — | 1282 (nw=2048) · 13.8 GB | — | 106 |
| Si8 (32) | bspline | mixed | 1513 · 1.2 GB | — | 544 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | full | 411 · 2.9 GB | — | 391 · 0.4 GB | — | 611 (nw=4096) · 29.2 GB | — | 106 |
| Si8 (32) | pgtopw | mixed | 428 · 2.9 GB | — | 485 · 0.4 GB | — | ⏳ | — | 106 |
| Si16 (64) | bspline | full | 342 · 2.6 GB | — | 115 · 0.9 GB | — | 218 (nw=2048) · 18.3 GB | — | 212 |
| Si16 (64) | bspline | mixed | 320 · 2.6 GB | — | 306 · 0.9 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | full | 103 · 5.3 GB | — | 111 · 0.4 GB | — | 162 (nw=256) · 6.3 GB | — | 212 |
| Si16 (64) | pgtopw | mixed | 108 · 5.4 GB | — | 121 · 0.5 GB | — | ⏳ | — | 212 |
| Si32 (128) | bspline | full | 60.4 · 5.3 GB | — | 74.8 · 2.9 GB | — | 33.7 (nw=512) · 15.2 GB | — | 423 |
| Si32 (128) | bspline | mixed | 58 · 5.6 GB | — | 73.7 · 3.4 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | full | 22.1 · 11.2 GB | — | 22.7 · 0.5 GB | — | 28.1 (nw=128) · 12.1 GB | — | 423 |
| Si32 (128) | pgtopw | mixed | 22.9 · 10.9 GB | — | 24.4 · 0.5 GB | — | ⏳ | — | 423 |
| Si64 (256) | bspline | full | 9.76 · 11.9 GB | — | ⏳ | — | 4.35 (nw=32) · 9.7 GB | — | 845 |
| Si64 (256) | bspline | mixed | 9.67 · 12.0 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | full | 3.94 · 39.5 GB | — | 3.55 · 0.9 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | 4.19 · 39.4 GB | — | 3.62 · 0.9 GB | — | ⏳ | — | 845 |

#### MCMC + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 4781 · 0.9 GB | — | 4979 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 2230 · 2.3 GB | — | 3261 · 0.5 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 1245 · 1.2 GB | — | 1357 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 563 · 2.5 GB | — | 694 · 0.4 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 290 · 2.5 GB | — | 265 · 0.9 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 141 · 4.6 GB | — | 182 · 0.5 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 52.6 · 6.6 GB | — | 55.6 · 2.9 GB | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 27.8 · 10.3 GB | — | 32.6 · 0.6 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 8.13 · 25.8 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 4.65 · 31.2 GB | — | 5.24 · 0.9 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### VMC, one SR step of the Jastrow parameters (d ln Ψ/dc): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 6316 · 1.1 GB | — | 2837 · 0.7 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 4040 · 2.2 GB | — | 4317 · 0.8 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 3324 · 1.6 GB | — | 3343 · 0.6 GB | — | ⏳ | — | 106 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 1238 · 2.1 GB | — | 1293 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 906 · 3.8 GB | — | 591 · 1.1 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 351 · 5.1 GB | — | 423 · 0.6 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 261 · 8.8 GB | — | 168 · 2.9 GB | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 81.5 · 10.2 GB | — | 78.5 · 0.7 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 52.8 · 28.9 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 15.6 · 30.9 GB | — | 18.4 · 1.0 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### VMC, one SR + LM step of the Jastrow parameters (d ln Ψ/dc and dE_L/dc): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 5000 · 1.1 GB | — | 6250 · 0.7 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 2899 · 2.2 GB | — | 3038 · 0.8 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 1244 · 1.5 GB | — | 1548 · 0.6 GB | — | ⏳ | — | 106 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 603 · 2.2 GB | — | 726 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 267 · 3.2 GB | — | 260 · 1.1 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 126 · 4.5 GB | — | 172 · 0.6 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 42.5 · 8.4 GB | — | 48.9 · 3.4 GB | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 23.9 · 10.4 GB | — | 28.5 · 0.6 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 6.42 · 28.0 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 4.07 · 33.2 GB | — | 4.74 · 0.9 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### MCMC + stress tensor and pressure (dE/dε): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 4724 · 0.9 GB | — | 5333 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 2505 · 2.1 GB | — | 2830 · 0.5 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 1560 · 1.8 GB | — | 1729 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 638 · 2.5 GB | — | 754 · 0.4 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 468 · 2.7 GB | — | 368 · 0.9 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 190 · 4.5 GB | — | 238 · 0.5 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 110 · 6.5 GB | — | 101 · 2.9 GB | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 42.1 · 10.6 GB | — | 46.3 · 0.6 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 22.8 · 25.7 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 7.76 · 35.2 GB | — | 9.03 · 0.9 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_t + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 5091 · 0.8 GB | — | 3632 · 0.3 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 1823 · 2.0 GB | — | 1117 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 914 · 1.2 GB | — | 415 · 0.4 GB | — | ⏳ | — | 107 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 300 · 2.6 GB | — | 327 · 0.4 GB | — | ⏳ | — | 107 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 177 · 2.4 GB | — | 195 · 0.9 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 71.7 · 5.1 GB | — | 79.5 · 0.4 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 31.5 · 4.8 GB | — | 38 · 2.9 GB | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 15.1 · 10.5 GB | — | 15.9 · 0.5 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 4.85 · 12.1 GB | — | ⏳ | — | ⏳ | — | 846 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 1.86 · 32.4 GB | — | 2.33 · 0.9 GB | — | ⏳ | — | 846 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_n + atomic forces (dE/dR): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 2899 · 0.9 GB | — | 2314 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 1619 · 2.3 GB | — | 1374 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 749 · 1.4 GB | — | 662 · 0.8 GB | — | ⏳ | — | 106 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 288 · 3.1 GB | — | 327 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 170 · 4.0 GB | — | 158 · 2.0 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 75.3 · 5.3 GB | — | 85.5 · 0.5 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 30.8 · 11.3 GB | — | ⏳ | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 15.3 · 10.3 GB | — | 16.5 · 0.6 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 4.64 · 34.5 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 2.61 · 34.4 GB | — | 2.41 · 1.1 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_t + stress tensor and pressure (dE/dε): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 5720 · 0.8 GB | — | 3928 · 0.3 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 1871 · 2.2 GB | — | 1666 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 960 · 1.5 GB | — | 894 · 0.4 GB | — | ⏳ | — | 107 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 315 · 2.9 GB | — | 348 · 0.4 GB | — | ⏳ | — | 107 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 243 · 2.5 GB | — | 241 · 0.9 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 83.4 · 5.1 GB | — | 90.9 · 0.4 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 44.3 · 5.0 GB | — | 54.7 · 2.9 GB | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 19.1 · 10.4 GB | — | 19.2 · 0.5 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 7.62 · 12.6 GB | — | ⏳ | — | ⏳ | — | 846 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 3.37 · 33.2 GB | — | 2.99 · 0.9 GB | — | ⏳ | — | 846 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

#### GFMC_n + stress tensor and pressure (dE/dε): throughput (walker·steps / s, one node) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| Si2 (8) | bspline | full | 3026 · 0.9 GB | — | 2121 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si2 (8) | pgtopw | full | 1784 · 2.4 GB | — | 1490 · 0.4 GB | — | ⏳ | — | 27 |
| Si2 (8) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | bspline | full | 940 · 2.0 GB | — | 716 · 0.8 GB | — | ⏳ | — | 106 |
| Si8 (32) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si8 (32) | pgtopw | full | 318 · 3.0 GB | — | 359 · 0.5 GB | — | ⏳ | — | 106 |
| Si8 (32) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | bspline | full | 210 · 4.0 GB | — | 215 · 2.0 GB | — | ⏳ | — | 212 |
| Si16 (64) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si16 (64) | pgtopw | full | 83 · 5.4 GB | — | 95 · 0.5 GB | — | ⏳ | — | 212 |
| Si16 (64) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | bspline | full | 38.6 · 11.3 GB | — | ⏳ | — | ⏳ | — | 423 |
| Si32 (128) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si32 (128) | pgtopw | full | 19.2 · 10.9 GB | — | 19.8 · 0.6 GB | — | ⏳ | — | 423 |
| Si32 (128) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | bspline | full | 7.43 · 34.6 GB | — | ⏳ | — | ⏳ | — | 845 |
| Si64 (256) | bspline | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |
| Si64 (256) | pgtopw | full | 3.31 · 33.2 GB | — | 3.02 · 1.1 GB | — | ⏳ | — | 845 |
| Si64 (256) | pgtopw | mixed | ⏳ | — | ⏳ | — | ⏳ | — | — |

### 04 naphthalene and aspirin (rMD17 frame 0; ccECP cc-pVDZ cart, LDA orbitals), VMC optimizer; parameters j = J2 + J3, jmo = J2 + J3 + MO coefficients

Latest: jQMC `0.3.0a1 (34909e7)` (runs: genkai-c ✅, genkai-c-mpi ✅, miyabi-g ✅) · no previous version

#### VMC optimizer, one SR step (stochastic reconfiguration, CG): optimizer time per optimization step (ms: gF + optimizer + parameter update, no sampling) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| naphthalene (48) | j | full | 4782 · 5.4 GB | — | 2652 · 0.4 GB | — | 4877 (nw=64) · 1.1 GB | — | 40 |
| naphthalene (48) | j | mixed | 5106 · 5.5 GB | — | 3584 · 0.4 GB | — | 6915 (nw=8192) · 11.7 GB | — | 40 |
| naphthalene (48) | jmo | full | 8786 · 8.5 GB | — | 4681 · 0.5 GB | — | 10870 (nw=1024) · 6.2 GB | — | 40 |
| naphthalene (48) | jmo | mixed | 20177 · 8.5 GB | — | 5447 · 0.5 GB | — | 12845 (nw=8192) · 12.0 GB | — | 40 |
| aspirin (68) | j | full | 6387 · 7.7 GB | — | 3298 · 0.5 GB | — | 5442 (nw=256) · 2.1 GB | — | 40 |
| aspirin (68) | j | mixed | 6434 · 7.8 GB | — | 3696 · 0.5 GB | — | 7353 (nw=8192) · 18.6 GB | — | 40 |
| aspirin (68) | jmo | full | 14518 · 13.0 GB | — | 6169 · 0.5 GB | — | 13618 (nw=1024) · 9.4 GB | — | 40 |
| aspirin (68) | jmo | mixed | 15397 · 13.0 GB | — | 6873 · 0.5 GB | — | 15668 (nw=8192) · 19.0 GB | — | 40 |

#### VMC optimizer, one linear-method step (LM subspace 20): optimizer time per optimization step (ms: gF + optimizer + parameter update, no sampling) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| naphthalene (48) | j | full | 5257 · 8.3 GB | — | 3032 · 0.5 GB | — | 6504 (nw=1024) · 6.8 GB | — | 40 |
| naphthalene (48) | j | mixed | 6912 · 8.4 GB | — | 4135 · 0.5 GB | — | 8443 (nw=8192) · 13.0 GB | — | 40 |
| naphthalene (48) | jmo | full | 23609 · 13.1 GB | — | 5357 · 0.5 GB | — | 13201 (nw=1024) · 6.9 GB | — | 40 |
| naphthalene (48) | jmo | mixed | 22953 · 13.0 GB | — | 5846 · 0.5 GB | — | 15214 (nw=8192) · 13.2 GB | — | 40 |
| aspirin (68) | j | full | 13898 · 11.8 GB | — | 3506 · 0.5 GB | — | 7142 (nw=64) · 1.6 GB | — | 40 |
| aspirin (68) | j | mixed | 14895 · 11.8 GB | — | 4058 · 0.5 GB | — | 9040 (nw=64) · 1.6 GB | — | 40 |
| aspirin (68) | jmo | full | 41035 · 20.5 GB | — | 6759 · 0.6 GB | — | 16105 (nw=1024) · 9.4 GB | — | 40 |
| aspirin (68) | jmo | mixed | 41738 · 20.4 GB | — | 7931 · 0.6 GB | — | 18097 (nw=8192) · 20.9 GB | — | 40 |

#### VMC optimizer, one linear-method step (full LM): optimizer time per optimization step (ms: gF + optimizer + parameter update, no sampling) · peak memory

| System (Ne) | orbitals | precision | genkai-c | vs prev | genkai-c-mpi | vs prev | miyabi-g (best nw/GPU) | vs prev | steps/meas. |
|---|---|---|---|---|---|---|---|---|---|
| naphthalene (48) | j | full | 16831 · 10.9 GB | — | 27831 · 2.8 GB | — | 9586 (nw=64) · 5.8 GB | — | 40 |
| naphthalene (48) | j | mixed | 16682 · 10.9 GB | — | 28658 · 2.8 GB | — | 11696 (nw=8192) · 13.0 GB | — | 40 |
| naphthalene (48) | jmo | full | 131624 · 24.0 GB | — | ⏳ | — | 34179 (nw=1024) · 9.0 GB | — | 40 |
| naphthalene (48) | jmo | mixed | 120166 · 24.3 GB | — | ⏳ | — | 36221 (nw=1024) · 9.0 GB | — | 40 |
| aspirin (68) | j | full | 31064 · 16.8 GB | — | ⏳ | — | 12607 (nw=64) · 8.5 GB | — | 40 |
| aspirin (68) | j | mixed | 36463 · 17.2 GB | — | ⏳ | — | 14253 (nw=64) · 8.5 GB | — | 40 |
| aspirin (68) | jmo | full | 367786 · 49.5 GB | — | ⏳ | — | 82673 (nw=1024) · 15.9 GB | — | 40 |
| aspirin (68) | jmo | mixed | 376268 · 48.7 GB | — | ⏳ | — | 83643 (nw=1024) · 15.9 GB | — | 40 |

## Basis sets

The Gaussian basis sets are pyscf's built-in sets, loaded by name: the ccECP ones (`ccecp-ccpvdz` …
`ccecp-aug-cc-pV6Z`) and, for the all-electron hydrogen systems, `cc-pV5Z`.

The exceptions are the periodic GTO inputs of checks 02, 03 and 06 (O2 solid, ice, silicon) and the pyscf-pbc
twins of the oxygen systems in 04 and 05. They use reduced contractions, with fewer primitives than pyscf's
`ccecp-ccpvdz` (no very tight or very diffuse ones), to keep the periodic SCF cheap. These are written inline in
the inputs and come from jQMC: H and O from
[examples/jqmc-example06/01DFT/run_pyscf.py](https://github.com/jqmc-project/jQMC/blob/main/examples/jqmc-example06/01DFT/run_pyscf.py)
(labelled "ccECP cc-pVDZ" there, hence the file names `*_ccecp_ccpvdz_cart.h5`), Si from
[tests/trexio_example_files/run_pyscf_Si_pbc_gamma.py](https://github.com/jqmc-project/jQMC/blob/main/tests/trexio_example_files/run_pyscf_Si_pbc_gamma.py).
A check needs only that pyscf and jQMC use the same basis.

## Input data

The DFT outputs are not shipped: `python scripts/run_dft.py <dir>` remakes them from the inputs in place (the pyscf
TREXIO files and the Quantum ESPRESSO save directories), and the drivers start from there. The DFT logs are kept (they
give the reference energies). No jQMC Hamiltonian is stored either: the drivers convert the DFT output with jqmc-tool. An optimized Jastrow
factor (benchmarks 01–03, also used by validation 08) cannot be remade (a new optimization would not give the same
parameters), so it is stored as JSON, a lossless copy of the HDF5 group that `scripts/transplant_jastrow.py` puts
back into the converted Hamiltonian.


## Pseudopotentials

The pseudopotentials come from two libraries:

- the [ccECP library](https://pseudopotentiallibrary.org): the effective core potentials of every system except the all-electron
  hydrogen ones, i.e. the ccECP basis sets and ECPs that pyscf takes by name and the `*.ccECP.upf` files read by Quantum ESPRESSO;
- the [Quantum ESPRESSO pseudopotential library](https://pseudopotentials.quantum-espresso.org): the all-electron
  `H.coulomb-ae.UPF` of the hydrogen systems.

The UPF files are not shipped. [`pseudopotentials.toml`](pseudopotentials.toml) lists each one with its download
URL and checksum; `python scripts/fetch_pseudopotentials.py` downloads them into place before the DFT runs.

## License

The data and scripts of this repository are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (see [LICENSE](LICENSE)). Third-party data, such as
the pseudopotential coefficients above, remain under the terms of their sources.
