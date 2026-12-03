from pyscf.pbc import gto, scf
from pyscf.tools import trexio

filename = "Oxygen_ccecp_ccpvdz_cart.h5"

# Basis: the reduced cGTO set of jQMC examples/jqmc-example06/01DFT/run_pyscf.py (labelled "ccECP cc-pVDZ" there)
# (https://github.com/jqmc-project/jQMC/blob/main/examples/jqmc-example06/01DFT/run_pyscf.py). It has fewer primitives than pyscf's built-in
# "ccecp-ccpvdz" (no very tight or very diffuse ones), which keeps the periodic SCF cheap; any basis serves
# here as long as pyscf and jQMC use the same one. The ECP is pyscf's built-in "ccecp".
basis_O = gto.basis.parse(
    """
O  S
   19.617729    1.415845e-02
    7.154197   -1.740638e-01
    1.137108    3.984802e-01
    0.456668    5.352995e-01
    0.182222    1.954256e-01
O  S
    0.206853    1.000000e+00
O  P
   14.664866    3.867801e-02
    4.563435    1.586589e-01
    1.549011    3.591587e-01
    0.531230    4.522952e-01
    0.173419    2.457321e-01
O  P
    0.274779    1.000000e+00
O  D
    1.206147    1.000000e+00
"""
)

cell = gto.Cell()
cell.a = [
    [5.40300000, 0.00000000, 0.00000000],
    [0.00000000, 3.42900000, 0.00000000],
    [-3.43801471, 0.00000000, 3.74799291],
]
cell.atom = [
    ["O", (-0.04514925, 0.00000000, 0.57344292)],
    ["O", (2.01013454, 0.00000000, 3.17454999)],
    ["O", (2.65635075, 1.71450000, 0.57344292)],
    ["O", (-0.69136546, 1.71450000, 3.17454999)],
]
cell.unit = "Angstrom"
cell.basis = {"O": basis_O}
cell.ecp = "ccecp"
cell.charge = 0
cell.spin = 4
cell.verbose = 5
cell.output = "Oxygen.out"
cell.cart = True
cell.build()

# General twist: k = (0.25, 0.25, 0.25) in scaled (crystal) coordinates -> complex MOs
kpt_abs = cell.get_abs_kpts(scaled_kpts=[[0.25, 0.25, 0.25]])[0]

mf = scf.UHF(cell, kpt=kpt_abs).density_fit()  # GDF: avoids the huge FFT-grid in-core AO ERI
mf.max_cycle = 200
mf.kernel()

trexio.to_trexio(mf, filename)
