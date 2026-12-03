from pyscf import dft, gto
from pyscf.tools import trexio

R = 1.228  # Angstrom, C at -R/2 and O at +R/2 on z
mol = gto.Mole()
mol.verbose = 5
mol.atom = f"""
C    0.000000000   0.000000000  {-R / 2}
O    0.000000000   0.000000000  {+R / 2}
"""
mol.basis = "ccecp-ccpvtz"
mol.unit = "A"
mol.ecp = "ccecp"
mol.charge = 0
mol.spin = 0
mol.symmetry = False
mol.cart = False
mol.output = "CO.out"
mol.build()

mf = dft.RKS(mol)
mf.max_cycle = 200
mf.xc = "LDA_X,LDA_C_PZ"
mf.kernel()

trexio.to_trexio(mf, "CO_ccecp_ccpvtz_sphe.h5")
