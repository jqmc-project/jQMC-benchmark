"""Suite definition shared by the collectors and the README generator.

Everything that appears as a row in the README tables is declared here, so the README can be
rendered even before any result exists.
"""

DEVICES = ("cpu", "gpu")

# ---------------------------------------------------------------- validation
VALIDATION = [
    {
        "key": "01_GTO_molecule_HF",
        "purpose": 'Without a Jastrow factor the trial wave function is exactly the Hartree–Fock Slater determinant, so its MCMC (VMC) energy must equal the pyscf HF energy the determinant was built from. Tested: molecular GTO basis sets (spherical sGTO and Cartesian pGTO), ECPs, and RHF / UHF / ROHF determinants.',
        "title": "01 GTO (molecule): pyscf HF vs jQMC MCMC (no Jastrow)",
        "kind": "mcmc_vs_pyscf",
        "ref_label": "pyscf HF",
        "variants": [("MCMC fp64", "02_mcmc_fp64"), ("MCMC mixed fp64/fp32", "01_mcmc_fp64_fp32")],
        "systems": [
            ("01_water_sGTO_RHF", "water_sGTOs_RHF"), ("02_water_pGTO_RHF", "water_pGTOs_RHF"),
            ("03_O2_sGTO_UHF", "O2_sGTOs_UHF"), ("04_O2_pGTO_UHF", "O2_pGTOs_UHF"),
            ("05_O2_sGTO_ROHF", "O2_sGTOs_ROHF"), ("06_O2_pGTO_ROHF", "O2_pGTOs_ROHF"),
            ("07_N_sGTO_UHF", "N_sGTOs_UHF"), ("08_N_pGTO_UHF", "N_pGTOs_UHF"),
            ("09_N_sGTO_ROHF", "N_sGTOs_ROHF"), ("10_N_pGTO_ROHF", "N_pGTOs_ROHF"),
            ("11_Ar_sGTO_RHF", "Ar_sGTOs_RHF"), ("12_Ar_pGTO_RHF", "Ar_pGTOs_RHF"),
        ],
    },
    {
        "key": "02_pGTO_gamma_HF",
        "purpose": 'The same test for crystals at the Γ point: the MCMC energy of the pyscf-pbc HF determinant (no Jastrow) must equal the pyscf-pbc HF energy. Tested: periodic GTOs, the Ewald sums and ECPs in a periodic cell.',
        "title": "02 pGTO (Γ point): pyscf-pbc HF vs jQMC MCMC (no Jastrow)",
        "kind": "mcmc_vs_pyscf",
        "ref_label": "pyscf HF",
        "variants": [("MCMC fp64", "02_mcmc_fp64"), ("MCMC mixed fp64/fp32", "01_mcmc_fp64_fp32")],
        "systems": [
            ("01_H2O_RHF", "H2O_cGTOs_RHF"), ("02_O2_solid_UHF", "Oxygen_cGTOs_UHF"),
            ("03_Si_primitive_RHF", "Si_primitive_cGTOs_RHF"), ("04_Si_conventional_RHF", "Si_conventional_cGTOs_RHF"),
            ("05_ice_RHF", "ice_cGTOs_RHF"),
        ],
    },
    {
        "key": "03_pGTO_general_HF",
        "purpose": 'The same test as 02 at a general k point (twisted boundary conditions, complex orbitals): the MCMC energy of the k-point HF determinant must equal the pyscf-pbc k-point HF energy. On this path the mixed mode has no fp32 zone in use (the Bloch-summed AOs of a general k point stay fp64, and there is no Jastrow factor), so a mixed row repeats its fp64 run with the same seed and shows the same energy: it checks that the mode runs, not fp32 accuracy (see 08).',
        "title": "03 pGTO (general k): pyscf-pbc HF vs jQMC MCMC (no Jastrow)",
        "kind": "mcmc_vs_pyscf",
        "ref_label": "pyscf HF",
        "variants": [("MCMC fp64", "02_mcmc_fp64"), ("MCMC mixed fp64/fp32", "01_mcmc_fp64_fp32")],
        "systems": [
            ("01_H2O_kRHF", "H2O_cGTOs_kRHF"), ("02_O2_solid_kUHF", "Oxygen_cGTOs_kUHF"),
            ("03_Si_primitive_kRHF", "Si_primitive_cGTOs_kRHF"), ("04_ice_kRHF", "ice_cGTOs_kRHF"),
        ],
    },
    {
        "key": "04_PW_Spline_gamma_LDA",
        "purpose": 'Quantum ESPRESSO plane-wave orbitals can be used in jQMC as they are (`qe-pw`, lossless) or converted to B-splines (`qe-bspline`) or to pGTO + plane waves (`qe-pgto_pw_auto`). With the same Jastrow factor the three represent the same wave function, so their MCMC energies must agree; `qe-pw` is the reference. Γ point.',
        "title": "04 QE PW → B-spline / pGTO+PW (Γ point, LDA): jQMC MCMC, reference = lossless `qe-pw` branch",
        "kind": "pw_branches",
        "ref_label": "qe-pw",
        # (row label, candidate source dirs in priority order)
        "branches": [("qe-pw", ["jqmc-qe-pw"]), ("qe-bspline", ["jqmc-qe-bspline"]),
                     ("qe-pgto_pw_auto", ["jqmc-qe-pgto_pw_auto"])],
        "systems": [("01_methane", "01methane"), ("02_silicon", "02silicon"), ("03_H2", "03H2"),
                    ("04_H32_molecular", "04H32_molecular"), ("05_H32_atomic", "05H32_atomic"), ("06_oxygen", "06oxygen")],
    },
    {
        "key": "05_PW_Spline_general_LDA",
        "purpose": 'The same test as 04 at a general k point, k = (¼,¼,¼) (complex Bloch orbitals).',
        "title": "05 QE PW → B-spline / pGTO+PW (general k, LDA): reference = lossless `qe-pw` branch",
        "kind": "pw_branches",
        "ref_label": "qe-pw",
        "branches": [("qe-pw", ["jqmc-qe-pw"]), ("qe-bspline", ["jqmc-qe-bspline"]),
                     ("qe-pgto_pw_auto", ["jqmc-qe-pgto_pw_auto"])],
        "systems": [("01_methane", "01methane"), ("02_silicon", "02silicon"), ("03_H2", "03hydrogen"), ("04_oxygen", "04oxygen")],
    },
    {
        "key": "06_LRDMC_jastrow_independence",
        "purpose": 'As the lattice spacing a → 0 the LRDMC energy tends to the fixed-node DMC energy, which depends only on the nodes of the trial wave function. A Jastrow factor is positive and does not move the nodes, so the a → 0 energies with and without a Jastrow must be equal; the Jastrow only lowers the variance and the finite-a error. The figure on the documentation site shows E against a² and the quadratic extrapolation to a = 0 for both.',
        "title": "06 LRDMC a→0 extrapolation: Jastrow vs no-Jastrow (fixed-node energy must agree)",
        "kind": "lrdmc_jastrow",
        "ref_label": "no-Jastrow a→0",
        # (row label, src system dir, no-Jastrow subdir, Jastrow subdir, variant label)
        "systems": [("01_water", "01water_mol", "01_lrdmc_nojas", "02_lrdmc_j2exp", "a→0 J2(exp) vs no-Jastrow"),
                    ("02_Si_primitive", "02Si_crystal", "01_lrdmc_nojas", "02_lrdmc_jdtn", "a→0 J_DTN(u,χ) vs no-Jastrow")],
    },
    {
        "key": "07_PES_force",
        "purpose": 'When all variational parameters (Jastrow and molecular-orbital coefficients) are optimized, the VMC energy is stationary with respect to them, and the VMC atomic forces equal the derivative of the potential energy surface, F = −dE/dR; with a fixed determinant the forces carry a self-consistency bias ([K. Nakano et al., Phys. Rev. B **109**, 205151 (2024)](https://doi.org/10.1103/PhysRevB.109.205151); [K. Nakano, S. Battaglia, and J. Hutter, J. Chem. Phys. **164**, 124113 (2026)](https://doi.org/10.1063/5.0311160)). CO is optimized (J2 + J3 + MO) at 11 bond lengths; the bond force is compared with −dE/dR from a quartic fit of the energies, and F_C + F_O = 0 (translational invariance) is checked at every bond length. The figure on the documentation site shows the PES and the two forces.',
        "title": "07 PES = force (CO, ccECP, ccecp-ccpvtz, LDA → J2 + J3 (small AO basis) opt → J2 + J3 + MO opt): VMC forces vs −dE/dR",
        "kind": "pes_force",
        "ref_label": "0 / −dE/dR (quartic fit, 11 R)",
        "ref_quantity": "F (Ha/bohr)",
        # (system, R dirs glob, MCMC subdir, (atom at -R/2, atom at +R/2))
        "systems": [("01_CO", "R_*", "04_mcmc", ("C", "O"))],
        "variants": [("F_C + F_O = 0 (11 R)", "sum"), ("F_bond = −dE/dR (11 R)", "pes")],
        "fit_degree": 4,
    },
    {
        "key": "08_comparison_mixed_and_full",
        "purpose": 'Mixed precision (fp64/fp32) must give the same energy as full fp64 precision: the same wave function is sampled in both modes with independent seeds. Water clusters, and silicon supercells at Γ and at the twist (¼,¼,¼).',
        "title": "08 mixed (fp64/fp32) vs full (fp64) precision MCMC, same wave function, different seeds",
        "kind": "pair",
        "ref_label": "MCMC full (fp64)",
        # (system, reference step, result step): water clusters (case 01), silicon supercells at Γ and t (case 02)
        "variant": "mixed vs full",
        "systems": [(s, "mcmc_fp64", "mcmc_mixed") for s in (
            "01_H2O_1", "02_H2O_2", "03_H2O_4", "04_H2O_6",
            "01_Si8", "02_Si16", "03_Si32", "04_Si64", "01_Si8_t025", "02_Si16_t025", "03_Si32_t025")],
    },
    {
        "key": "09_comparison_tiled_and_direct",
        "purpose": 'A supercell wave function can be built by tiling primitive-cell orbitals at the k points that fold onto the supercell twist. These orbitals span the same occupied space as the orbitals of the supercell computed directly at that twist, and a Slater determinant does not change under a unitary rotation of its occupied orbitals, so the tiled and the direct Si16 (2×1×1) wave functions must give the same MCMC energy. At Γ and at the twist (¼,¼,¼).',
        "title": "09 Si16 (B-spline): 8-atom orbitals tiled 2x1x1 vs the 16-atom cell computed directly, MCMC",
        "kind": "pair",
        "ref_label": "MCMC direct",
        "variant": "tiled vs direct",
        "systems": [("Si16_gamma", "mcmc_direct", "mcmc_tiled"), ("Si16_t025", "mcmc_direct", "mcmc_tiled")],
    },
]


def validation_rows(check):
    """Yield (system, variant) row keys in table order for one check."""
    if check["kind"] == "mcmc_vs_pyscf":
        for sysname, _ in check["systems"]:
            for vlabel, _ in check["variants"]:
                yield sysname, vlabel
    elif check["kind"] == "pw_branches":
        for sysname, _ in check["systems"]:
            for blabel, _ in check["branches"]:
                yield sysname, blabel
    elif check["kind"] == "lrdmc_jastrow":
        for row in check["systems"]:
            yield row[0], row[4]
    elif check["kind"] == "pes_force":
        for row in check["systems"]:
            for vlabel, _ in check["variants"]:
                yield row[0], vlabel
    elif check["kind"] == "pair":
        for row in check["systems"]:
            yield row[0], check["variant"]
    else:  # a kind registered by another suite (ROW_KINDS)
        yield from ROW_KINDS[check["kind"]](check)


# Row layouts of check kinds defined outside this file: kind -> function(check) yielding (system, variant).
ROW_KINDS = {}


# ---------------------------------------------------------------- benchmark
# Every case is run by data/benchmark/<case>/run_benchmark.py <machine> (scripts/bench_aiida.py: one aiida-jqmc work
# chain per (system, orb, precision, nw, kind), in the AiiDA group jqmc-bench/benchmark/<case>/<ID>/run<N>/<machine>;
# LRDMC_TAU = GFMC_t runs first and sets the MCMC / GFMC_n steps per measurement).
BENCH_KINDS = [("mcmc", "MCMC"), ("lrdmc_bra", "GFMC_n (LRDMC, a = 0.30, tmove)"), ("lrdmc_tau", "GFMC_t (LRDMC, a = 0.30, τ = 0.10, tmove)"),
               # derivative benchmarks: same walkers and decorrelation steps as MCMC, fixed steps
               ("mcmc_force", "MCMC + atomic forces (dE/dR)"),
               ("vmc_dlnpsi", "VMC, one SR step of the Jastrow parameters (d ln Ψ/dc)"),
               ("vmc_deloc", "VMC, one SR + LM step of the Jastrow parameters (d ln Ψ/dc and dE_L/dc)"),
               ("mcmc_stress", "MCMC + stress tensor and pressure (dE/dε)"),
               ("lrdmc_tau_force", "GFMC_t + atomic forces (dE/dR)"),
               ("lrdmc_bra_force", "GFMC_n + atomic forces (dE/dR)"),
               ("lrdmc_tau_stress", "GFMC_t + stress tensor and pressure (dE/dε)"),
               ("lrdmc_bra_stress", "GFMC_n + stress tensor and pressure (dE/dε)"),
               # optimizer benchmarks (case 04 only): one VMC optimization step, fixed total sample count
               ("vmc_sr", "VMC optimizer, one SR step (stochastic reconfiguration, CG)"),
               ("vmc_lm", "VMC optimizer, one linear-method step (LM subspace 20)"),
               ("vmc_lm_full", "VMC optimizer, one linear-method step (full LM)")]
BENCH_PBC_ONLY = {"mcmc_stress", "lrdmc_tau_stress", "lrdmc_bra_stress"}  # run only for cases with "periodic": True
BENCH_VMC_OPT = {"vmc_sr", "vmc_lm", "vmc_lm_full"}  # only in cases that list them in "kinds"
# per-optimization-step timers of jQMC's VMC summary ("Time for <label> = x sec|msec"), kept as ms; the headline
# opt_ms is gF + optimizer + parameter update (sampling and E are recorded, not counted)
BENCH_OPT_TIMERS = {"sampling": "sampling", "E": "computing E", "gF": r"computing generalized forces \(gF\)",
                    "optimizer": r"optimizer \([^)]*\)", "param_update": "parameter update", "barrier": "MPI barrier",
                    "misc": r"misc\. \(others\)"}
OPT_HEADLINE = ("gF", "optimizer", "param_update")


def case_kinds(case):
    """The benchmark kinds of a case: its "kinds" list, else every standard kind (stress only for periodic cases)."""
    if "kinds" in case:
        return [(k, n) for k, n in BENCH_KINDS if k in case["kinds"]]
    return [(k, n) for k, n in BENCH_KINDS
            if k not in BENCH_VMC_OPT and (case["periodic"] or k not in BENCH_PBC_ONLY)]
# per-step timing lines of the jQMC MCMC / GFMC summaries ("Time for <label> = x msec"), kept per run in the
# benchmark JSON (ms per step or per branching). On the CPU Rust chunk / native GFMC routes the derivative parts
# run inside the Rust call and are counted in "update" / "projection"; compare totals there.
BENCH_TIMERS = {"update": "MCMC update", "e_L": "computing e_L", "de_L_dR": "computing de_L/dR and de_L/dr",
                "dlnPsi_dR": "computing dln_Psi/dR and dln_Psi/dr", "dlnPsi_dc": "computing dln_Psi/dc",
                "de_L_dc": "computing de_L/dc", "stress": "computing de_L/deps and dln_Psi/deps",  # jQMC >= #620
                "observable": "Observable measurement time per branching",
                "misc": "misc. (others)"}
# the machines of the published validation and benchmark campaigns (the drivers also keep layouts of others)
MACHINE_DEVICE = {"genkai-c": "cpu", "genkai-c-mpi": "cpu", "miyabi-g": "gpu"}
# genkai-c-mpi: the genkai-c node as 120 MPI ranks x 1 thread (genkai-c: 1 rank x 120 threads); both layouts are
# benchmarked and shown
BENCH_MACHINES = {"cpu": ["genkai-c", "genkai-c-mpi"], "gpu": ["miyabi-g"]}  # every GPU benchmark on miyabi-g
BENCHMARK = {
    "01_water_clusters": {
        "title": "01 water clusters (H2O)n, n = 1–20 (ccECP, cc-pVTZ, LDA orbitals)",
        "orbitals": ["sphe", "cart"],
        "periodic": False,
        # (system name, label, Ne)
        "systems": [("01_H2O_1", "H2O", 8), ("02_H2O_2", "(H2O)2", 16), ("03_H2O_4", "(H2O)4", 32),
                    ("04_H2O_6", "(H2O)6", 48), ("05_H2O_8", "(H2O)8", 64), ("06_H2O_20", "(H2O)20", 160)],
    },
    "02_ice": {
        "title": "02 ice Ih, 4 H2O, Γ point (ccECP, ccecp-ccpvtz pGTO, pyscf LDA orbitals, VMC-optimized J2 + J3)",
        "orbitals": ["sphe", "cart"],
        "periodic": True,
        "systems": [("01_ice_Ih_gamma", "ice Ih (4 H2O)", 32)],
    },
    "03_silicon": {
        "title": "03 silicon, k = (¼,¼,¼) (ccECP, QE LDA orbitals as B-spline or pGTO+PW, VMC-optimized J_DTN u χ f)",
        "orbitals": ["bspline", "pgtopw"],
        "periodic": True,
        "systems": [("01_Si2", "Si2", 8), ("02_Si8", "Si8", 32), ("03_Si16", "Si16", 64),
                    ("04_Si32", "Si32", 128), ("05_Si64", "Si64", 256)],
    },
    "04_naphthalene_aspirin": {
        "title": "04 naphthalene and aspirin (rMD17 frame 0; ccECP cc-pVDZ cart, LDA orbitals), VMC optimizer; "
                 "parameters j = J2 + J3, jmo = J2 + J3 + MO coefficients",
        "orbitals": ["j", "jmo"],  # parameter sets on the same Hamiltonian
        "periodic": False,
        "systems": [("01_naphthalene", "naphthalene", 48), ("02_aspirin", "aspirin", 68)],
        "kinds": ["vmc_sr", "vmc_lm", "vmc_lm_full"],
    },
}


# ---------------------------------------------------------------- jQMC output provenance
import re as _re

ID_RE = r"\d{8}_[0-9a-f]{7,40}"  # campaign ID: <YYYYMMDD>_<git short hash>

# jQMC >= 436be925 (PR #184) prints two banner lines at the top of every output:
#     version = 0.1.dev3001                      (editable checkout w/o setuptools_scm: "... (metadata, may be stale)")
#     git commit = <40-hex full hash>  |  unknown
# Older outputs print only ``version = 0.1.devNNNN.`` (no hash) and are rejected unless --allow-missing-hash.
_HASH_RE = _re.compile(r"^\s*git commit = ([0-9a-fA-F]{7,40}|unknown)\s*$", _re.M)
_VERSION_RE = _re.compile(r"^\s*version = (.+?)\.?\s*$", _re.M)


def output_provenance(text):
    """(version, git_hash|None) printed by a jQMC output file; 'unknown' -> None."""
    m = _VERSION_RE.search(text)
    ver = m.group(1).strip() if m else None
    h = _HASH_RE.search(text)
    gh = h.group(1).lower() if h and h.group(1) != "unknown" else None
    return ver, gh


def check_hash(jqmc_id, out_hash, require=True):
    """Return (ok, note).  ok=False means the output must be rejected.

    The ID hash and the output hash may have different lengths: they match when one is a prefix of the other.
    """
    id_hash = jqmc_id.split("_", 1)[1].lower()
    if out_hash is None:
        return (not require), ("git commit missing/unknown in output" if require else "hash unverified (output has no git commit)")
    if id_hash.startswith(out_hash) or out_hash.startswith(id_hash):
        return True, ""
    return False, f"rejected: output commit {out_hash} != campaign {id_hash}"
