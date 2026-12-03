"""PySCF-PBC LDA(PZ) for the H32 molecular-hydrogen Gamma-point sanity-check, matching ``qe-pbc/h_scf.in``.

Matches the QE companion run cell-for-cell:
  - simple-cubic lattice with a = b = c = 7.673008 Bohr (4.060381 Ang).
    The number density matches the H128 metallic reference of
    16PBC-force-check exactly (rs = 1.5 Bohr; a = a_H128 * (32/128)^(1/3)).
  - 16 H2 molecules (32 H atoms), bond length 1.4 Bohr, random positions
    and orientations (seed-0 packing), minimum intermolecular H-H
    distance 1.200 Ang (2.268 Bohr) -- a deliberately MOLECULAR
    configuration (unlike the atomic/metallic H128 snapshot) at the same
    compression.
  - single k-point at Gamma
  - LDA-PZ: pyscf ``xc='lda,pz'`` matches QE ``input_dft='pz'``
    (SLA-PZ-NOGX-NOGC). G=0 Hartree term is omitted with a uniform
    compensating background in both codes, so any residual at fixed
    cell size is plane-wave (ecutwfc/ecutrho) vs Gaussian basis
    incompleteness.

H.coulomb-ae.UPF on the QE side is the true 1/r all-electron Coulomb
potential. The pyscf side does NOT use any ECP -- we just feed the
all-electron Gaussian basis. We use cc-pV5Z (no aug-: in PBC the diffuse
aug- functions are nearly linearly dependent across periodic images and
inflate the FFT ke_cutoff), consistent with the 03H2 single-H2 cell.

NOTE on cost: cc-pV5Z on 32 H atoms is ~1760 basis functions, and the
all-electron 1/r cusp drives a large FFT ke_cutoff -- this PBC run is
heavy. If it is too slow / memory-bound, drop to cc-pVQZ or cc-pVTZ
(the QE-vs-pyscf comparison stays meaningful at the ~1e-3 Ha level).

Run in any env that has pyscf-forge (PBC trexio dump support):

    python pyscf_pbc.py
"""

import numpy as np
from pyscf.pbc import dft, gto
from pyscf.pbc.dft import multigrid
from pyscf.tools import trexio


# Simple-cubic cell in Bohr -- matches ``qe-pbc/h_scf.in`` exactly
# (ibrav=0, CELL_PARAMETERS 4.060381 Ang = 7.673008 Bohr cubic).
a_bohr = 7.673008

cell = gto.Cell()
# 16 H2 molecules (32 atoms), Cartesian Bohr = fractional x a_bohr.
# Identical configuration to qe-pbc/h_scf.in and H32.vasp.
cell.atom = """
    H     4.77526   2.64277   7.60081
    H     4.99956   1.49739   0.70098
    H     5.28241   5.90660   4.15074
    H     4.02703   5.28827   4.19174
    H     3.30481   7.18167   6.73811
    H     4.15083   6.46842   7.59574
    H     1.25973   6.39115   5.70524
    H     0.02957   6.38662   6.37358
    H     2.25945   1.69676   3.75927
    H     2.89860   0.60943   3.15165
    H     6.61650   3.46735   6.02427
    H     0.27300   3.59251   5.60385
    H     6.02969   3.62498   2.22017
    H     6.39614   4.97609   2.20595
    H     7.50081   0.15084   4.47045
    H     7.53351   7.12294   3.25898
    H     1.28077   4.68397   7.38554
    H     2.13300   3.87523   0.47387
    H     1.27430   4.00109   2.96047
    H     0.37505   2.93668   3.09599
    H     0.32865   1.48168   0.45346
    H     1.10737   1.46874   6.96311
    H     5.54511   1.32048   3.96526
    H     4.56421   2.27129   4.27149
    H     0.62475   6.85955   0.99280
    H     1.92216   7.38281   0.93885
    H     3.07350   5.13732   2.13912
    H     4.14276   4.67454   1.36289
    H     5.37502   0.27730   5.97317
    H     6.40438   1.15962   6.32236
    H     2.88516   3.09112   5.79044
    H     3.31713   4.34872   6.22843
"""
cell.a = np.diag([a_bohr, a_bohr, a_bohr])
cell.unit = "bohr"
# All-electron H -- no ECP. cc-pV5Z (no aug-, see module docstring).
cell.basis = "cc-pv5z"
cell.exp_to_discard = 0.1
# precision controls (i) FFT ke_cutoff and (ii) the rcut used for the
# real-space lattice sum of overlap / kinetic / nuc-attraction
# integrals. 1e-5 is plenty for a sanity-level QE/pyscf agreement.
cell.precision = 1.0e-5
cell.verbose = 4
cell.build()

mf = dft.RKS(cell)
mf.xc = "lda,pz"
# MultiGrid: evaluates the XC/Coulomb on a hierarchy of FFT meshes.
# Pure DFT only (no HF exchange). Faster than plain FFTDF for LDA.
# pyscf >= 2.9 replaced ``multigrid.MultiGridFFTDF`` (assigned to
# ``mf.with_df``) with ``multigrid.MultiGridNumInt`` (assigned to
# ``mf._numint``); 2.13 ships only the latter.
mf._numint = multigrid.MultiGridNumInt(cell)
mf.conv_tol = 1.0e-10
mf.max_cycle = 300
e_dft = mf.kernel()

print()
print(f"PySCF-PBC RKS(LDA-PZ) total energy : {e_dft:.10f} Ha = {e_dft * 2.0:.10f} Ry")

# Dump cell + SCF state to a TREXIO file for downstream jQMC. pyscf-
# forge's trexio writer detects the PBC mean-field object and stores
# the lattice + k-point + MO coefficients in PBC-aware fields.
trexio_path = "h32.h5"
trexio.to_trexio(mf, trexio_path, backend="h5")
print(f"TREXIO file written: {trexio_path}")
