from pyscf import gto, scf
from pyscf.tools import trexio

filename = 'trexio.h5'

mol = gto.Mole()
mol.verbose  = 5
mol.atom     = '''
        O    -1.4564924    1.2872093   -0.0073689 
        H    -0.4929670    1.4796927   -0.0098606 
        H    -1.8194199    1.7493731    0.7521436 
        O    -1.2872093   -1.4564924    0.0073689 
        H    -1.4796927   -0.4929670    0.0098606 
        H    -1.7493731   -1.8194199   -0.7521436 
        O     1.4564924   -1.2872093   -0.0073689 
        H     0.4929670   -1.4796927   -0.0098606 
        H     1.8194199   -1.7493731    0.7521436 
        O     1.2872093    1.4564924    0.0073689 
        H     1.4796927    0.4929670    0.0098606 
        H     1.7493731    1.8194199   -0.7521436 
               '''
mol.basis    = 'ccecp-ccpvtz'
mol.unit     = 'A'
mol.ecp      = 'ccecp'
mol.charge   = 0
mol.spin     = 0
mol.symmetry = False
mol.cart = False
mol.output   = 'water_cluster_4.out'
mol.build()

mf = scf.KS(mol).density_fit()
mf.max_cycle=200
mf.xc = 'LDA_X,LDA_C_PZ'
mf_scf = mf.kernel()

trexio.to_trexio(mf, filename)
