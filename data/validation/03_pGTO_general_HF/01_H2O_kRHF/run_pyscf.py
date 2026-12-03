from pyscf.pbc import gto, scf
from pyscf.tools import trexio

filename = "H2O_ccecp_ccpvtz_cart.h5"

# Single H2O molecule in a ~10 Bohr cubic box (vacuum-limit test for the
# PBC non-local ECP projection). Molecule centered at (5,5,5) Bohr so that
# every atom sits ~3.5 Bohr away from each cell wall.
a = 10.0  # Bohr

# H2O geometry: r(O-H) = 0.9572 A, angle(H-O-H) = 104.52 deg, in Bohr.
# dx = r*sin(theta/2), dz = r*cos(theta/2)
cell = gto.Cell()
cell.a = [
    [a, 0.0, 0.0],
    [0.0, a, 0.0],
    [0.0, 0.0, a],
]
cell.atom = [
    ["O", (5.00000, 5.00000, 5.00000)],
    ["H", (6.43089, 5.00000, 6.10672)],
    ["H", (3.56911, 5.00000, 6.10672)],
]
cell.unit = "Bohr"
cell.basis = "ccecp-ccpvtz"
cell.ecp = "ccecp"
cell.charge = 0
cell.spin = 0
cell.verbose = 5
cell.output = "H2O.out"
cell.cart = True
cell.build()

# General twist: k = (0.25, 0.25, 0.25) in scaled (crystal) coordinates -> complex MOs
kpt_abs = cell.get_abs_kpts(scaled_kpts=[[0.25, 0.25, 0.25]])[0]

mf = scf.RHF(cell, kpt=kpt_abs).density_fit()  # GDF: ccecp-ccpvtz forces mesh~[235]^3, so the
mf.max_cycle = 200                              # default FFTDF in-core AO ERI is intractable here.
mf.kernel()

trexio.to_trexio(mf, filename)
