from pyscf import gto, scf
from pyscf.tools import trexio

filename = 'trexio.h5'

mol = gto.Mole()
mol.verbose  = 5
mol.atom     = '''
        O     1.4282580   -0.4003671    1.4106584 
        H     0.4962869   -0.7311723    1.5266043 
        H     1.9346614   -0.7027163    2.1682760 
        O     0.7372918    1.9893172   -0.0695132 
        H     1.0637087    1.4457976    0.6652451 
        H     1.0989464    1.5385980   -0.8448107 
        O     1.6255509   -0.5260892   -1.3633321 
        H     2.3546166   -0.9528444   -1.8202670 
        H     1.7656466   -0.6667515   -0.4068662 
        O    -1.9174627    1.2454847   -0.0758847 
        H    -1.0195282    1.6453398   -0.0861304 
        H    -2.5435506    1.9684754   -0.1615432 
        O    -1.2037871   -1.3111993   -1.3774110 
        H    -0.2717808   -1.1292498   -1.5755794 
        H    -1.6090141   -0.4363975   -1.2823355 
        O    -1.1315777   -1.1588986    1.4243135 
        H    -1.1917048   -1.4941891    0.5062038 
        H    -1.6165614   -0.3231376    1.3623725 
               '''
mol.basis    = 'ccecp-ccpvtz'
mol.unit     = 'A'
mol.ecp      = 'ccecp'
mol.charge   = 0
mol.spin     = 0
mol.symmetry = False
mol.cart = False
mol.output   = 'water_cluster_6.out'
mol.build()

mf = scf.KS(mol).density_fit()
mf.max_cycle=200
mf.xc = 'LDA_X,LDA_C_PZ'
mf_scf = mf.kernel()

trexio.to_trexio(mf, filename)
