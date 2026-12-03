"""PySCF-PBC LDA(PZ) for methane in the same cubic cell as ``qe-pbc/pw.in``.

General-k counterpart to 13sanity-check-PW-Spline-gamma-LDA/01methane:
the SCF is run at a single explicit k-point at crystal (1/4, 1/4, 1/4)
(complex MOs) instead of Gamma, to exercise the k-resolved PW / Spline
projection paths.

Switching from HF to LDA-PZ removes the EXX divergence treatment as a
confounding variable. The Hartree G=0 term is handled identically in both
codes (Ewald-type omission with uniform compensating background), so any
residual at fixed cell size is just plane-wave vs Gaussian basis-set
incompleteness.

xc functional: Slater exchange + Perdew-Zunger 1981 correlation.
  pyscf:  xc = 'lda,pz'
  QE   :  input_dft = 'pz'   (SLA-PZ-NOGX-NOGC)

Run in any env that has pyscf-forge (PBC trexio dump support):

    python pyscf_pbc.py
"""

import numpy as np
from pyscf.pbc import dft, gto
from pyscf.pbc.dft import multigrid
from pyscf.tools import trexio


# Cubic cell, a = 8.0 Ang -- matches ``qe-pbc/pw.in`` (celldm(1) = 15.1178 Bohr).
a = 8.0

cell = gto.Cell()
cell.atom = """
    C   4.00000000   4.00000000   4.00000000
    H   4.62758500   4.62758500   4.62758500
    H   3.37241500   3.37241500   4.62758500
    H   3.37241500   4.62758500   3.37241500
    H   4.62758500   3.37241500   3.37241500
"""
cell.a = np.diag([a, a, a])
cell.basis = "ccecp-aug-cc-pV6Z"
cell.ecp = "ccecp"
cell.unit = "angstrom"
cell.precision = 1.0e-8
cell.verbose = 4
cell.build()

# General twist: k = (0.25, 0.25, 0.25) in scaled (crystal) coordinates ->
# complex MOs. Matches the single explicit k-point in ``qe-pbc/pw.in``.
kpt_abs = cell.get_abs_kpts(scaled_kpts=[[0.25, 0.25, 0.25]])[0]

# MultiGrid FFTDF: splits the density across a hierarchy of FFT meshes so
# the diffuse aug- functions don't force a single ultra-fine grid. Pure
# DFT only (no HF exchange). Order-of-magnitude faster than plain FFTDF
# for LDA with aug-cc-pV5Z.
mf = dft.RKS(cell, kpt=kpt_abs)
mf.xc = "lda,pz"
mf.with_df = multigrid.MultiGridFFTDF(cell)
mf.conv_tol = 1.0e-10
mf.max_cycle = 200
e_dft = mf.kernel()

print()
print(f"PySCF-PBC RKS(LDA-PZ) total energy : {e_dft:.10f} Ha = {e_dft * 2.0:.10f} Ry")

# Dump cell + SCF state to a TREXIO file for downstream jQMC. pyscf-forge's
# trexio writer detects the PBC mean-field object and stores the lattice +
# k-point + MO coefficients in PBC-aware fields.
trexio_path = "methane.h5"
trexio.to_trexio(mf, trexio_path, backend="h5")
print(f"TREXIO file written: {trexio_path}")
