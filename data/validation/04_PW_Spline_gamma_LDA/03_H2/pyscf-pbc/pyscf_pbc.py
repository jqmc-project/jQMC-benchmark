"""PySCF-PBC LDA(PZ) for the single-H2 Gamma-point sanity-check, matching ``qe-pbc/h_scf.in``.

Matches the QE companion run cell-for-cell:
  - simple-cubic lattice with a = b = c = 10.00 Bohr
  - one H2 molecule (2 H atoms), bond length 1.4 Bohr along z, centred
    at the cell centre (5.0, 5.0, 5.0) Bohr. The 10 Bohr box leaves
    ~8.6 Bohr between an atom and its nearest periodic image, so the
    molecule is effectively isolated -- this is the simplest possible
    AE cross-check before the dense / periodic systems.
  - single k-point at Gamma
  - LDA-PZ: pyscf ``xc='lda,pz'`` matches QE ``input_dft='pz'``
    (SLA-PZ-NOGX-NOGC). G=0 Hartree term is omitted with a uniform
    compensating background in both codes, so any residual at fixed
    cell size is plane-wave (ecutwfc/ecutrho) vs Gaussian basis
    incompleteness.

H.coulomb-ae.UPF on the QE side is the true 1/r all-electron Coulomb
potential. The pyscf side does NOT use any ECP -- we just feed the
all-electron Gaussian basis. The 1/r cusp at the nuclei is *not*
captured exactly by Gaussians, so we use a large cc-pV5Z basis to push
residual basis-set error as low as we can. (We deliberately avoid the
aug- diffuse functions: in PBC they are nearly linearly dependent
across periodic images and inflate the FFT ke_cutoff; the open-BC
companion pyscf_open.py uses the same cc-pV5Z so the open-vs-pbc
comparison is basis-for-basis identical.)

Run in any env that has pyscf-forge (PBC trexio dump support):

    python pyscf_pbc.py
"""

import numpy as np
from pyscf.pbc import dft, gto
from pyscf.pbc.dft import multigrid
from pyscf.tools import trexio


# Simple-cubic cell in Bohr -- matches ``qe-pbc/h_scf.in`` exactly
# (ibrav=1, celldm(1)=10.00).
a_bohr = 10.00

cell = gto.Cell()
# One H2: bond 1.4 Bohr along z, centred at (5.0, 5.0, 5.0) Bohr
# (fractional (0.5, 0.5, 0.5) x a, with +/- 0.7 Bohr along z).
cell.atom = """
    H   5.00000   5.00000   4.30000
    H   5.00000   5.00000   5.70000
"""
cell.a = np.diag([a_bohr, a_bohr, a_bohr])
cell.unit = "bohr"
# All-electron H -- no ECP. cc-pV5Z (no aug-, see module docstring).
cell.basis = "cc-pv5z"
# precision controls (i) FFT ke_cutoff and (ii) the rcut used for the
# real-space lattice sum of overlap / kinetic / nuc-attraction
# integrals. 1e-6 is plenty for a sanity-level QE/pyscf agreement
# (jQMC comparison is meaningful at ~1e-6 Ha).
cell.precision = 1.0e-5
cell.verbose = 4
cell.build()

mf = dft.RKS(cell)
mf.xc = "lda,pz"
# MultiGrid FFTDF: splits the density across a hierarchy of FFT meshes.
# Pure DFT only (no HF exchange). Faster than plain FFTDF for LDA.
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

# Dump cell + SCF state to a TREXIO file for downstream jQMC. pyscf-forge's
# trexio writer detects the PBC mean-field object and stores the lattice +
# k-point + MO coefficients in PBC-aware fields.
trexio_path = "H2.h5"
trexio.to_trexio(mf, trexio_path, backend="h5")
print(f"TREXIO file written: {trexio_path}")