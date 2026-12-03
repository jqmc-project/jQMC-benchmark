#!/usr/bin/env python3
"""Run the DFT step of a check or benchmark in place: plain pyscf / pw.x, no AiiDA.

    python scripts/run_dft.py DIR [DIR ...]

In each DIR:
    run_pyscf.py   python run_pyscf.py (writes the TREXIO file and the log named in the script)
    *.in           pw.x of scf.in then nscf.in when present, else of the one QE input: <input> -> <stem>.out.
                   The command is $PW_COMMAND (default "pw.x"), e.g. PW_COMMAND="mpirun -np 16 pw.x".
The outputs stay local (git-ignored) and are remade by this script: the logs (*.out, whose energies the collectors
read as references), the pyscf TREXIO file, read by the drivers in place, and the QE save directory (<prefix>.save),
which the drivers convert with jqmc-tool qe in place.
"""
import glob
import os
import shlex
import subprocess
import sys


def qe_inputs(d):
    names = [os.path.basename(f) for f in glob.glob(os.path.join(d, "*.in"))]
    if "scf.in" in names:
        return ["scf.in"] + (["nscf.in"] if "nscf.in" in names else [])
    if len(names) != 1:
        sys.exit(f"{d}: give one QE input or scf.in (+ nscf.in), found {names}")
    return names


def run(d):
    if os.path.isfile(os.path.join(d, "run_pyscf.py")):
        subprocess.run([sys.executable, "run_pyscf.py"], cwd=d, check=True)
    else:
        pw = shlex.split(os.environ.get("PW_COMMAND", "pw.x"))
        for name in qe_inputs(d):
            with open(os.path.join(d, name[:-3] + ".out"), "w") as out:
                subprocess.run([*pw, "-in", name], cwd=d, stdout=out, stderr=subprocess.STDOUT, check=True)
    print(f"done {d}", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for d in sys.argv[1:]:
        run(os.path.abspath(d))
