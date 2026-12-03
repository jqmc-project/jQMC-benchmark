#!/usr/bin/env python3
"""Render README.md from scripts/suite.py (row layout) and results/ (numbers).

Campaign ID = jQMC commit under test, <YYYYMMDD>_<hash> (commit date + short hash), so IDs sort chronologically.
results/validation/<ID>/<check>.json      -> the newest ID that has a file for the check is shown
results/benchmark/<case>/<ID>/run<N>.json -> newest ID = current campaign (one run per machine),
                                             the ID before it = "prev" for the % change.

Validation rule : |E - E_ref| <= 3 sigma (combined) -> OK, else NG.
"""
import datetime, glob, json, math, os, re, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suite import VALIDATION, BENCHMARK, BENCH_MACHINES, BENCH_VMC_OPT, case_kinds, validation_rows  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PENDING, OK, NG, NA, REJ, INFO = "⏳", "✅", "❌", "—", "🚫", "ℹ️"

MACHINES = [
    ("genkai-c", "CPU", "Kyushu U. Genkai, 120-core node, 1 process x 120 Rust/rayon threads", "validation and benchmark (CPU)"),
    ("genkai-c-mpi", "CPU", "the same Genkai node, 120 MPI ranks x 1 Rust thread, 1 walker per rank (as TurboRVB)", "benchmark (CPU, second layout)"),
    ("miyabi-g", "GPU", "U. Tokyo Miyabi-G, 1× NVIDIA GH200 (96 GB HBM3), 1 MPI rank per GPU", "validation and benchmark (GPU)"),
]


# ------------------------------------------------------------------ helpers
def fmt_pm(v, e):
    if v is None:
        return NA
    e = e or 0
    if e <= 0:
        return f"{v:.5f}"
    nd = max(0, -math.floor(math.log10(e)) + 1)
    return f"{v:.{nd}f}({round(e * 10**nd)})"


def judge(en):
    if en is not None and en.get("status") == "unsupported":
        return f"{NA} not supported (see note)"
    if en is not None and en.get("kind") == "pes_force":
        if en["status"] != "completed":
            return f"{REJ} {en['status']}" if str(en["status"]).startswith("rejected") else f"{PENDING} {en['status']}"
        return f"{OK if en['max_sigma'] <= 3 else NG} max {en['max_sigma']:.1f}σ, mean {en['mean_sigma']:.1f}σ ({en['n_points']} R)"
    if en is None or en["status"] != "completed" or en["energy"] is None:
        if en is not None and str(en["status"]).startswith("rejected"):
            return f"{REJ} {en['status']}"
        return PENDING if en is None or en["status"] in ("pending", "running", None) else f"{PENDING} {en['status']}"
    if en["ref_energy"] is None:
        return f"{PENDING} (ref missing) E={en['energy']:.5f}"
    d = (en["energy"] - en["ref_energy"]) * 1e3
    s = math.hypot(en["energy_error"] or 0.0, en.get("ref_energy_error") or 0.0) * 1e3
    ns = abs(d) / s if s > 0 else float("inf")
    crit = en.get("criterion", 3)  # n sigma; "identical" (bit for bit); None = reported only
    if crit == "identical":
        return f"{OK if en['energy'] == en['ref_energy'] else NG} ΔE={d:.3g} mHa (must be 0)"
    ref_from = f", ref: {en['ref_device'].upper()}" if en.get("ref_device") else ""
    if crit is None:
        return f"{INFO} ΔE={fmt_pm(d, s)} mHa ({ns:.1f}σ, reported{ref_from})"
    return f"{OK if ns <= crit else NG} ΔE={fmt_pm(d, s)} mHa ({ns:.1f}σ{'' if crit == 3 else f', pass ≤ {crit}σ'}{ref_from})"


# A jQMC built from a release tag reports the tag as its version (e.g. 0.2.0); any other commit reports a dev
# version (e.g. 0.2.1.dev12+g1a2b3c4d5), which the tables replace by its commit hash.
RELEASE_RE = re.compile(r"v?\d+(?:\.\d+)*(?:(?:a|b|rc)\d+)?(?:\.post\d+)?")


def jqmc_label(version, git_hash=None):
    """The release tag of a jQMC build when it has one, otherwise its short commit hash."""
    if version and RELEASE_RE.fullmatch(version):
        hashes = git_hash if isinstance(git_hash, list) else [git_hash] if git_hash else []
        return f"{version} ({', '.join(h[:7] for h in hashes)})" if hashes else version
    hashes = git_hash if isinstance(git_hash, list) else [git_hash] if git_hash else []
    if hashes:
        return ", ".join(h[:9] for h in hashes)
    m = re.search(r"\+g([0-9a-f]{7,40})", version or "")
    return m.group(1)[:9] if m else (version or NA)


def pct(cur, prev):
    if cur is None or prev is None or prev == 0:
        return NA
    p = (cur / prev - 1) * 100
    return f"{'↘︎' if p < 0 else '↗︎'} {p:+.0f}%"


def avg(vals):
    vals = [v for v in vals if v is not None and math.isfinite(v)]
    return (sum(vals) / len(vals), len(vals)) if vals else (None, 0)


# ------------------------------------------------------------------ validation
def latest_validation(key, root=ROOT):
    """(date, {(system, variant, device): entry}) from the newest <root>/results/validation/<date>/<key>.json."""
    files = sorted(glob.glob(os.path.join(root, "results", "validation", "*", f"{key}.json")))
    if not files:
        return None, {}
    d = json.load(open(files[-1]))
    ent = {(e["system"], e["variant"], e["device"]): e for e in d["entries"]}
    # A device whose reference run has not finished yet is judged against the other device's reference for now
    # (ref_device); its own reference replaces it once that run is collected.
    for (system, variant, device), e in ent.items():
        if e.get("ref_energy") is not None or e.get("kind") == "pes_force" or e.get("criterion") == "identical":
            continue
        for other in ("cpu", "gpu"):
            o = ent.get((system, variant, other))
            if other != device and o and o.get("ref_energy") is not None:
                e.update(ref_energy=o["ref_energy"], ref_energy_error=o.get("ref_energy_error"), ref_device=other)
    return d["jqmc_id"], ent


SPIN_KINDS = ("mcmc_vs_pyscf", "pw_branches")  # checks whose tables show the spin state of each system
SPIN_HEADER = "Spin (2S = N↑ − N↓)"


def spin_label(key, system, root=ROOT):
    """Spin state of a system of checks 01-05, read from its input: pyscf HF ('UHF, 2S = 2') or QE ('LSDA, 2S = 4')."""
    d = os.path.join(root, "data", "validation", key, system)
    qe = sorted(glob.glob(os.path.join(d, "qe-pbc", "*.in")))
    if qe:
        txt = "\n".join(line.split("!")[0] for line in open(qe[0]))
        if re.search(r"\bnspin\s*=\s*2\b", txt):
            mag = re.search(r"\btot_magnetization\s*=\s*([-+\d.]+)", txt)
            return f"LSDA, 2S = {float(mag.group(1)):g}"
        return "LDA, 2S = 0"
    spin = re.search(r"^\s*(?:mol|cell)\.spin\s*=\s*(\d+)", open(os.path.join(d, "run_pyscf.py")).read(), re.M)
    return f"{system.rsplit('_', 1)[-1]}, 2S = {spin.group(1)}"


# Figure colors: categorical slots 1 and 2 of the dataviz reference palette, on its light chart surface.
FIG_SURFACE, FIG_INK, FIG_MUTED, FIG_GRID = "#fcfcfb", "#1f1f1e", "#5f5e58", "#e4e3de"
FIG_SERIES = ("#2a78d6", "#eb6834")


FIG_SIZE, FIG_FONT = 6.0, 15  # square figures (inches), large fonts


def _fig_axes(nrows=1):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": FIG_FONT, "axes.labelsize": FIG_FONT + 1, "legend.fontsize": FIG_FONT - 2,
                         "xtick.labelsize": FIG_FONT - 1, "ytick.labelsize": FIG_FONT - 1})
    fig, axes = plt.subplots(nrows, 1, figsize=(FIG_SIZE, FIG_SIZE), sharex=True, squeeze=False,
                             gridspec_kw=dict(hspace=0.06))
    fig.patch.set_facecolor(FIG_SURFACE)
    fig.subplots_adjust(left=0.2, right=0.96, bottom=0.13, top=0.96)
    for ax in axes[:, 0]:
        ax.set_facecolor(FIG_SURFACE)
        ax.grid(True, color=FIG_GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color(FIG_INK)
        ax.minorticks_on()
        ax.tick_params(which="both", direction="in", top=True, right=True, colors=FIG_INK, labelcolor=FIG_INK)
        ax.tick_params(which="major", length=6)
        ax.tick_params(which="minor", length=3)
        ax.yaxis.label.set_color(FIG_INK)
        ax.xaxis.label.set_color(FIG_INK)
    return plt, fig, axes[:, 0]


def _fig_save(plt, fig, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=150, facecolor=FIG_SURFACE)
    # no bbox_inches="tight": it would crop the square canvas
    plt.close(fig)


def figure_title(en):
    """'<system>, <DEVICE> (<machine>)': which system and which machine a validation figure shows."""
    return f"{en['system']}, {en['device'].upper()} ({en['machine']})"


def figure_lrdmc(en, path):
    """Check 06: E against a^2 with and without a Jastrow, the fit used for a -> 0, and the extrapolated energies."""
    import numpy as np
    curves = en.get("extrapolation") or {}
    if not all(curves.get(k) and curves[k]["points"] for k in ("no_jastrow", "jastrow")):
        return False
    plt, fig, (ax,) = _fig_axes()
    ax.set_title(figure_title(en), color=FIG_INK, fontsize=FIG_FONT - 2)
    span = max(p["alat"] ** 2 for c in curves.values() for p in c["points"])
    for (key, label), color, marker, shift in zip((("no_jastrow", "no Jastrow"), ("jastrow", "Jastrow")), FIG_SERIES,
                                                  ("o", "s"), (-0.012, 0.012)):
        c = curves[key]
        a2 = np.array([p["alat"] ** 2 for p in c["points"]])
        e = np.array([p["energy"] for p in c["points"]])
        de = np.array([p["energy_error"] for p in c["points"]])
        order = c.get("polynomial_order") or 2
        if len(a2) > order:
            coef = np.polyfit(a2, e, order)  # unweighted, as jqmc-tool lrdmc extrapolate-energy fits
            x = np.linspace(0.0, a2.max() * 1.05, 100)
            ax.plot(x, np.polyval(coef, x), color=color, linewidth=2)
        ax.errorbar(a2, e, yerr=de, fmt=marker, color=color, markersize=7, capsize=3, linewidth=1.2,
                    markeredgecolor=FIG_SURFACE, markeredgewidth=1.5, label=f"{label}")
        if c.get("energy") is not None:
            # the two a = 0 points are drawn slightly apart so that neither hides the other
            ax.errorbar([shift * span], [c["energy"]], yerr=[c["energy_error"] or 0.0], fmt=marker, color=color, markersize=8,
                        capsize=3, linewidth=1.2, markerfacecolor=FIG_SURFACE, markeredgewidth=2)
    ax.set_xlabel("a² (bohr²)")
    ax.set_ylabel("E (Ha)")
    ax.set_xlim(left=-0.04 * span)
    leg = ax.legend(frameon=False, title="open marker at a = 0: extrapolated", title_fontsize=FIG_FONT - 4)
    for t in leg.get_texts() + [leg.get_title()]:
        t.set_color(FIG_INK)
    _fig_save(plt, fig, path)
    return True


def figure_pes(en, path, degree):
    """Check 07: the VMC PES with its polynomial fit (top) and the bond force against -dE/dR (bottom)."""
    import numpy as np
    pts = [p for p in en.get("points") or [] if p.get("done")]
    if len(pts) <= degree + 1:
        return False
    ang = 0.529177210903
    R = np.array([p["R_bohr"] for p in pts])
    E = np.array([p["E"] for p in pts]); dE = np.array([p["E_err"] for p in pts])
    x0 = R.mean()
    coef = np.polyfit(R - x0, E, degree, w=1.0 / dE)
    xs = np.linspace(R.min(), R.max(), 200)
    plt, fig, (top, bot) = _fig_axes(2)
    top.set_title(figure_title(en), color=FIG_INK, fontsize=FIG_FONT - 2)
    top.plot(xs * ang, np.polyval(coef, xs - x0), color=FIG_SERIES[0], linewidth=2, label=f"degree-{degree} fit")
    top.errorbar(R * ang, E, yerr=dE, fmt="o", color=FIG_SERIES[0], markersize=7, capsize=3,
                 markeredgecolor=FIG_SURFACE, markeredgewidth=1.5, label="VMC energy")
    top.set_ylabel("E (Ha)")
    if all("mdEdR" in p for p in pts):
        m = np.array([p["mdEdR"] for p in pts]); dm = np.array([p["mdEdR_err"] for p in pts])
        bot.plot(R * ang, m, color=FIG_SERIES[1], linewidth=2, label="−dE/dR (from the fit)")
        bot.fill_between(R * ang, m - dm, m + dm, color=FIG_SERIES[1], alpha=0.18, linewidth=0)
    bot.errorbar(R * ang, [p["F_bond"] for p in pts], yerr=[p["F_bond_err"] for p in pts], fmt="o", color=FIG_SERIES[0],
                 markersize=7, capsize=3, markeredgecolor=FIG_SURFACE, markeredgewidth=1.5, label="VMC bond force")
    bot.axhline(0.0, color=FIG_MUTED, linewidth=0.8)
    bot.set_ylabel("force (Ha/bohr)")
    bot.set_xlabel("R (Å)")
    for ax in (top, bot):
        leg = ax.legend(frameon=False)
        for t in leg.get_texts():
            t.set_color(FIG_INK)
    _fig_save(plt, fig, path)
    return True


def validation_section(checks=VALIDATION, root=ROOT):
    """The tables of a suite, from the results under <root>/results/. No figures: those are on the docs site (make_docs.py)."""
    out = []
    for check in checks:
        jid, ent = latest_validation(check["key"], root)
        out.append(f"### {check['title']}\n")
        if check.get("purpose"):
            out.append(f"**What is tested.** {check['purpose']}\n")
        spin = check["kind"] in SPIN_KINDS
        out.append(f"| System |{f' {SPIN_HEADER} |' if spin else ''} Variant / branch | Reference ({check['ref_label']}) {check.get('ref_quantity', 'E (Ha)')} | CPU | GPU | machine (CPU/GPU) | jQMC | Note |")
        out.append("|---|" + ("---|" if spin else "") + "---|---|---|---|---|---|---|")
        for system, variant in validation_rows(check):
            cpu, gpu = ent.get((system, variant, "cpu")), ent.get((system, variant, "gpu"))
            anyen = cpu or gpu
            ref = anyen["ref_energy"] if anyen else None
            ref_s = NA if ref is None else (fmt_pm(ref, anyen.get("ref_energy_error")) if anyen.get("ref_energy_error") else f"{ref:.6f}")
            mach = "/".join((x["machine"] or "-") if x else "-" for x in (cpu, gpu))
            ver = ", ".join(sorted({jqmc_label(x["version"], x.get("git_hash")) for x in (cpu, gpu)
                                    if x and (x["version"] or x.get("git_hash"))})) or NA
            base = (anyen or {}).get("note", "") or ("reference (lossless)" if variant == "qe-pw" else "")
            gnote = f"GPU: {gpu['note']}" if cpu and gpu and gpu.get("note") and gpu["note"] != cpu.get("note") else ""
            note = "; ".join(x for x in (base, gnote) if x)
            spin_c = f" {spin_label(check['key'], system, root)} |" if spin else ""
            out.append(f"| {system} |{spin_c} {variant} | {ref_s} | {judge(cpu)} | {judge(gpu)} | {mach} | {ver} | {note} |")
        out.append("")
    return "\n".join(out)


# ------------------------------------------------------------------ benchmark
def campaigns(case_key):
    """{jqmc_id: {machine: [run dicts]}} sorted by ID (= commit date); files are run<N>_<machine>.json."""
    camps = defaultdict(lambda: defaultdict(list))
    for fn in sorted(glob.glob(os.path.join(ROOT, "results", "benchmark", case_key, "*", "run*_*.json"))):
        d = json.load(open(fn))
        camps[d["jqmc_id"]][d["machine"]].append(d)
    return dict(sorted(camps.items()))


def fmt_tp(v):
    return PENDING if v is None else (f"{v:.0f}" if v >= 100 else f"{v:.3g}")


def bench_case_section(case_key, case):
    camps = campaigns(case_key)
    ids = list(camps)
    cur, prev = (ids[-1] if ids else None), (ids[-2] if len(ids) > 1 else None)
    runs, prev_runs = (camps[cur] if cur else {}), (camps[prev] if prev else {})
    machines = BENCH_MACHINES["cpu"] + BENCH_MACHINES["gpu"]
    out = [f"### {case['title']}\n"]

    def versions(rs_by_machine):
        return ", ".join(sorted({jqmc_label(r.get("version"), r.get("git_hash")) for rs in rs_by_machine.values()
                                 for r in rs if r.get("version") or r.get("git_hash")})) or NA

    if cur:
        out.append(f"Latest: jQMC `{versions(runs)}` (runs: "
                   + ", ".join(f"{m} {OK if runs.get(m) else PENDING}" for m in machines) + ")"
                   + (f" · previous: jQMC `{versions(prev_runs)}`" if prev else " · no previous version") + "\n")
    else:
        out.append(f"No results yet (all {PENDING}). Planned: CPU = {', '.join(BENCH_MACHINES['cpu'])}, "
                   f"GPU = {', '.join(BENCH_MACHINES['gpu'])}, one measurement per machine and jQMC version.\n")

    def best(rs, sysname, key, metric="throughput"):
        """Run-averaged metric at the best walker count of each run, and that walker count's entry (last run)."""
        ents = [(r["systems"].get(sysname, {}).get(key) or {}) for r in rs]
        vals = [e["by_nw"][str(e["best_nw"])] for e in ents if e.get("best_nw") is not None]
        v, _ = avg([x[metric] for x in vals if x.get(metric) is not None])
        return v, (vals[-1] if vals else None)

    def unsupported(rs, sysname, key):
        """The note of a step the latest run records as 'unsupported' (the layout cannot run it), else None."""
        e = (rs[-1]["systems"].get(sysname, {}).get(key) or {}) if rs else {}
        return e.get("note", "") if e.get("status") == "unsupported" else None

    for kind, kname in case_kinds(case):
        notes = {}  # (machine, note) -> number, listed under the table
        opt = kind in BENCH_VMC_OPT
        what = ("optimizer time per optimization step (ms: gF + optimizer + parameter update, no sampling)" if opt
                else "throughput (walker·steps / s, one node)")
        out.append(f"#### {kname}: {what} · peak memory\n")
        head = "| System (Ne) | orbitals | precision | " + " | ".join(
            f"{m}{' (best nw/GPU)' if m in BENCH_MACHINES['gpu'] else ''} | vs prev" for m in machines) + " | steps/meas. |"
        out.append(head)
        out.append("|" + "---|" * (head.count("|") - 1))
        for sysname, label, ne in case["systems"]:
            for orb, (prec, ksuf) in [(o, p) for o in case["orbitals"] for p in (("full", ""), ("mixed", "/mixed"))]:
                key, cells, moves = f"{kind}/{orb}{ksuf}", [], None
                for m in machines:
                    un = unsupported(runs.get(m, []), sysname, key)
                    if un is not None:
                        n = notes.setdefault((m, un), len(notes) + 1)
                        cells += [f"{NA} not supported (note {n})", NA]
                        continue
                    metric = "opt_ms" if opt else "throughput"
                    v, e = best(runs.get(m, []), sysname, key, metric)
                    pv, _ = best(prev_runs.get(m, []), sysname, key, metric)
                    nw = f" (nw={e['nw_per_proc']})" if e and m in BENCH_MACHINES["gpu"] else ""
                    # pct() reports a time change; throughput is the inverse (↘︎ = faster)
                    # peak memory of the best-nw run: device (JAX allocator peak) on GPU, host RSS on CPU
                    mem = (e.get("device_peak_gb") if m in BENCH_MACHINES["gpu"] else e.get("rss_peak_gb")) if e else None
                    mem_s = f" · {mem:.1f} GB" if mem is not None else ""
                    if opt:  # a time already: lower is faster
                        cells += [fmt_tp(v) + nw + mem_s, pct(v, pv)]
                    else:
                        cells += [fmt_tp(v) + nw + mem_s, pct(1 / v if v else None, 1 / pv if pv else None)]
                    if e and moves is None and e.get("moves_per_step") is not None:
                        moves = e["moves_per_step"]
                out.append(f"| {label} ({ne}) | {orb} | {prec} | " + " | ".join(cells) + f" | {NA if moves is None else f'{moves:.0f}'} |")
        if notes:
            out.append("")
            out += [f"Note {n} ({m}): {note}" + ("  " if i < len(notes) - 1 else "")
                    for i, ((m, note), n) in enumerate(notes.items())]
        out.append("")
    return "\n".join(out)


# ------------------------------------------------------------------ main
def main():
    today = datetime.date.today().isoformat()
    parts = [f"""# jQMC validation and benchmark

Validation and benchmark results of [jQMC](https://github.com/jqmc-project/jQMC).

**Detailed validation results** (all entries, per-machine tables) are on the documentation site:
https://jqmc-project.github.io/jQMC-benchmark/

- **Validation** — checks that jQMC gives the energies and forces that the physics requires. Each check compares
  jQMC with an exact or independent reference and passes when the two agree within 3σ.
- **Benchmark** — speed and memory of the main QMC calculations on CPU and GPU machines, for each jQMC version.

Every result is labelled with the jQMC version (commit) it was computed with. Results are being computed;
{PENDING} marks those not yet available (last updated {today}).

Legend: {OK} within 3σ (or the criterion the row names) · {NG} outside it · {INFO} reported, no pass criterion · {PENDING} not yet available · {REJ} result rejected (computed with a different jQMC version) · {NA} not applicable. "ref: GPU" ("ref: CPU"): judged against the other device's reference while this device's reference run is still running.
"ΔE" is jQMC − reference in mHa, with the combined 1σ error in parentheses.

## Machines

| name | type | spec | used for |
|---|---|---|---|"""]
    parts += [f"| {n} | {t} | {s} | {u} |" for n, t, s, u in MACHINES]
    parts.append(f"""
## Validation

Each row compares a jQMC energy with its reference: {OK} when |ΔE| ≤ 3σ, {NG} otherwise. CPU and GPU runs are
validated separately.
""")
    parts.append(validation_section())
    parts.append("""## Benchmark

Speed of jQMC's main calculations on fixed wave functions, on one node of each machine: MCMC (VMC sampling), LRDMC
(GFMC_t: fixed time step; GFMC_n: fixed number of projections), the same with atomic forces and, for crystals, with
the stress tensor, and one step of wave-function optimization. Each is run in full (fp64) and mixed (fp64/fp32)
precision. A cell gives the throughput (walkers × steps per second; higher is faster) and the peak memory; on GPU
the walker count with the best throughput is shown. `vs prev` is the change from the previous jQMC version
(↘︎ = faster). Each version is measured once on each machine.
""")
    for case_key, case in BENCHMARK.items():
        parts.append(bench_case_section(case_key, case))
    parts.append("""## Basis sets

The Gaussian basis sets are pyscf's built-in sets, loaded by name: the ccECP ones (`ccecp-ccpvdz` …
`ccecp-aug-cc-pV6Z`) and, for the all-electron hydrogen systems, `cc-pV5Z`.

The exceptions are the periodic GTO inputs of checks 02, 03 and 06 (O2 solid, ice, silicon) and the pyscf-pbc
twins of the oxygen systems in 04 and 05. They use reduced contractions, with fewer primitives than pyscf's
`ccecp-ccpvdz` (no very tight or very diffuse ones), to keep the periodic SCF cheap. These are written inline in
the inputs and come from jQMC: H and O from
[examples/jqmc-example06/01DFT/run_pyscf.py](https://github.com/jqmc-project/jQMC/blob/main/examples/jqmc-example06/01DFT/run_pyscf.py)
(labelled "ccECP cc-pVDZ" there, hence the file names `*_ccecp_ccpvdz_cart.h5`), Si from
[tests/trexio_example_files/run_pyscf_Si_pbc_gamma.py](https://github.com/jqmc-project/jQMC/blob/main/tests/trexio_example_files/run_pyscf_Si_pbc_gamma.py).
A check needs only that pyscf and jQMC use the same basis.
""")
    parts.append("""## Input data

The DFT outputs are not shipped: `python scripts/run_dft.py <dir>` remakes them from the inputs in place (the pyscf
TREXIO files and the Quantum ESPRESSO save directories), and the drivers start from there. The DFT logs are kept (they
give the reference energies). No jQMC Hamiltonian is stored either: the drivers convert the DFT output with jqmc-tool. An optimized Jastrow
factor (benchmarks 01–03, also used by validation 08) cannot be remade (a new optimization would not give the same
parameters), so it is stored as JSON, a lossless copy of the HDF5 group that `scripts/transplant_jastrow.py` puts
back into the converted Hamiltonian.

""")
    parts.append("""## Pseudopotentials

The pseudopotentials come from two libraries:

- the [ccECP library](https://pseudopotentiallibrary.org): the effective core potentials of every system except the all-electron
  hydrogen ones, i.e. the ccECP basis sets and ECPs that pyscf takes by name and the `*.ccECP.upf` files read by Quantum ESPRESSO;
- the [Quantum ESPRESSO pseudopotential library](https://pseudopotentials.quantum-espresso.org): the all-electron
  `H.coulomb-ae.UPF` of the hydrogen systems.

The UPF files are not shipped. [`pseudopotentials.toml`](pseudopotentials.toml) lists each one with its download
URL and checksum; `python scripts/fetch_pseudopotentials.py` downloads them into place before the DFT runs.

## License

The data and scripts of this repository are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (see [LICENSE](LICENSE)). Third-party data, such as
the pseudopotential coefficients above, remain under the terms of their sources.
""")
    open(os.path.join(ROOT, "README.md"), "w").write("\n".join(parts))
    print("README.md written")


if __name__ == "__main__":
    main()
