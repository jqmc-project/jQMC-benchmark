import numpy as np
from pyscf.pbc import gto, scf
from pyscf.tools import trexio

filename = "ice_ccecp_ccpvdz_cart.h5"

# Basis: the reduced cGTO set of jQMC examples/jqmc-example06/01DFT/run_pyscf.py (labelled "ccECP cc-pVDZ" there)
# (https://github.com/jqmc-project/jQMC/blob/main/examples/jqmc-example06/01DFT/run_pyscf.py). It has fewer primitives than pyscf's built-in
# "ccecp-ccpvdz" (no very tight or very diffuse ones), which keeps the periodic SCF cheap; any basis serves
# here as long as pyscf and jQMC use the same one. The ECP is pyscf's built-in "ccecp".
basis_H = gto.basis.parse(
    """
H  S
    9.569723    2.630910e-02
    1.669254    1.560329e-01
    0.405502    4.888739e-01
H  S
    0.116087    1.000000e+00
H  P
    0.666515    1.000000e+00
"""
)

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

# ice Ih primitive cell, 4 H2O, proton-ordered (fractional coords from ice.POSCAR)
lattice = np.array([
    [3.839046, 2.216474, 0.000000],
    [-3.839047, 2.216474, 0.000000],
    [0.000000, 0.000000, 7.234567],
])
frac_atoms = [
    ("H", [0.544654, 0.090604, 0.016551]),
    ("H", [0.543538, 0.452633, 0.016125]),
    ("H", [0.094697, 0.545088, 0.981455]),
    ("H", [0.668198, 0.334083, 0.301320]),
    ("H", [0.334091, 0.665864, 0.801295]),
    ("H", [0.090862, 0.547297, 0.516122]),
    ("H", [0.453061, 0.549379, 0.516903]),
    ("H", [0.548617, 0.094916, 0.481821]),
    ("O", [0.662669, 0.331321, 0.061616]),
    ("O", [0.331314, 0.668602, 0.561601]),
    ("O", [0.335660, 0.664316, 0.936746]),
    ("O", [0.671322, 0.335643, 0.436771]),
]

cell = gto.Cell()
cell.a = lattice.tolist()
cell.atom = [(el, tuple(np.dot(f, lattice))) for el, f in frac_atoms]
cell.unit = "Angstrom"
cell.basis = {"H": basis_H, "O": basis_O}
cell.ecp = "ccecp"
cell.charge = 0
cell.spin = 0
cell.verbose = 5
cell.output = "ice.out"
cell.cart = True
cell.build()

# General twist: k = (0.25, 0.25, 0.25) in scaled (crystal) coordinates -> complex MOs
kpt_abs = cell.get_abs_kpts(scaled_kpts=[[0.25, 0.25, 0.25]])[0]

mf = scf.RHF(cell, kpt=kpt_abs).density_fit()  # GDF: avoids the huge FFT-grid in-core AO ERI
mf.max_cycle = 200
mf.kernel()

trexio.to_trexio(mf, filename)
