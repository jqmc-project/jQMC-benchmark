#!/usr/bin/env python
"""Write the QE inputs (00_qe/<case>/pw.in) of check 09: tiled and direct silicon 16-atom supercells.

Diamond silicon, a = 5.381 Angstrom (as checks 04, 05, 09), ccECP, LDA (PZ), 100 Ry, nosym + noinv. The 16-atom cell
is the 2x1x1 tiling of the 8-atom conventional cubic cell, at two supercell twists t (crystal coordinates of the
16-atom cell):

    tiled_gamma   8-atom cell, scf on the k coset of t = 0:    (0, 0, 0), (1/2, 0, 0)
    tiled_t025    8-atom cell, scf on the k coset of t = 1/4:  (1/8, 1/4, 1/4), (5/8, 1/4, 1/4)
    direct_gamma  16-atom cell, scf at k = (0, 0, 0)
    direct_t025   16-atom cell, scf at k = (1/4, 1/4, 1/4)

Each tiled scf samples exactly the k points that fold onto the supercell twist, so its density and occupied space
are those of the direct scf (a 2x2x2 mesh would not be: it is the coset of the 64-atom cell).

Usage: python make_qe_inputs.py   (then scripts/run_dft.py on each 00_qe/<build>_<t>, then run_validation.py)
"""

import os
import shutil

A = 5.381  # Angstrom
CONV_BASIS = [(0.0, 0.0, 0.0), (0.5, 0.5, 0.0), (0.5, 0.0, 0.5), (0.0, 0.5, 0.5),
              (0.25, 0.25, 0.25), (0.75, 0.75, 0.25), (0.75, 0.25, 0.75), (0.25, 0.75, 0.75)]
EXTRA_BANDS = 4

# case: (cells along x, k points in crystal coordinates of that cell, comment)
CASES = {
    "tiled_gamma": (1, [(0.0, 0.0, 0.0), (0.5, 0.0, 0.0)],
                    "8-atom cell, k coset of the 2x1x1 supercell twist t = (0, 0, 0)"),
    "tiled_t025": (1, [(0.125, 0.25, 0.25), (0.625, 0.25, 0.25)],
                   "8-atom cell, k coset of the 2x1x1 supercell twist t = (1/4, 1/4, 1/4)"),
    "direct_gamma": (2, [(0.0, 0.0, 0.0)], "16-atom 2x1x1 cell, k = (0, 0, 0)"),
    "direct_t025": (2, [(0.25, 0.25, 0.25)], "16-atom 2x1x1 cell, k = (1/4, 1/4, 1/4)"),
}

TEMPLATE = """&CONTROL
    calculation   = 'scf'
    prefix        = 'silicon'
    outdir        = './'
    pseudo_dir    = './'
    verbosity     = 'high'
    disk_io       = 'medium'
/
&SYSTEM
    ! {comment}
    ibrav         = 0
    nat           = {nat}
    ntyp          = 1
    ! ccECP valence: Si = 4 -> {nocc} occupied bands (nspin = 1), plus {extra} empty bands.
    nbnd          = {nbnd}
    ecutwfc       = 100.0
    ecutrho       = 400.0
    occupations   = 'fixed'
    nspin         = 1
    input_dft     = 'pz'
    ! keep the k points as given (no symmetry or time-reversal folding)
    nosym         = .true.
    noinv         = .true.
/
&ELECTRONS
    conv_thr         = 1.0d-10
    mixing_beta      = 0.5
    electron_maxstep = 200
/
ATOMIC_SPECIES
    Si  28.085  Si.ccECP.upf

CELL_PARAMETERS {{angstrom}}
{cell}
ATOMIC_POSITIONS {{crystal}}
{atoms}
K_POINTS {{crystal}}
{nk}
{kpoints}"""


def fmt_rows(rows):
    return "\n".join("    " + "  ".join(f"{x:11.6f}" for x in r) for r in rows) + "\n"


here = os.path.dirname(os.path.abspath(__file__))
for case, (nx, kpoints, comment) in CASES.items():
    cell = [(A * nx, 0.0, 0.0), (0.0, A, 0.0), (0.0, 0.0, A)]
    atoms = [((t + x) / nx, y, z) for t in range(nx) for (x, y, z) in CONV_BASIS]
    nat = len(atoms)
    nocc = 2 * nat  # 4 valence electrons per Si, spin-restricted
    text = TEMPLATE.format(
        comment=comment, nat=nat, nocc=nocc, extra=EXTRA_BANDS, nbnd=nocc + EXTRA_BANDS, cell=fmt_rows(cell),
        atoms="\n".join(f"    Si  {x:.6f}  {y:.6f}  {z:.6f}" for x, y, z in atoms) + "\n", nk=len(kpoints),
        kpoints="".join(f"    {k[0]:.6f}  {k[1]:.6f}  {k[2]:.6f}  1.0\n" for k in kpoints))
    d = os.path.join(here, "00_qe", case)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "pw.in"), "w") as f:
        f.write(text)
    shutil.copy(os.path.join(here, "Si.ccECP.upf"), d)
    print(f"{case}: nat={nat}, nk={len(kpoints)}")
