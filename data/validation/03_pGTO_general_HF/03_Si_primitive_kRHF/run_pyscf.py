from pyscf.pbc import gto, scf
from pyscf.tools import trexio

filename = "Si_primitive_ccecp_ccpvdz_cart.h5"

# Basis: the reduced cGTO set of jQMC tests/trexio_example_files/run_pyscf_Si_pbc_gamma.py
# (https://github.com/jqmc-project/jQMC/blob/main/tests/trexio_example_files/run_pyscf_Si_pbc_gamma.py). It has fewer primitives than pyscf's built-in
# "ccecp-ccpvdz" (no very tight or very diffuse ones), which keeps the periodic SCF cheap; any basis serves
# here as long as pyscf and jQMC use the same one. The ECP is pyscf's built-in "ccecp".
basis_Si = gto.basis.parse(
    """
Si  S
    2.741335    4.650395e-02
    1.405628   -3.054975e-01
    0.273354    4.969654e-01
    0.123202    5.315380e-01
Si  S
    0.055965    1.000000e+00
Si  P
    1.616545   -3.536164e-02
    0.382436    3.057198e-01
    0.147904    5.467983e-01
Si  P
    0.055817    1.000000e+00
Si  D
    0.281125    1.000000e+00
"""
)

# Si primitive fcc cell (diamond structure, 2 atoms)
a = 5.43  # Angstrom
cell = gto.Cell()
cell.a = [
    [0.0, a / 2, a / 2],
    [a / 2, 0.0, a / 2],
    [a / 2, a / 2, 0.0],
]
cell.atom = [
    ["Si", (0.0, 0.0, 0.0)],
    ["Si", (a / 4, a / 4, a / 4)],
]
cell.unit = "Angstrom"
cell.basis = {"Si": basis_Si}
cell.ecp = "ccecp"
cell.charge = 0
cell.spin = 0
cell.verbose = 5
cell.output = "Si.out"
cell.cart = True
cell.build()

# General twist: k = (0.25, 0.25, 0.25) in scaled (crystal) coordinates -> complex MOs
kpt_abs = cell.get_abs_kpts(scaled_kpts=[[0.25, 0.25, 0.25]])[0]

mf = scf.RHF(cell, kpt=kpt_abs)
mf.max_cycle = 200
mf.kernel()

trexio.to_trexio(mf, filename)
