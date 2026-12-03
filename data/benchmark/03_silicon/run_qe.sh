#!/bin/bash
# QE trial wave functions of the silicon benchmark (one general k-point per cell, LDA, 100 Ry).
# The QE .save directories are not stored in the repository; run this after make_qe_inputs.py.
# Usage: run_qe.sh <pw.x> <nprocs> [case ...]      (default: all cases)
set -e
PW=$1; NP=$2; shift 2
HERE=$(cd "$(dirname "$0")" && pwd)
[ $# -gt 0 ] || set -- 01_Si2 02_Si8 03_Si16 04_Si32 05_Si64
for d in "$@"; do
    cd "$HERE/$d/qe"
    mpirun -np "$NP" "$PW" -nk 1 -inp pw.in > pw.out
    echo "$d: $(grep -m1 '^!' pw.out)"
done
