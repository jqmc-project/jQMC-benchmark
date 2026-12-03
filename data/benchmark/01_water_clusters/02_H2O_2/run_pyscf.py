from pyscf import gto, scf
from pyscf.tools import trexio

filename = 'trexio.h5'

mol = gto.Mole()
mol.verbose  = 5
mol.atom     = '''
                O   -0.702196054  -0.056060256   0.009942262
                H   -1.022193224   0.846775782  -0.011488714
                H    0.257521062   0.042121496   0.005218999
                O    2.220871067   0.026716792   0.000620476
                H    2.597492682  -0.411663274   0.766744858
                H    2.593135384  -0.449496183  -0.744782026
               '''
mol.basis    = 'ccecp-ccpvtz'
mol.unit     = 'A'
mol.ecp      = 'ccecp'
mol.charge   = 0
mol.spin     = 0
mol.symmetry = False
mol.cart = False
mol.output   = 'water_water.out'
mol.build()

mf = scf.KS(mol).density_fit()
mf.max_cycle=200
mf.xc = 'LDA_X,LDA_C_PZ'
mf_scf = mf.kernel()

trexio.to_trexio(mf, filename)
