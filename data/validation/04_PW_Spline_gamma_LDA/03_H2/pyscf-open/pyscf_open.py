"""PySCF (open BC, molecular) LDA(PZ) cross-check for the isolated single-H2 geometry.

Same atoms as ``pyscf_pbc.py`` and ``qe-pbc/h_scf.in`` (one H2, bond
1.4 Bohr along z), but with NO periodic boundary conditions -- a plain
molecular RKS. Because the periodic companion already uses a 10 Bohr
box (~8.6 Bohr to the nearest image, H2 dipole zero by symmetry so the
leading image term is quadrupole-quadrupole ~ O(1/L^5)), the open-BC
molecule and the pyscf-PBC cell should already agree to well within
the basis-set residual.

So this open-BC molecular RKS should agree with both pyscf-PBC and
QE-PBC at the same geometry to within (i) PW (QE) vs Gaussian (pyscf)
basis-incompleteness difference -- the residual that NEITHER code can
remove since the all-electron 1/r cusp is not exactly representable
in either PW or contracted Gaussian, and (ii) any pyscf-PBC FFT mesh
truncation, both at the few-mHa level for these settings.

Use it as a diagnostic: if pyscf_open agrees with pyscf_pbc, PBC
artefacts in the pyscf side are negligible; if pyscf_open agrees
with QE, the QE/pyscf disagreement (if any) is NOT a PBC issue but
a basis-set / cutoff issue.

    python pyscf_open.py
"""

from pyscf import dft, gto
from pyscf.tools import trexio


mol = gto.Mole()
# Same Cartesian Bohr positions as ``pyscf_pbc.py`` (H2 at the cubic
# cell centre) -- the absolute offset does not matter for the molecular
# energy (translation invariance), but keeping the PBC coordinates
# verbatim makes the side-by-side comparison obvious.
mol.atom = """
    H   5.00000   5.00000   4.30000
    H   5.00000   5.00000   5.70000
"""
mol.unit = "bohr"
# Match the PBC script so the comparison is basis-for-basis identical.
# pyscf_pbc.py uses cc-pV5Z (no aug-): in PBC the diffuse aug-
# functions are nearly linearly dependent across periodic images and
# inflate the FFT ke_cutoff, so the periodic side omits them. The open
# side must omit them too, otherwise an "open vs pbc" gap would mix a
# genuine PBC artefact with a basis-set difference.
mol.basis = "cc-pv5z"
mol.verbose = 4
mol.build()

mf = dft.RKS(mol)
mf.xc = "lda,pz"
mf.conv_tol = 1.0e-10
mf.max_cycle = 200
e_dft = mf.kernel()

print()
print(f"PySCF open RKS(LDA-PZ) total energy : {e_dft:.10f} Ha = {e_dft * 2.0:.10f} Ry")

# Dump cell + SCF state to a TREXIO file for downstream jQMC. pyscf-forge's
# trexio writer detects the PBC mean-field object and stores the lattice +
# k-point + MO coefficients in PBC-aware fields.
trexio_path = "H2.h5"
trexio.to_trexio(mf, trexio_path, backend="h5")
print(f"TREXIO file written: {trexio_path}")