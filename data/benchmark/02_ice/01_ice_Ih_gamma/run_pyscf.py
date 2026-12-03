"""Trial wave function of the ice benchmark: ice Ih primitive cell (4 H2O), Gamma point, pyscf LDA.

ccECP pseudopotentials, ccecp-ccpvtz basis (spherical GTOs), LDA (Slater + PZ81), Gaussian density fitting.
Writes the TREXIO file `ice_ccecp_ccpvtz_sphe.h5` read by run_prepare_pipeline.py.
"""

import numpy as np
from pyscf.pbc import dft, gto
from pyscf.tools import trexio

filename = "ice_ccecp_ccpvtz_sphe.h5"

# ice Ih primitive cell, 4 H2O, proton-ordered (ice.POSCAR, Angstrom)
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
cell.basis = "ccecp-ccpvtz"
cell.ecp = "ccecp"
cell.charge = 0
cell.spin = 0
cell.cart = False
cell.verbose = 5
cell.output = "ice.out"
cell.build()

mf = dft.RKS(cell).density_fit()  # Gamma point only
mf.xc = "LDA_X,LDA_C_PZ"
mf.max_cycle = 200
mf.kernel()

trexio.to_trexio(mf, filename)
