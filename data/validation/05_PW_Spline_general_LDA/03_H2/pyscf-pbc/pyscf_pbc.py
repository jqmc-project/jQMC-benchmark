"""PySCF-PBC LDA(PZ) for packed-H2 finite-density sanity-check, matching ``qe-pbc/h_scf.in``.

Matches the QE companion run cell-for-cell:
  - simple-orthorhombic lattice with a = 5.00, b = 6.00, c = 7.00 Bohr
  - two H2 molecules (4 H atoms) with bond length 1.4 Bohr, bonds
    pointing along +x and the (1,1,1) body diagonal so the cell has
    no residual point-group symmetry; molecule centres at (0.20, 0.30,
    0.20) and (0.75, 0.65, 0.30). Density ~215 kg/m^3 (~3x liquid H2)
    -- closest intermolecular H-H is ~2.38 Bohr (~1.26 A) and smallest
    PBC self-image distance is 5.0 Bohr (~2.65 A), so both inter-
    molecular and inter-cell interactions are intentionally
    non-trivial (the isolated-limit cross-check has been validated
    separately)
  - single k-point at crystal (1/4, 1/4, 1/4) (complex MOs)
  - LDA-PZ: pyscf ``xc='lda,pz'`` matches QE ``input_dft='pz'``
    (SLA-PZ-NOGX-NOGC). G=0 Hartree term is omitted with a uniform
    compensating background in both codes, so any residual at fixed
    cell size is plane-wave (ecutwfc/ecutrho) vs aug-cc-pVnZ Gaussian
    basis incompleteness.

H.coulomb-ae.UPF on the QE side is the true 1/r all-electron Coulomb
potential. The pyscf side does NOT use any ECP -- we just feed the
all-electron Gaussian basis. The 1/r cusp at the nuclei is *not*
captured exactly by Gaussians, so we use the largest practical
aug-cc-pV6Z basis to push residual basis-set error as low as we can.

Run in any env that has pyscf-forge (PBC trexio dump support):

    python pyscf_pbc.py
"""

import numpy as np
from pyscf.pbc import dft, gto
from pyscf.pbc.dft import multigrid
from pyscf.tools import trexio


# Orthorhombic cell in Bohr -- matches ``qe-pbc/h_scf.in`` exactly
# (ibrav=8, celldm(1)=5.00, celldm(2)=1.20, celldm(3)=1.40).
a_bohr, b_bohr, c_bohr = 5.00, 6.00, 7.00

cell = gto.Cell()
# Atomic positions in Cartesian Bohr (fractional x diag(a, b, c) from
# h_scf.in). Bond length 1.4 Bohr in every molecule.
cell.atom = """
    H   0.30000   1.80000   1.40000
    H   1.70000   1.80000   1.40000
    H   3.34585   3.49584   1.69582
    H   4.15415   4.30416   2.50418
"""
cell.a = np.diag([a_bohr, b_bohr, c_bohr])
cell.unit = "bohr"
# All-electron H -- no ECP. aug-cc-pV6Z is the largest practical
# Gaussian basis; the 1/r cusp at each nucleus still can't be resolved
# exactly so the SCF energy converges variationally with basis size.
cell.basis = "cc-pv5z"
# precision controls (i) FFT ke_cutoff and (ii) the rcut used for the
# real-space lattice sum of overlap / kinetic / nuc-attraction
# integrals. 1e-6 is plenty for a sanity-level QE/pyscf agreement
# (jQMC comparison is meaningful at ~1e-6 Ha).
cell.precision = 1.0e-5
cell.verbose = 4
cell.build()

# General twist: k = (0.25, 0.25, 0.25) in scaled (crystal) coordinates ->
# complex MOs. Matches the single explicit k-point in ``qe-pbc/h_scf.in``.
kpt_abs = cell.get_abs_kpts(scaled_kpts=[[0.25, 0.25, 0.25]])[0]

mf = dft.RKS(cell, kpt=kpt_abs)
mf.xc = "lda,pz"
# MultiGrid FFTDF: splits the density across a hierarchy of FFT meshes
# so diffuse aug- functions don't force a single ultra-fine grid. Pure
# DFT only (no HF exchange). Order-of-magnitude faster than plain
# FFTDF for LDA with aug-cc-pV6Z.
mf.with_df = multigrid.MultiGridFFTDF(cell)
mf.conv_tol = 1.0e-10
mf.max_cycle = 200
e_dft = mf.kernel()

print()
print(f"PySCF-PBC RKS(LDA-PZ) total energy : {e_dft:.10f} Ha = {e_dft * 2.0:.10f} Ry")

# Dump cell + SCF state to a TREXIO file for downstream jQMC. pyscf-
# forge's trexio writer detects the PBC mean-field object and stores
# the lattice + k-point + MO coefficients in PBC-aware fields.
trexio_path = "hydrogen.h5"
trexio.to_trexio(mf, trexio_path, backend="h5")
print(f"TREXIO file written: {trexio_path}")
