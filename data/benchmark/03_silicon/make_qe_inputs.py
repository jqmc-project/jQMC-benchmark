#!/usr/bin/env python
"""Write the QE inputs (<NN_SiN>/qe/pw.in) of the silicon benchmark.

Diamond silicon, a = 5.381 Angstrom (as validation checks 04, 05, 09), ccECP, LDA (PZ), 100 Ry, one general
(Baldereschi-type) k-point per cell, nosym + noinv so QE keeps that single point. Each cell is built directly
(no tiling of a smaller cell):

    01_Si2    fcc primitive cell        k = fcc Baldereschi point (2pi/a)(0.6223, 0.2953, 0) in crystal coordinates
    02_Si8    1x1x1 conventional cubic  k = (1/4, 1/4, 1/4) crystal (simple-cubic Baldereschi point)
    03_Si16   2x1x1 conventional        k = (1/4, 1/4, 1/4) crystal (tetragonal cell: Baldereschi-type approximant)
    04_Si32   2x2x1 conventional        k = (1/4, 1/4, 1/4) crystal (tetragonal cell: Baldereschi-type approximant)
    05_Si64   2x2x2 conventional        k = (1/4, 1/4, 1/4) crystal (simple-cubic Baldereschi point)

Usage: python make_qe_inputs.py   (then run_qe.sh)
"""

import itertools
import os
import shutil

A = 5.381  # Angstrom
CONV_BASIS = [(0.0, 0.0, 0.0), (0.5, 0.5, 0.0), (0.5, 0.0, 0.5), (0.0, 0.5, 0.5),
              (0.25, 0.25, 0.25), (0.75, 0.75, 0.25), (0.75, 0.25, 0.75), (0.25, 0.75, 0.75)]
K_FCC_BALDERESCHI = (0.14765, 0.31115, 0.45880)  # (2pi/a)(0.6223, 0.2953, 0) . a_i / 2pi, a_i = a/2 (0,1,1), (1,0,1), (1,1,0)
K_SC = (0.25, 0.25, 0.25)
EXTRA_BANDS = 4  # unoccupied headroom for the pGTO / pGTO+PW projection

SYSTEMS = {
    "01_Si2": "fcc",
    "02_Si8": (1, 1, 1),
    "03_Si16": (2, 1, 1),
    "04_Si32": (2, 2, 1),
    "05_Si64": (2, 2, 2),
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
    ! keep the single general k-point as given (no symmetry or time-reversal folding)
    nosym         = .true.
    noinv         = .true.
/
&ELECTRONS
    conv_thr         = 1.0d-9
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
1
    {k[0]:.5f}  {k[1]:.5f}  {k[2]:.5f}  1.0
"""


def fmt_rows(rows):
    return "\n".join("    " + "  ".join(f"{x:11.6f}" for x in r) for r in rows) + "\n"


def build(kind):
    if kind == "fcc":
        h = A / 2
        cell = [(0.0, h, h), (h, 0.0, h), (h, h, 0.0)]
        atoms = [(0.0, 0.0, 0.0), (0.25, 0.25, 0.25)]
        return cell, atoms, K_FCC_BALDERESCHI, "fcc primitive cell, a = 5.381 Angstrom"
    n = kind
    cell = [(A * n[0], 0.0, 0.0), (0.0, A * n[1], 0.0), (0.0, 0.0, A * n[2])]
    atoms = []
    for i, j, k in itertools.product(range(n[0]), range(n[1]), range(n[2])):
        for b in CONV_BASIS:
            atoms.append(((b[0] + i) / n[0], (b[1] + j) / n[1], (b[2] + k) / n[2]))
    return cell, atoms, K_SC, f"{n[0]}x{n[1]}x{n[2]} conventional cubic cells, a = 5.381 Angstrom"


here = os.path.dirname(os.path.abspath(__file__))
for name, kind in SYSTEMS.items():
    cell, atoms, k, comment = build(kind)
    nat = len(atoms)
    nocc = 2 * nat
    d = os.path.join(here, name, "qe")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "pw.in"), "w") as f:
        f.write(TEMPLATE.format(comment=comment, nat=nat, nocc=nocc, extra=EXTRA_BANDS, nbnd=nocc + EXTRA_BANDS,
                                cell=fmt_rows(cell), k=k,
                                atoms="\n".join(f"    Si  {a[0]:.6f}  {a[1]:.6f}  {a[2]:.6f}" for a in atoms) + "\n"))
    shutil.copy(os.path.join(here, "Si.ccECP.upf"), os.path.join(d, "Si.ccECP.upf"))
    print(f"{name}: nat = {nat}, nbnd = {nocc + EXTRA_BANDS}, k = {k}")
