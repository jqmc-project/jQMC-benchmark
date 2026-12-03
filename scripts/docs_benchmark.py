"""Benchmark pages of the documentation site (called by make_docs.write_pages).

Benchmark 01 (water clusters), as in the jQMC paper (arXiv:2607.13781):
- time to reach sigma(E) = 1 mHa against the number of valence electrons, jQMC (Cartesian GTOs, full precision) on
  the CPU and GPU nodes and TurboRVB (spherical GTOs, full precision) on the CPU node, with power-law fits t ~ Ne^p
  (paper Fig. 8; the TurboRVB GPU runs are not used);
- MCMC and LRDMC throughput per GPU against the walkers per GPU, spherical/Cartesian x full/mixed (paper Figs. 3, 4).
Benchmarks 02 (ice) and 03 (silicon), periodic: per machine the time to sigma(E) = 1 mHa of MCMC, GFMC_t and GFMC_n
for each orbital form and precision, the GPU walker sweeps, and the cost of the atomic forces, the parameter
derivatives and the stress tensor, kept separate. Benchmark 04 (naphthalene, aspirin): time per VMC optimization
step of SR, LM and LM (full), split into sampling, gF, optimizer and parameter update. Steps a machine cannot run
({status: unsupported} in the JSON) are shown as "not supported (note N)".
Numbers come from results/benchmark/<case>/<ID>/run<N>_<machine>.json (format: scripts/check_results.py; the newest ID,
averaged over its runs) and data/benchmark/01_water_clusters/turborvb_reference.json (scripts/extract_turborvb.py).
"""
import glob
import json
import math
import os
import sys

from make_docs import NA, cell, environment_section, fmt_pm, jqmc_label, with_structures
from make_readme import FIG_INK, FIG_MUTED, FIG_SURFACE, _fig_save
from suite import BENCH_MACHINES, BENCHMARK

KIND_YLABEL = {"mcmc": "MCMC steps × walkers / s per GPU", "lrdmc_tau": "GFMC projections × walkers / s per GPU",
               "lrdmc_bra": "GFMC projections × walkers / s per GPU"}
KINDS = (("mcmc", "MCMC", KIND_YLABEL["mcmc"]), ("lrdmc_bra", "LRDMC", KIND_YLABEL["lrdmc_bra"]))
# categorical slots 1-4 of the dataviz reference palette; markers and line styles carry identity as well
SERIES4 = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100")
THROUGHPUT_SYSTEMS = ("01_H2O_1", "05_H2O_8", "06_H2O_20")  # the paper's Figs. 3 and 4: Ne = 8, 64, 160
LAYOUT = {"genkai-c": "1 rank × 120 threads", "genkai-c-mpi": "120 ranks × 1 thread"}  # CPU process layouts
FIG8_ORB = "cart"  # Cartesian GTOs, full precision (fp64), as in the revised paper
GPU_NODE = {  # what "one node" is in the per-node times
    "genkai-c": "one 120-core node, 1 process x 120 Rust threads",
    "genkai-c-mpi": "one 120-core node, 120 MPI ranks x 1 Rust thread",
    "genkai-g": "one node with 4 H100, one MPI rank per GPU",
    "miyabi-g": "one GH200 node (1 GPU), one MPI rank",
}


def campaign(case, root):
    """(ID, {machine: [run dicts]}) of the newest campaign of a benchmark case."""
    ids = sorted(os.path.basename(p) for p in glob.glob(os.path.join(root, "results", "benchmark", case, "*"))
                 if os.path.isdir(p))
    if not ids:
        return None, {}
    runs = {}
    for fn in sorted(glob.glob(os.path.join(root, "results", "benchmark", case, ids[-1], "run*_*.json"))):
        with open(fn) as f:
            d = json.load(f)
        runs.setdefault(d["machine"], []).append(d)
    return ids[-1], runs


def mean(vals):
    vals = [v for v in vals if v is not None and math.isfinite(v)]
    return sum(vals) / len(vals) if vals else None


def best_point(runs, system, key):
    """Mean over runs of the best-throughput walker count: (nw, t_1mHa_sec, throughput, E, dE, nproc) or None."""
    pts = []
    for r in runs:
        e = r["systems"].get(system, {}).get(key)
        if e and e.get("best_nw") is not None:
            pts.append(e["by_nw"][str(e["best_nw"])])
    if not pts:
        return None
    return dict(nw=pts[0]["nw_per_proc"], nproc=pts[0]["nproc"], t=mean([p.get("t_1mHa_sec") for p in pts]),
                thr=mean([p.get("throughput") for p in pts]), E=mean([p.get("E") for p in pts]),
                dE=mean([p.get("dE") for p in pts]), n=len(pts))


def sweep(runs, system, key, metric="throughput"):
    """{walkers per GPU: throughput per GPU (or another per-run value, e.g. opt_ms)} averaged over runs."""
    acc = {}
    for r in runs:
        e = r["systems"].get(system, {}).get(key) or {}
        for p in e.get("by_nw", {}).values():
            if p.get(metric):
                acc.setdefault(p["nw_per_proc"], []).append(p[metric] / p["nproc"] if metric == "throughput"
                                                             else p[metric])
    return {nw: mean(v) for nw, v in sorted(acc.items())}


def failed_nw(runs, system, key):
    """{walkers per rank: reason} of the runs that failed (the JSON records them)."""
    out = {}
    for r in runs:
        e = r["systems"].get(system, {}).get(key) or {}
        out.update({int(nw): why for nw, why in e.get("failed", {}).items()})
    return dict(sorted(out.items()))


def mark_failed(ax, nws, color, marker_label):
    """× at the bottom of the panel at each failed walker count (the run gave no throughput)."""
    if not nws:
        return
    import matplotlib.transforms as mtransforms
    ax.plot(nws, [0.04] * len(nws), transform=mtransforms.blended_transform_factory(ax.transData, ax.transAxes),
            marker="x", markersize=9, markeredgewidth=2, linestyle="none", color=color, label=marker_label)


def failures_section(runs):
    """A table of every failed run of the campaign, per machine (empty when nothing failed)."""
    rows = []
    for m in sorted(runs):
        for r in runs[m]:
            for system, entries in r["systems"].items():
                for key, e in entries.items():
                    if isinstance(e, dict):
                        rows += [(m, system, key, int(nw), why) for nw, why in e.get("failed", {}).items()]
    if not rows:
        return []
    lines = ["## Failed runs", "",
             "Runs that did not finish; they are not in the tables and figures above (× in the throughput figures). "
             "Failed runs are not resubmitted.", "",
             "| Machine | System | kind / orbitals / precision | walkers per rank | reason |", "|---|---|---|---|---|"]
    lines += [f"| {m} | {s} | {k} | {nw} | {why} |" for m, s, k, nw, why in sorted(rows)]
    return lines + [""]


def turborvb(root):
    path = os.path.join(root, "data", "benchmark", "01_water_clusters", "turborvb_reference.json")
    if not os.path.isfile(path):
        return None
    with open(path) as f:
        d = json.load(f)
    out = {}
    for e in d["entries"]:
        if e["status"] == "completed":
            t = (e["energy_error"] / 1e-3) ** 2 * e["elapsed_s"] * e["n_net"] / e["n_total"]
            out[(e["system"], e["device"], e["kind"])] = dict(t=t, E=e["energy"], dE=e["energy_error"])
    return d, out


def power_fit(x, y):
    """Least squares of log y = log A + p log x: (A, p), or None with fewer than 2 points."""
    pts = [(math.log(a), math.log(b)) for a, b in zip(x, y) if a and b and a > 0 and b > 0]
    if len(pts) < 2:
        return None
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    if sxx == 0:
        return None
    p = sum((a - mx) * (b - my) for a, b in pts) / sxx
    return math.exp(my - p * mx), p


def _axes(ncols, width=6.0, height=6.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 14})
    fig, axes = plt.subplots(1, ncols, figsize=(width * ncols, height), squeeze=False)
    fig.patch.set_facecolor(FIG_SURFACE)
    for ax in axes[0]:
        ax.set_facecolor(FIG_SURFACE)
        ax.grid(True, which="major", color="#e4e3de", linewidth=0.8)
        ax.set_axisbelow(True)
        for spine in ax.spines.values():
            spine.set_color(FIG_INK)
        ax.tick_params(which="both", direction="in", top=True, right=True, colors=FIG_INK, labelcolor=FIG_INK)
    return plt, fig, axes[0]


def figure_time_to_target(series, path, suptitle=None):
    """Paper Fig. 8 on one machine: node-hours to sigma(E) = 1 mHa vs Ne, (a) MCMC and (b) LRDMC, t ~ Ne^p fits."""
    plt, fig, axes = _axes(2)
    if suptitle:
        fig.suptitle(suptitle, color=FIG_INK)
    drawn = False
    for ax, (kind, title, _) in zip(axes, KINDS):
        for (label, color, marker, ls), pts in series[kind]:
            xs = [x for x, y in pts if y]
            ys = [y for x, y in pts if y]
            if not xs:
                continue
            drawn = True
            fit = power_fit(xs, ys)
            lab = label
            if fit:
                a, p = fit
                lo, hi = min(xs), max(xs)
                grid = [lo * (hi / lo) ** (i / 50) for i in range(51)] if hi > lo else [lo]
                ax.plot(grid, [a * g ** p for g in grid], color=color, linestyle=ls, linewidth=1.5, alpha=0.8)
                lab = f"{label} ∝ $N_e^{{{p:.1f}}}$"
            ax.plot(xs, ys, linestyle="", marker=marker, markersize=9, color=color, markeredgecolor=FIG_SURFACE,
                    markeredgewidth=1.5, label=lab)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("$N_e$ (valence electrons)")
        ax.set_ylabel("time to σ(E) = 1 mHa (node · hours)")
        ax.set_title(f"({'ab'[KINDS.index((kind, title, _))]}) {title}", color=FIG_INK)
        leg = ax.legend(frameon=False, fontsize=11)
        for t in leg.get_texts():
            t.set_color(FIG_INK)
    fig.tight_layout()
    if drawn:
        _fig_save(plt, fig, path)
    else:
        plt.close(fig)
    return drawn


# derivative benchmarks: cost relative to the same run without derivatives, split into forces and parameter derivatives
DERIV_GROUPS = (
    ("Atomic forces (dE/dR)", "forces", (("mcmc_force", "mcmc", "MCMC + atomic forces"),
                                  ("lrdmc_tau_force", "lrdmc_tau", "GFMC_t + atomic forces"),
                                  ("lrdmc_bra_force", "lrdmc_bra", "GFMC_n + atomic forces"))),
    ("Parameter derivatives (d ln Ψ/dc, dE_L/dc)", "params", (("vmc_dlnpsi", "mcmc", "d ln Ψ/dc (SR)"),
                                                              ("vmc_deloc", "mcmc", "d ln Ψ/dc + dE_L/dc (SR + LM)"))),
)


def cost_ratio(runs, system, kind, base, orb):
    """Throughput of ``base`` / throughput of ``kind`` at the best walker count of ``kind`` (mean over runs)."""
    vals = []
    for r in runs:
        d = r["systems"].get(system, {})
        k, b = d.get(f"{kind}/{orb}") or {}, d.get(f"{base}/{orb}") or {}
        if k.get("best_nw") is None:
            continue
        pk, pb = k["by_nw"][str(k["best_nw"])], b.get("by_nw", {}).get(str(k["best_nw"]))
        if pk.get("throughput") and pb and pb.get("throughput"):
            vals.append(pb["throughput"] / pk["throughput"])
    return mean(vals)


def figure_cost_ratio(panels, path):
    """One panel per machine: cost ratio (derivative run / plain run) vs Ne, one line per kind."""
    plt, fig, axes = _axes(len(panels), width=5.5, height=5.0)
    drawn = False
    for ax, (title, lines_) in zip(axes, panels):
        for (label, color, marker), pts in lines_:
            pts = [(x, y) for x, y in pts if y]
            if not pts:
                continue
            drawn = True
            ax.plot([x for x, _ in pts], [y for _, y in pts], marker=marker, markersize=8, color=color,
                    markeredgecolor=FIG_SURFACE, markeredgewidth=1.2, linewidth=1.8, label=label)
        ax.axhline(1.0, color=FIG_INK, linewidth=0.8, linestyle=":")
        ax.set_xscale("log")
        ax.set_ylim(bottom=0)
        ax.set_xlabel("$N_e$ (valence electrons)")
        ax.set_ylabel("cost relative to the run without derivatives")
        ax.set_title(title, color=FIG_INK, fontsize=13)
        if ax.get_legend_handles_labels()[0]:
            leg = ax.legend(frameon=False, fontsize=10)
            for t in leg.get_texts():
                t.set_color(FIG_INK)
        else:
            ax.text(0.5, 0.5, "no results yet", transform=ax.transAxes, ha="center", va="center", color=FIG_INK)
    fig.tight_layout()
    if drawn:
        _fig_save(plt, fig, path)
    else:
        plt.close(fig)
    return drawn


def figure_throughput(runs, kind, ylabel, path):
    """Paper Figs. 3/4: throughput per GPU vs walkers per GPU; panels Ne = 8, 64, 160; sphe/cart x full/mixed."""
    plt, fig, axes = _axes(len(THROUGHPUT_SYSTEMS), width=5.0, height=5.5)
    drawn = False
    styles = ((f"{kind}/sphe", "Sphe / full", SERIES4[0], "o", "-"),
              (f"{kind}/sphe/mixed", "Sphe / mixed", SERIES4[0], "o", "--"),
              (f"{kind}/cart", "Cart / full", SERIES4[1], "s", "-"),
              (f"{kind}/cart/mixed", "Cart / mixed", SERIES4[1], "s", "--"))
    for ax, system in zip(axes, THROUGHPUT_SYSTEMS):
        ne = next((r["systems"][system]["Ne"] for r in runs if system in r["systems"]), None)
        for key, label, color, marker, ls in styles:
            sw = sweep(runs, system, key)
            mark_failed(ax, list(failed_nw(runs, system, key)), color, f"{label}: failed")
            if not sw:
                continue
            drawn = True
            ax.plot(list(sw), list(sw.values()), color=color, marker=marker, linestyle=ls, linewidth=2,
                    markersize=8, markeredgecolor=FIG_SURFACE, markeredgewidth=1.2, label=label)
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        nws = sorted({x for line in ax.lines for x in line.get_xdata()})
        if nws:
            from matplotlib.ticker import FixedLocator, NullLocator
            ax.xaxis.set_major_locator(FixedLocator(nws))
            ax.xaxis.set_minor_locator(NullLocator())
            ax.set_xticklabels([str(int(n)) for n in nws], rotation=90)
        ax.set_xlabel("walkers per GPU")
        ax.set_title(f"{system} ($N_e$ = {ne})" if ne else system, color=FIG_INK)
        if ax is axes[0]:
            ax.set_ylabel(ylabel)
        if ax.lines:
            leg = ax.legend(frameon=False, fontsize=11)
            for t in leg.get_texts():
                t.set_color(FIG_INK)
    fig.tight_layout()
    if drawn:
        _fig_save(plt, fig, path)
    else:
        plt.close(fig)
    return drawn


def fmt_h(sec):
    return NA if sec is None else f"{sec / 3600:.3g}"


def page_01(case, root, figdir):
    title = BENCHMARK[case]["title"]
    jid, runs = campaign(case, root)
    cpu_m, gpu_m = BENCH_MACHINES["cpu"][0], BENCH_MACHINES["gpu"][0]
    tr = turborvb(root)
    lines = [f"# {title}", "",
             "Time to solution and throughput of jQMC on the CPU and GPU nodes, compared with TurboRVB on the CPU "
             "node with the same wave functions (pyscf LDA orbitals, the TurboRVB-optimized J2 + J3 Jastrow), as in "
             "the jQMC paper ([arXiv:2607.13781](https://arxiv.org/abs/2607.13781)).", "",
             "**Protocol.** Every run has a fixed length: MCMC 500 steps (20 warm-up), LRDMC (a = 0.30 bohr, "
             "T-move) 300 branching steps (30 warm-up). The time to reach σ(E) = 1 mHa is projected from each run "
             "as t = (σ / 1 mHa)² · t_net · N_net / N_total (σ ∝ 1/√N; t_net without initialization, N_net / "
             "N_total removes the warm-up). On the GPU node the number of walkers per GPU is swept and the one with "
             "the largest throughput is used. Times are per node: "
             + "; ".join(f"{m}: {GPU_NODE.get(m, 'one node')}" for m in (cpu_m, gpu_m)) + ".", ""]
    if not runs:
        lines += [f"⏳ No jQMC results yet (planned: CPU = {cpu_m}, GPU = {gpu_m}).", ""]
    else:
        lines += [f"jQMC campaign `{jid}`, runs: " + ", ".join(f"{m} × {len(r)}" for m, r in sorted(runs.items()))
                  + ".", ""]
    tdata = tr[1] if tr else {}
    systems = BENCHMARK[case]["systems"]
    # one figure and one table per machine: CPU and GPU nodes are not compared with each other
    # the CPU node carries both jQMC layouts (BENCH_MACHINES["cpu"]: 1 x 120 threads, 120 ranks x 1 thread)
    cpu_ms = BENCH_MACHINES["cpu"]
    cpu_codes = [(f"jQMC {LAYOUT.get(m, m)}", color, marker, "-", "jqmc", m)
                 for m, color, marker in zip(cpu_ms, (SERIES4[0], SERIES4[3]), ("^", "v"))]
    per_machine = (
        (cpu_m, "CPU node", (*cpu_codes, ("TurboRVB 120 ranks × 1", SERIES4[2], "s", "--", "turbo", "cpu"))),
        (gpu_m, "GPU node", (("jQMC", SERIES4[1], "o", "-", "jqmc", gpu_m),)),
    )

    def t_of(src, where, sysname, kind):
        """Seconds to 1 mHa; ``where`` is the machine of a jQMC series, the device of a TurboRVB series."""
        if src == "jqmc":
            bp = best_point(runs.get(where, []), sysname, f"{kind}/{FIG8_ORB}")
            return bp["t"] if bp else None
        return (tdata.get((sysname, where, kind)) or {}).get("t")

    lines += ["## Time to σ(E) = 1 mHa", "",
              "Per machine: the CPU node and the GPU node are different hardware, so their node-hours are not "
              "compared with each other. jQMC: Cartesian GTOs, full precision (GPU: the walker count per GPU with "
              "the largest throughput, see the throughput section and the table of all runs). TurboRVB: spherical "
              "GTOs, full precision, CPU node only. Lines: power-law fits t ∝ N_e^p.", ""]
    for machine, node, codes in per_machine:
        series = {}
        for kind, _, _ in KINDS:
            series[kind] = []
            for label, color, marker, ls, src, where in codes:
                pts = []
                for sysname, _lab, ne in systems:
                    t = t_of(src, where, sysname, kind)
                    pts.append((ne, t / 3600 if t else None))
                series[kind].append(((label, color, marker, ls), pts))
        name = f"{case}_time_to_1mHa_{machine}.png"
        try:
            made = figure_time_to_target(series, os.path.join(figdir, name), f"{node} ({machine})")
        except ImportError:
            print("matplotlib not available: figures skipped", file=sys.stderr)
            made = False
        lines += [f"### {node}: {machine}", "", "; ".join(f"{c[0]}: {GPU_NODE.get(c[5], c[5])}" if c[4] == "jqmc"
                                                          else c[0] for c in codes) + ".", ""]
        lines += [f"![time to 1 mHa, {machine}]({'figures/' + name})", ""] if made else [
            f"⏳ No results on {machine} yet.", ""]
        lines += ["| System | N_e | " + " | ".join(f"{code[0]} {title}" for code in codes for _k, title, _ in KINDS)
                  + " |",
                  "|---|---|" + "---|" * (len(codes) * len(KINDS))]
        for sysname, _lab, ne in systems:
            cells = [fmt_h(t_of(c[4], c[5], sysname, kind)) for c in codes for kind, _, _ in KINDS]
            lines.append(f"| {sysname} | {ne} | " + " | ".join(cells) + " |")
        lines += ["", "node · hours to σ(E) = 1 mHa.", ""]

    lines += ["## Energies: jQMC vs TurboRVB", "",
              "The time comparison is fair only if both codes sample the same wave function: their energies must agree "
              "within the statistical errors. jQMC: GPU, Cartesian, full precision, best walker count; TurboRVB: "
              "CPU.", "",
              "| System | kind | jQMC E (Ha) | TurboRVB E (Ha) | ΔE (mHa) | nσ |", "|---|---|---|---|---|---|"]
    for sysname, _lab, _ne in systems:
        for kind, title, _ in KINDS:
            jg = best_point(runs.get(gpu_m, []), sysname, f"{kind}/{FIG8_ORB}")
            t = tdata.get((sysname, "cpu", kind))
            if not (jg and jg["E"] is not None and t):
                continue
            d = (jg["E"] - t["E"]) * 1e3
            s = math.hypot(jg["dE"] or 0, t["dE"]) * 1e3
            lines.append(f"| {sysname} | {title} | {fmt_pm(jg['E'], jg['dE'])} | {fmt_pm(t['E'], t['dE'])} | "
                         f"{fmt_pm(d, s)} | {abs(d) / s:.1f} |")
    lines.append("")

    lines += ["## GPU throughput vs walkers per GPU", "",
              f"{gpu_m}: {GPU_NODE.get(gpu_m, 'one node')}. Throughput = steps × walkers / net time, per GPU.", ""]
    for kind, title, ylabel in KINDS:
        name = f"{case}_{kind}_throughput.png"
        try:
            made = figure_throughput(runs.get(gpu_m, []), kind, ylabel, os.path.join(figdir, name))
        except ImportError:
            made = False
        lines += [f"![{title} throughput]({'figures/' + name})", ""] if made else [f"⏳ {title}: no GPU sweep yet.", ""]

    sweep_systems = [t for t in BENCHMARK[case]["systems"] if t[0] in THROUGHPUT_SYSTEMS]
    for heading, tag, ks in DERIV_GROUPS:
        name = f"{case}_sweep_{tag}.png"
        made = _figure(figure_sweep, runs.get(gpu_m, []), sweep_systems,
                       [(k, label, KIND_YLABEL[base]) for k, base, label in ks], BENCHMARK[case]["orbitals"],
                       os.path.join(figdir, name))
        lines += [f"### {heading}", "", f"![{heading}](figures/{name})" if made else "⏳ No GPU sweep yet.", ""]

    lines += ["## Cost of the derivatives", "",
              "Each derivative run is the plain run with the derivatives added (same walkers and decorrelation "
              "steps, fixed length). Cost = throughput of the plain run / throughput of the derivative run, both at "
              "the derivative run's walker count (GPU: its best walker count); 1 = free. Cartesian GTOs, full "
              "precision. Atomic forces and parameter derivatives are shown separately.", ""]
    machines = [m for m in BENCH_MACHINES["cpu"] + BENCH_MACHINES["gpu"]]
    for heading, tag, kinds in DERIV_GROUPS:
        panels = []
        for m in machines:
            series = []
            for (kind, base, label), color, marker in zip(kinds, SERIES4, ("o", "s", "^")):
                pts = [(ne, cost_ratio(runs.get(m, []), sysname, kind, base, FIG8_ORB)) for sysname, _l, ne in systems]
                series.append(((label, color, marker), pts))
            panels.append((f"{m} ({LAYOUT[m]})" if m in LAYOUT else m, series))
        name = f"{case}_cost_{tag}.png"
        try:
            made = figure_cost_ratio(panels, os.path.join(figdir, name))
        except ImportError:
            made = False
        lines += [f"### {heading}", ""]
        lines += [f"![{heading}]({'figures/' + name})", ""] if made else ["⏳ No derivative runs yet.", ""]
        lines += ["| System | N_e | " + " | ".join(f"{m}: {label}" for m in machines for _k, _b, label in kinds) + " |",
                  "|---|---|" + "---|" * (len(machines) * len(kinds))]
        for sysname, _l, ne in systems:
            cells = []
            for m in machines:
                for kind, base, _label in kinds:
                    v = cost_ratio(runs.get(m, []), sysname, kind, base, FIG8_ORB)
                    cells.append(f"{v:.2f}" if v else NA)
            lines.append(f"| {sysname} | {ne} | " + " | ".join(cells) + " |")
        lines += ["", "Cost relative to the run without derivatives (×).", ""]

    lines += ["## All jQMC runs (best walker count)", ""]
    for machine in sorted(runs):
        lines += [f"### {machine}", "",
                  "| System | kind / orbitals / precision | walkers per rank | ranks | throughput (walker-steps/s/node) "
                  "| t(1 mHa) (node · h) | E (Ha) |", "|---|---|---|---|---|---|---|"]
        keys = sorted({k for r in runs[machine] for s in r["systems"].values() for k in s if k != "Ne"})
        unsupported = {}
        for sysname, _lab, _ne in systems:
            for key in keys:
                bp = best_point(runs[machine], sysname, key)
                if bp:
                    lines.append(f"| {sysname} | {key} | {bp['nw']} | {bp['nproc']} | "
                                 f"{bp['thr']:.4g} | {fmt_h(bp['t'])} | {fmt_pm(bp['E'], bp['dE'])} |")
                    continue
                notes = {(r["systems"].get(sysname, {}).get(key) or {}).get("note") for r in runs[machine]
                         if (r["systems"].get(sysname, {}).get(key) or {}).get("status") == "unsupported"}
                if notes:
                    unsupported.setdefault(" ".join(sorted(notes)), []).append(f"{sysname} {key}")
        for note, steps in unsupported.items():
            lines += ["", f"Not supported on {machine}: {', '.join(steps)}. {note}."]
        lines.append("")
    vers = sorted({jqmc_label(r.get("version"), r.get("git_hash")) for rs in runs.values() for r in rs})
    if vers:
        lines += [f"jQMC: {', '.join(vers)}.", ""]
    lines += environment_section(jid, sorted(runs) or [cpu_m, gpu_m], root)
    if tr:
        meta = tr[0]
        lines += ["### TurboRVB reference runs", "",
                  f"{meta['description']} Reblocking: MCMC `{meta['reblocking']['mcmc']}`, LRDMC "
                  f"`{meta['reblocking']['lrdmc_bra']}`.", "",
                  "| device | machine | layout | TurboRVB |", "|---|---|---|---|"]
        vers_t = {e["device"]: e.get("turborvb_version") for e in meta["entries"]}
        for dev, m in meta["machines"].items():
            if dev != "cpu":
                continue  # only the CPU runs are used
            lines.append(f"| {dev} | {m['machine']} | {cell(m['layout'])} | {cell(vers_t.get(dev) or NA)} |")
        lines.append("")
    return "\n".join(lines)


# --- cases 02-04 -------------------------------------------------------------------------------------------------
ENERGY_KINDS = (("mcmc", "MCMC"), ("lrdmc_tau", "GFMC_t"), ("lrdmc_bra", "GFMC_n"))
DERIV_GROUPS_PBC = (
    ("Atomic forces (dE/dR)", "forces", (("mcmc_force", "mcmc", "MCMC + forces"),
                                          ("lrdmc_tau_force", "lrdmc_tau", "GFMC_t + forces"),
                                          ("lrdmc_bra_force", "lrdmc_bra", "GFMC_n + forces"))),
    ("Parameter derivatives (d ln Ψ/dc, dE_L/dc)", "params", (("vmc_dlnpsi", "mcmc", "d ln Ψ/dc (SR)"),
                                                              ("vmc_deloc", "mcmc", "d ln Ψ/dc + dE_L/dc (SR + LM)"))),
    ("Stress tensor and pressure (dE/dε)", "stress", (("mcmc_stress", "mcmc", "MCMC + stress"),
                                                     ("lrdmc_tau_stress", "lrdmc_tau", "GFMC_t + stress"),
                                                     ("lrdmc_bra_stress", "lrdmc_bra", "GFMC_n + stress"))),
)
OPT_KINDS = (("vmc_sr", "SR"), ("vmc_lm", "LM"), ("vmc_lm_full", "LM (full)"))
OPT_PARTS = (("sampling", "sampling"), ("gF", "gF"), ("optimizer", "optimizer"), ("param_update", "parameter update"))
PRECS = (("", "full"), ("/mixed", "mixed"))
NOT_SUPPORTED = "not supported"


def status(runs, system, key):
    """The note of an entry that the machine cannot run ({status: unsupported}), else None."""
    for r in runs:
        e = r["systems"].get(system, {}).get(key)
        if e and e.get("status") == "unsupported":
            return e.get("note") or NOT_SUPPORTED
    return None


def notes_footer(notes):
    """Numbered notes for the "not supported (note N)" cells."""
    return [f"{i}. {n}" for i, n in enumerate(notes, 1)] + [""] if notes else []


def note_cell(notes, note):
    if note not in notes:
        notes.append(note)
    return f"{NOT_SUPPORTED} (note {notes.index(note) + 1})"


def figure_sweep(runs, systems, kinds, orbitals, path, metric="throughput"):
    """GPU sweeps of several kinds in one figure: throughput per GPU (or ``metric``) vs walkers per GPU, one line per
    orbitals x precision. kinds = [(kind, title, ylabel)]. One system: one row, a panel per kind; several systems:
    a row per kind, a column per system."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, NullLocator
    plt.rcParams.update({"font.size": 13})
    one = len(systems) == 1
    nrows, ncols = (1, len(kinds)) if one else (len(kinds), len(systems))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.4 * ncols, 4.4 * nrows), squeeze=False)
    fig.patch.set_facecolor(FIG_SURFACE)
    drawn = False
    for i, (kind, title, ylabel) in enumerate(kinds):
        for j, (system, _lab, ne) in enumerate(systems):
            ax = axes[0][i] if one else axes[i][j]
            ax.set_facecolor(FIG_SURFACE)
            ax.grid(True, which="major", color="#e4e3de", linewidth=0.8)
            ax.set_axisbelow(True)
            for spine in ax.spines.values():
                spine.set_color(FIG_INK)
            ax.tick_params(which="both", direction="in", top=True, right=True, colors=FIG_INK, labelcolor=FIG_INK)
            for (orb, color, marker) in zip(orbitals, SERIES4, ("o", "s")):
                for suf, prec in PRECS:
                    key = f"{kind}/{orb}{suf}"
                    sw = sweep(runs, system, key, metric)
                    mark_failed(ax, list(failed_nw(runs, system, key)), color, f"{orb} / {prec}: failed")
                    if not sw:
                        continue
                    drawn = True
                    ax.plot(list(sw), list(sw.values()), color=color, marker=marker,
                            linestyle="-" if not suf else "--", linewidth=2, markersize=6,
                            markeredgecolor=FIG_SURFACE, markeredgewidth=1.2, label=f"{orb} / {prec}")
            ax.set_xscale("log", base=2)
            ax.set_yscale("log")
            nws = sorted({x for line in ax.lines for x in line.get_xdata()})
            if nws:
                ax.xaxis.set_major_locator(FixedLocator(nws))
                ax.xaxis.set_minor_locator(NullLocator())
                ax.set_xticklabels([str(int(n)) for n in nws], rotation=90, fontsize=10)
            else:
                ax.text(0.5, 0.5, "no results yet", transform=ax.transAxes, ha="center", va="center", color=FIG_INK)
            if one or i == nrows - 1:
                ax.set_xlabel("walkers per GPU")
            head = f"{system} ($N_e$ = {ne})"
            ax.set_title(f"{title}\n{head}" if one else (head if i == 0 else ""), color=FIG_INK, fontsize=12)
            if one or j == 0:
                ax.set_ylabel(ylabel if one else f"{title}\n{ylabel}", fontsize=11)
            if ax.lines:
                leg = ax.legend(frameon=False, fontsize=8)
                for t in leg.get_texts():
                    t.set_color(FIG_INK)
    fig.tight_layout()
    if drawn:
        _fig_save(plt, fig, path)
    else:
        plt.close(fig)
    return drawn


def figure_ne_lines(panels, ylabel, path, logy=True):
    """One panel per entry of ``panels`` = [(title, [((label, color, marker, ls), [(Ne, y)])])], y vs Ne."""
    plt, fig, axes = _axes(len(panels), width=5.5, height=5.0)
    drawn = False
    for ax, (title, lines_) in zip(axes, panels):
        for (label, color, marker, ls), pts in lines_:
            pts = [(x, y) for x, y in pts if y]
            if not pts:
                continue
            drawn = True
            ax.plot([x for x, _ in pts], [y for _, y in pts], marker=marker, markersize=8, color=color, linestyle=ls,
                    markeredgecolor=FIG_SURFACE, markeredgewidth=1.2, linewidth=1.8, label=label)
        ax.set_xscale("log")
        if logy:
            ax.set_yscale("log")
        else:
            ax.axhline(1.0, color=FIG_INK, linewidth=0.8, linestyle=":")
            ax.set_ylim(bottom=0)
        ax.set_xlabel("$N_e$ (valence electrons)")
        ax.set_ylabel(ylabel)
        ax.set_title(title, color=FIG_INK, fontsize=13)
        if ax.get_legend_handles_labels()[0]:
            leg = ax.legend(frameon=False, fontsize=9)
            for t in leg.get_texts():
                t.set_color(FIG_INK)
        else:
            ax.text(0.5, 0.5, "no results yet", transform=ax.transAxes, ha="center", va="center", color=FIG_INK)
    fig.tight_layout()
    if drawn:
        _fig_save(plt, fig, path)
    else:
        plt.close(fig)
    return drawn


def figure_grouped_bars(panels, ylabel, path, ref_one=False):
    """One panel per entry of ``panels`` = [(title, groups, [((label, color, hatch), [y per group])])]: a case with
    a single system has no N_e axis, so its values are grouped bars (a dotted line at 1 when ``ref_one``)."""
    plt, fig, axes = _axes(len(panels), width=5.5, height=5.0)
    drawn = False
    for ax, (title, groups, series) in zip(axes, panels):
        width = 0.8 / max(1, len(series))
        for i, ((label, color, hatch), ys) in enumerate(series):
            xs = [g + (i - (len(series) - 1) / 2) * width for g in range(len(groups))]
            pts = [(x, y) for x, y in zip(xs, ys) if y]
            if not pts:
                continue
            drawn = True
            ax.bar([x for x, _ in pts], [y for _, y in pts], width=width, color=color, hatch=hatch,
                   edgecolor=FIG_SURFACE, linewidth=1.0, label=label)
        ax.set_xticks(range(len(groups)))
        ax.set_xticklabels(groups, fontsize=11)
        ax.set_xlim(-0.5, len(groups) - 0.5)
        ax.grid(False, axis="x")
        if ref_one:
            ax.axhline(1.0, color=FIG_INK, linewidth=0.8, linestyle=":")
        if ax is axes[0]:
            ax.set_ylabel(ylabel)
        ax.set_title(title, color=FIG_INK, fontsize=13)
        if ax.get_legend_handles_labels()[0]:
            leg = ax.legend(frameon=False, fontsize=9)
            for t in leg.get_texts():
                t.set_color(FIG_INK)
        else:
            ax.text(0.5, 0.5, "no results yet", transform=ax.transAxes, ha="center", va="center", color=FIG_INK)
    fig.tight_layout()
    if drawn:
        _fig_save(plt, fig, path)
    else:
        plt.close(fig)
    return drawn


def _figure(fn, *args):
    try:
        return fn(*args)
    except ImportError:
        print("matplotlib not available: figures skipped", file=sys.stderr)
        return False


def all_runs_section(runs, systems, notes):
    """Per machine: every (system, kind/orbitals/precision) at its best walker count, with the memory peaks."""
    lines = ["## All jQMC runs (best walker count)", "",
             "Throughput in walker-steps/s per node (step = MCMC measurement step or GFMC branching step). Memory: "
             "peak host RSS / peak device memory, GB, max over ranks.", ""]
    for machine in sorted(runs):
        lines += [f"### {machine}", "",
                  "| System | kind / orbitals / precision | walkers per rank | ranks | throughput | t(1 mHa) (node · h) "
                  "| E (Ha) | RSS (GB) | device (GB) |", "|---|---|---|---|---|---|---|---|---|"]
        keys = sorted({k for r in runs[machine] for s in r["systems"].values() for k in s if k != "Ne"})
        for sysname, _lab, _ne in systems:
            for key in keys:
                note = status(runs[machine], sysname, key)
                if note:
                    lines.append(f"| {sysname} | {key} | {note_cell(notes, note)} | | | | | | |")
                    continue
                bp = best_point(runs[machine], sysname, key)
                if not bp:
                    continue
                pt = _best_raw(runs[machine], sysname, key)
                lines.append(f"| {sysname} | {key} | {bp['nw']} | {bp['nproc']} | {bp['thr']:.4g} | {fmt_h(bp['t'])} | "
                             f"{fmt_pm(bp['E'], bp['dE'])} | {_gb(pt.get('rss_peak_gb'))} | "
                             f"{_gb(pt.get('device_peak_gb'))} |")
        lines.append("")
    return lines


def _best_raw(runs, system, key):
    """The raw by_nw entry at the best walker count of the first run that has one."""
    for r in runs:
        e = r["systems"].get(system, {}).get(key)
        if e and e.get("best_nw") is not None:
            return e["by_nw"][str(e["best_nw"])]
    return {}


def _ms(v):
    return NA if v is None else (f"{v:,.0f}" if v >= 100 else f"{v:.3g}")


def _gb(v):
    return NA if v is None else f"{v:.3g}"


def _machine_label(m):
    return f"{m} ({LAYOUT[m]})" if m in LAYOUT else m


def page_energies(case, root, figdir):
    """Cases 02 (ice) and 03 (silicon): time to 1 mHa, GPU sweeps, derivative cost, all runs; per machine."""
    meta = BENCHMARK[case]
    systems, orbitals = meta["systems"], meta["orbitals"]
    jid, runs = campaign(case, root)
    machines = [m for m in BENCH_MACHINES["cpu"] + BENCH_MACHINES["gpu"]]
    gpu_m = BENCH_MACHINES["gpu"][0]
    multi = len(systems) > 1
    notes = []
    lines = [f"# {meta['title']}", "",
             "Time to solution, GPU throughput and the cost of the derivatives of jQMC for this periodic case. Every "
             "run has a fixed length (`data/benchmark/" + case + "/run_benchmark.py`). The time to reach σ(E) = 1 mHa "
             "is projected from each run as t = (σ / 1 mHa)² · t_net · N_net / N_total. On the GPU node the walkers "
             "per GPU are swept and the count with the largest throughput is used. Times are per node: "
             + "; ".join(f"{m}: {GPU_NODE.get(m, 'one node')}" for m in machines)
             + ". CPU and GPU nodes are different hardware and are not compared with each other.", ""]
    if not runs:
        return "\n".join(lines + ["⏳ No jQMC results yet.", ""])
    lines += [f"jQMC campaign `{jid}`, runs: " + ", ".join(f"{m} × {len(r)}" for m, r in sorted(runs.items())) + ".",
              ""]

    def t_cell(m, sysname, key):
        note = status(runs.get(m, []), sysname, key)
        if note:
            return note_cell(notes, note)
        bp = best_point(runs.get(m, []), sysname, key)
        return fmt_h(bp["t"]) if bp else NA

    lines += ["## Time to σ(E) = 1 mHa", ""]
    for m in machines:
        lines += [f"### {_machine_label(m)}", ""]
        if multi:
            panels = []
            for kind, title in ENERGY_KINDS:
                series = []
                for orb, color, marker in zip(orbitals, SERIES4, ("o", "s")):
                    for suf, prec in PRECS:
                        pts = []
                        for sysname, _l, ne in systems:
                            bp = best_point(runs.get(m, []), sysname, f"{kind}/{orb}{suf}")
                            pts.append((ne, bp["t"] / 3600 if bp and bp["t"] else None))
                        series.append(((f"{orb} / {prec}", color, marker, "-" if not suf else "--"), pts))
                panels.append((title, series))
            name = f"{case}_time_to_1mHa_{m}.png"
            if _figure(figure_ne_lines, panels, "time to σ(E) = 1 mHa (node · hours)", os.path.join(figdir, name)):
                lines += [f"![time to 1 mHa, {m}](figures/{name})", ""]
        else:
            sysname, _l, ne = systems[0]
            series = []
            for orb, color in zip(orbitals, SERIES4):
                for suf, prec in PRECS:
                    ys = []
                    for kind, _t in ENERGY_KINDS:
                        bp = best_point(runs.get(m, []), sysname, f"{kind}/{orb}{suf}")
                        ys.append(bp["t"] / 3600 if bp and bp["t"] else None)
                    series.append(((f"{orb} / {prec}", color, "//" if suf else None), ys))
            panels = [(f"{sysname} ($N_e$ = {ne})", [t for _k, t in ENERGY_KINDS], series)]
            name = f"{case}_time_to_1mHa_{m}.png"
            if _figure(figure_grouped_bars, panels, "time to σ(E) = 1 mHa (node · hours)", os.path.join(figdir, name)):
                lines += [f"![time to 1 mHa, {m}](figures/{name})", ""]
        cols = [(kind, title, orb, suf, prec) for kind, title in ENERGY_KINDS for orb in orbitals for suf, prec in PRECS]
        lines += ["| System | N_e | " + " | ".join(f"{t} {o} {p}" for _k, t, o, _s, p in cols) + " |",
                  "|---|---|" + "---|" * len(cols)]
        for sysname, _l, ne in systems:
            lines.append(f"| {sysname} | {ne} | "
                         + " | ".join(t_cell(m, sysname, f"{k}/{o}{s}") for k, _t, o, s, _p in cols) + " |")
        lines += ["", "node · hours to σ(E) = 1 mHa.", ""]

    lines += ["## GPU throughput vs walkers per GPU", "",
              f"{gpu_m}: {GPU_NODE.get(gpu_m, 'one node')}. Throughput = steps × walkers / net time, per GPU. "
              "× marks a walker count whose run failed (reason in *Failed runs* below).", ""]
    groups = [("Energies", "energies", [(k, t, KIND_YLABEL[k]) for k, t in ENERGY_KINDS])]
    groups += [(heading, tag, [(k, label, KIND_YLABEL[base]) for k, base, label in ks])
               for heading, tag, ks in DERIV_GROUPS_PBC]
    for heading, tag, kinds in groups:
        name = f"{case}_sweep_{tag}.png"
        made = _figure(figure_sweep, runs.get(gpu_m, []), systems, kinds, orbitals, os.path.join(figdir, name))
        lines += [f"### {heading}", "", f"![{heading}](figures/{name})" if made else "⏳ No GPU sweep yet.", ""]

    lines += ["## Cost of the derivatives", "",
              "Each derivative run is the plain run with the derivatives added (same walkers and decorrelation steps, "
              "fixed length). Cost = throughput of the plain run / throughput of the derivative run, both at the "
              "derivative run's walker count (GPU: its best walker count); 1 = free. Full precision. Atomic forces, "
              "parameter derivatives and the stress tensor are shown separately.", ""]
    for heading, tag, kinds in DERIV_GROUPS_PBC:
        lines += [f"### {heading}", ""]
        if multi:
            panels = []
            for m in machines:
                series = []
                for (kind, base, label), color in zip(kinds, SERIES4):
                    for orb, marker, ls in zip(orbitals, ("o", "s"), ("-", "--")):
                        pts = [(ne, cost_ratio(runs.get(m, []), sysname, kind, base, orb)) for sysname, _l, ne in systems]
                        series.append(((f"{label}, {orb}", color, marker, ls), pts))
                panels.append((_machine_label(m), series))
            name = f"{case}_cost_{tag}.png"
            if _figure(figure_ne_lines, panels, "cost relative to the run without derivatives", os.path.join(figdir, name),
                       False):
                lines += [f"![{heading}](figures/{name})", ""]
        else:
            sysname = systems[0][0]
            panels = [(_machine_label(m), [label for _k, _b, label in kinds],
                       [((orb, color, None), [cost_ratio(runs.get(m, []), sysname, kind, base, orb)
                                              for kind, base, _label in kinds])
                        for orb, color in zip(orbitals, SERIES4)]) for m in machines]
            name = f"{case}_cost_{tag}.png"
            if _figure(figure_grouped_bars, panels, "cost relative to the run without derivatives",
                       os.path.join(figdir, name), True):
                lines += [f"![{heading}](figures/{name})", ""]
        cols = [(m, kind, base, label, orb) for m in machines for kind, base, label in kinds for orb in orbitals]
        lines += ["| System | N_e | " + " | ".join(f"{m}: {label}, {orb}" for m, _k, _b, label, orb in cols) + " |",
                  "|---|---|" + "---|" * len(cols)]
        for sysname, _l, ne in systems:
            cells = []
            for m, kind, base, _label, orb in cols:
                note = status(runs.get(m, []), sysname, f"{kind}/{orb}")
                v = None if note else cost_ratio(runs.get(m, []), sysname, kind, base, orb)
                cells.append(note_cell(notes, note) if note else (f"{v:.2f}" if v else NA))
            lines.append(f"| {sysname} | {ne} | " + " | ".join(cells) + " |")
        lines += ["", "Cost relative to the run without derivatives (×).", ""]

    lines += all_runs_section(runs, systems, notes)
    if notes:
        lines += ["### Notes", ""] + notes_footer(notes)
    vers = sorted({jqmc_label(r.get("version"), r.get("git_hash")) for rs in runs.values() for r in rs})
    if vers:
        lines += [f"jQMC: {', '.join(vers)}.", ""]
    lines += environment_section(jid, sorted(runs), root)
    return "\n".join(lines)


def figure_opt_parts(rows, path, title):
    """Stacked horizontal bars: ms per optimization step split into OPT_PARTS, one bar per (system, params, kind)."""
    plt, fig, axes = _axes(1, width=9.0, height=max(3.0, 0.42 * len(rows) + 1.2))
    ax = axes[0]
    labels = [r[0] for r in rows]
    left = [0.0] * len(rows)
    for (part, plabel), color in zip(OPT_PARTS, SERIES4):
        vals = [(r[1].get(part) or 0.0) / 1e3 for r in rows]
        ax.barh(range(len(rows)), vals, left=left, color=color, edgecolor=FIG_SURFACE, linewidth=1.0, label=plabel)
        left = [a + b for a, b in zip(left, vals)]
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(labels, fontsize=10)
    ax.invert_yaxis()
    ax.set_xlabel("seconds per optimization step")
    ax.set_title(title, color=FIG_INK, fontsize=13)
    leg = ax.legend(frameon=False, fontsize=10, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=len(OPT_PARTS))
    for t in leg.get_texts():
        t.set_color(FIG_INK)
    fig.tight_layout()
    _fig_save(plt, fig, path)
    return True


def page_optimizer(case, root, figdir):
    """Case 04: time per VMC optimization step (SR, LM, LM full), split into its parts; per machine."""
    meta = BENCHMARK[case]
    systems, orbitals = meta["systems"], meta["orbitals"]
    jid, runs = campaign(case, root)
    machines = [m for m in BENCH_MACHINES["cpu"] + BENCH_MACHINES["gpu"]]
    notes = []
    lines = [f"# {meta['title']}", "",
             "Time per VMC optimization step of the SR, LM and LM (full) optimizers. jQMC prints the time of each "
             "part of an optimization step: sampling (MCMC with d ln Ψ/dc, and dE_L/dc for LM), gF (the generalized "
             "forces), the optimizer (SR solve or LM eigenproblem) and the parameter update. The headline time is "
             "gF + optimizer + parameter update; sampling scales with the number of MCMC steps and is shown "
             "separately. On the GPU node the walkers per GPU are swept and the count with the smallest headline "
             "time is used. Times are per node: " + "; ".join(f"{m}: {GPU_NODE.get(m, 'one node')}" for m in machines)
             + ". CPU and GPU nodes are not compared with each other.", ""]
    if not runs:
        return "\n".join(lines + ["⏳ No jQMC results yet.", ""])
    lines += [f"jQMC campaign `{jid}`, runs: " + ", ".join(f"{m} × {len(r)}" for m, r in sorted(runs.items())) + ".",
              ""]
    for m in machines:
        rs = runs.get(m, [])
        lines += [f"## {_machine_label(m)}", ""]
        if not rs:
            lines += ["⏳ No results yet.", ""]
            continue
        bars = []
        table = ["| System | parameters | optimizer | precision | walkers per rank | N_params | "
                 + " | ".join(f"{pl} (ms)" for _p, pl in OPT_PARTS) + " | headline (ms) | SR solve | RSS (GB) | "
                 "device (GB) |", "|---|---|---|---|---|---|" + "---|" * len(OPT_PARTS) + "---|---|---|---|"]
        for sysname, _l, _ne in systems:
            for orb in orbitals:
                for kind, klabel in OPT_KINDS:
                    for suf, prec in PRECS:
                        key = f"{kind}/{orb}{suf}"
                        note = status(rs, sysname, key)
                        if note:
                            table.append(f"| {sysname} | {orb} | {klabel} | {prec} | {note_cell(notes, note)} |"
                                         + " |" * (len(OPT_PARTS) + 5))
                            continue
                        pt = _best_raw(rs, sysname, key)
                        if not pt:
                            continue
                        opt = pt.get("opt_ms_per_step") or {}
                        sr = "; ".join(f"{s['method']} {s['iterations']} it" + ("" if s["converged"] else " (not conv.)")
                                       for s in pt.get("sr_solves") or []) or NA
                        parts = [_ms(opt.get(p)) for p, _ in OPT_PARTS]
                        head = _ms(pt.get("opt_ms"))
                        table.append(f"| {sysname} | {orb} | {klabel} | {prec} | {pt['nw_per_proc']} | "
                                     f"{pt.get('n_params', NA)} | " + " | ".join(parts) + f" | {head} | {cell(sr)} | "
                                     f"{_gb(pt.get('rss_peak_gb'))} | {_gb(pt.get('device_peak_gb'))} |")
                        if not suf:
                            bars.append((f"{sysname[3:]} {orb} {klabel}", opt))
        if bars:
            name = f"{case}_opt_step_{m}.png"
            if _figure(figure_opt_parts, bars, os.path.join(figdir, name), f"{_machine_label(m)}, full precision"):
                lines += [f"![optimization step, {m}](figures/{name})", ""]
        lines += table + [""]
    gpu_m = BENCH_MACHINES["gpu"][0]
    lines += ["## GPU optimization step vs walkers per GPU", "",
              f"{gpu_m}: {GPU_NODE.get(gpu_m, 'one node')}. Headline time per optimization step (gF + optimizer + "
              "parameter update, lower is faster). × marks a walker count whose run failed (reason in *Failed runs* "
              "below).", ""]
    name = f"{case}_sweep_optimizers.png"
    made = _figure(figure_sweep, runs.get(gpu_m, []), systems,
                   [(k, label, "ms per optimization step") for k, label in OPT_KINDS], orbitals,
                   os.path.join(figdir, name), "opt_ms")
    lines += [f"![optimizers]({'figures/' + name})" if made else "⏳ No GPU sweep yet.", ""]
    if notes:
        lines += ["### Notes", ""] + notes_footer(notes)
    vers = sorted({jqmc_label(r.get("version"), r.get("git_hash")) for rs in runs.values() for r in rs})
    if vers:
        lines += [f"jQMC: {', '.join(vers)}.", ""]
    lines += environment_section(jid, sorted(runs), root)
    return "\n".join(lines)


PAGES = (("01_water_clusters", page_01), ("02_ice", page_energies), ("03_silicon", page_energies),
         ("04_naphthalene_aspirin", page_optimizer))


def write_benchmark_pages(doc_dir, root):
    bdir = os.path.join(doc_dir, "benchmark")
    figdir = os.path.join(bdir, "figures")
    os.makedirs(figdir, exist_ok=True)
    for case, fn in PAGES:
        _jid, runs = campaign(case, root)
        with open(os.path.join(bdir, f"{case}.md"), "w") as f:
            f.write(with_structures(fn(case, root, figdir), doc_dir, "benchmark", case) + "\n"
                    + "\n".join(failures_section(runs)))
    with open(os.path.join(bdir, "index.md"), "w") as f:
        f.write("# Benchmark\n\nSpeed and memory of the main QMC calculations on CPU and GPU nodes, for each jQMC "
                "version.\n\n```{toctree}\n:maxdepth: 1\n\n" + "\n".join(c for c, _ in PAGES) + "\n```\n")
