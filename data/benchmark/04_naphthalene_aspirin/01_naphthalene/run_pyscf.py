"""Trial orbitals of the VMC-optimizer benchmark: naphthalene (C10H8), rMD17 frame 0, pyscf LDA.

ccECP pseudopotentials, ccecp-ccpvdz basis (Cartesian GTOs), restricted LDA (Slater + PZ81), neutral singlet.
Geometry: structure.xyz (Angstrom), frame 0 of rmd17_naphthalene.npz (revised MD17, CC0).
Writes the TREXIO file `naphthalene_ccecp_ccpvdz_cart.h5` (and the log `naphthalene.out`).
"""

from pyscf import dft, gto
from pyscf.tools import trexio

mol = gto.Mole()
mol.atom = "structure.xyz"
mol.unit = "Angstrom"
mol.basis = "ccecp-ccpvdz"
mol.ecp = "ccecp"
mol.charge = 0
mol.spin = 0
mol.cart = True
mol.verbose = 4
mol.output = "naphthalene.out"
mol.build()

mf = dft.RKS(mol)
mf.xc = "LDA_X,LDA_C_PZ"
mf.conv_tol = 1e-10
mf.max_cycle = 200
mf.kernel()

trexio.to_trexio(mf, "naphthalene_ccecp_ccpvdz_cart.h5")
