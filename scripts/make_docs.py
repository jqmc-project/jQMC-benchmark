#!/usr/bin/env python3
"""Render the validation pages of the documentation site (doc/) from results/ and scripts/suite.py.

doc/conf.py calls write_pages() at every Sphinx build, so the pages cannot drift from the results JSON; the
generated files (doc/validation/, doc/machines.md) are not tracked. Pass/fail, number formats and version labels
come from make_readme.py, so README.md and the site judge every entry in the same way.

    python scripts/make_docs.py            write the pages into doc/ (what doc/conf.py does)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_readme import (  # noqa: E402
    MACHINES, NA, ROOT, SPIN_HEADER, SPIN_KINDS, figure_lrdmc, figure_pes, figure_title, fmt_pm, jqmc_label, judge, latest_validation,
    spin_label,
)
from suite import VALIDATION, validation_rows  # noqa: E402

DEVICES = (("cpu", "CPU"), ("gpu", "GPU"))


def cell(text):
    """A Markdown table cell: no line breaks, literal pipes."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def ref_cell(en):
    if not en or en.get("ref_energy") is None:
        return NA
    if en.get("ref_energy_error"):
        return fmt_pm(en["ref_energy"], en["ref_energy_error"])
    return f"{en['ref_energy']:.6f}"


def value_cell(en):
    if not en or en.get("status") != "completed" or en.get("energy") is None:
        return NA
    return fmt_pm(en["energy"], en.get("energy_error"))


def version_cell(en):
    if not en or not (en.get("version") or en.get("git_hash")):
        return NA
    return jqmc_label(en["version"], en.get("git_hash"))


FIGURE_CHECKS = ("06_LRDMC_jastrow_independence", "07_PES_force", "08_comparison_mixed_and_full")


def figure_pair(check, ent, path):
    """Check 08: ΔE = mixed − full (mHa) per system with the combined 1σ, CPU and GPU side by side."""
    import math
    from make_readme import FIG_FONT, FIG_INK, FIG_MUTED, FIG_SERIES, FIG_SURFACE, _fig_axes, _fig_save
    rows = list(validation_rows(check))
    series = []
    for (device, label), color, marker, shift in zip(DEVICES, FIG_SERIES, ("o", "s"), (-0.12, 0.12)):
        pts = []
        for i, (system, variant) in enumerate(rows):
            en = ent.get((system, variant, device))
            if en and en.get("status") == "completed" and None not in (en.get("energy"), en.get("ref_energy")):
                d = (en["energy"] - en["ref_energy"]) * 1e3
                s = math.hypot(en.get("energy_error") or 0.0, en.get("ref_energy_error") or 0.0) * 1e3
                pts.append((i + shift, d, s))
        if pts:
            series.append((label, color, marker, pts))
    if not series:
        return False
    plt, fig, (ax,) = _fig_axes()
    fig.subplots_adjust(bottom=0.3)
    for label, color, marker, pts in series:
        ax.errorbar([p[0] for p in pts], [p[1] for p in pts], yerr=[p[2] for p in pts], fmt=marker, color=color,
                    markersize=7, capsize=3, linewidth=1.2, markeredgecolor=FIG_SURFACE, markeredgewidth=1.5,
                    label=label)
    ax.axhline(0.0, color=FIG_MUTED, linewidth=0.8)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([s for s, _ in rows], rotation=60, ha="right", fontsize=FIG_FONT - 4)
    ax.minorticks_off()
    ax.set_ylabel("ΔE = mixed − full (mHa)")
    leg = ax.legend(frameon=False)
    for t in leg.get_texts():
        t.set_color(FIG_INK)
    _fig_save(plt, fig, path)
    return True


def figures(check, jid, ent, figdir):
    """Figures of checks 06 (LRDMC a -> 0), 07 (PES and force) and 08 (mixed − full), written to figdir; Markdown
    lines for them. README.md has no figures: they are on the site only."""
    kind = check["kind"]
    if check["key"] not in FIGURE_CHECKS or not jid:
        return []
    if kind == "pair":
        name = f"{check['key']}.png"
        try:
            made = figure_pair(check, ent, os.path.join(figdir, name))
        except ImportError:
            print("matplotlib / numpy not available: figures skipped", file=sys.stderr)
            return []
        return [f"![{check['key']} mixed − full]({'figures/' + name})", ""] if made else []
    rows = {}  # system -> image links, CPU then GPU, shown side by side
    for (system, variant, device), en in sorted(ent.items()):
        if kind == "lrdmc_jastrow" and en.get("status") != "completed":
            continue
        if kind == "pes_force" and variant != check["variants"][-1][0]:
            continue  # one PES figure per system and device
        name = f"{check['key']}_{system}_{device}.png"
        try:
            made = (figure_lrdmc(en, os.path.join(figdir, name)) if kind == "lrdmc_jastrow"
                    else figure_pes(en, os.path.join(figdir, name), check["fit_degree"]))
        except ImportError:
            print("matplotlib / numpy not available: figures skipped", file=sys.stderr)
            return []
        if made:
            rows.setdefault(system, []).append((en, name))
    lines = []
    for system, figs in rows.items():
        if kind == "lrdmc_jastrow":  # CPU and GPU of a system side by side
            lines += [f"### {system}", "",
                      " ".join(f'![{figure_title(en)}](figures/{name}){{width="49%"}}' for en, name in figs), ""]
        else:
            for en, name in figs:
                lines += [f"### {figure_title(en)}", "", f"![{figure_title(en)}](figures/{name})", ""]
    return lines


def summary_note(cpu, gpu):
    """The notes of the CPU and GPU entries (e.g. why one is not supported); the GPU note is labelled if it differs."""
    cn, gn = (x.get("note") or "" if x else "" for x in (cpu, gpu))
    if gn and gn != cn:
        gn = f"GPU: {gn}" if cn or cpu else gn
        return "; ".join(x for x in (cn, gn) if x)
    return cn


def check_page(check, root, figdir):
    """One page per check: what is tested, CPU and GPU side by side, then every entry of each device."""
    jid, ent = latest_validation(check["key"], root)
    quantity = check.get("ref_quantity", "E (Ha)")
    lines = [f"# {check['title']}", ""]
    if check.get("purpose"):
        lines += [f"**What is tested.** {check['purpose']}", ""]
    if not jid:
        lines += ["⏳ No results yet.", ""]
        return "\n".join(lines)
    lines += [f"Results of the jQMC campaign `{jid}`. Reference: {check['ref_label']}.", ""]

    spin = check["kind"] in SPIN_KINDS
    spin_h, spin_sep = (f" {SPIN_HEADER} |", "---|") if spin else ("", "")

    def spin_c(system):
        return f" {cell(spin_label(check['key'], system, root))} |" if spin else ""

    lines += ["## Summary", "",
              "CPU and GPU results of the same system and variant are on the same row.", "",
              f"| System |{spin_h} Variant / branch | Reference {cell(quantity)} | CPU | GPU | machine (CPU/GPU) "
              "| jQMC (CPU/GPU if they differ) | note |",
              "|---|" + spin_sep + "---|---|---|---|---|---|---|"]
    rows = list(validation_rows(check))
    for system, variant in rows:
        cpu, gpu = ent.get((system, variant, "cpu")), ent.get((system, variant, "gpu"))
        mach = "/".join((x["machine"] or NA) if x else NA for x in (cpu, gpu))
        vers = [version_cell(x) for x in (cpu, gpu)]
        known = {v for v in vers if v != NA}
        ver = known.pop() if len(known) == 1 else "/".join(vers)  # cpu/gpu when the two differ
        lines.append(f"| {cell(system)} |{spin_c(system)} {cell(variant)} | {ref_cell(cpu or gpu)} | {cell(judge(cpu))} "
                     f"| {cell(judge(gpu))} | {cell(mach)} | {cell(ver)} | {cell(summary_note(cpu, gpu))} |")
    lines.append("")

    for device, label in DEVICES:
        dev_rows = [(s, v, ent[(s, v, device)]) for s, v in rows if (s, v, device) in ent]
        if not dev_rows:
            continue
        lines += [f"## All {label} entries", "",
                  f"| System |{spin_h} Variant / branch | jQMC {cell(quantity)} | Reference | Result | machine | jQMC "
                  "| status | completed | note |",
                  "|---|" + spin_sep + "---|---|---|---|---|---|---|---|---|"]
        for system, variant, en in dev_rows:
            lines.append(f"| {cell(system)} |{spin_c(system)} {cell(variant)} | {value_cell(en)} | {ref_cell(en)} | {cell(judge(en))} "
                         f"| {cell(en.get('machine') or NA)} | {cell(version_cell(en))} | {cell(en.get('status') or NA)} "
                         f"| {cell((en.get('completed_at') or NA)[:10])} | {cell(en.get('note') or '')} |")
        lines.append("")

    fig = figures(check, jid, ent, figdir)
    if fig:
        lines += ["## Figures", "", *fig]
    used = sorted({en["machine"] for en in ent.values() if en.get("machine")})
    lines += environment_section(jid, used, root)
    return "\n".join(lines)


# ------------------------------------------------------------------ machines and software environment
# Public specifications only, from the operators' pages (SPEC_SOURCES).
SPEC_SOURCES = {
    "genkai": "https://www.cc.kyushu-u.ac.jp/scp/en/system/genkai/hardware/",
    "miyabi": "https://www.cc.u-tokyo.ac.jp/en/supercomputer/miyabi/system.php",
}
MACHINE_SPECS = {
    "genkai-c": dict(
        site="genkai", system="Genkai (Kyushu University), node group A", server="FUJITSU Server PRIMERGY CX2550 M7",
        cpu="2 × Intel Xeon Platinum 8490H (Sapphire Rapids, 60 cores, 1.90–3.50 GHz), 120 cores per node",
        memory="512 GiB DDR5-4800 (32 GiB × 8 × 2 sockets), 614.4 GB/s", gpu="—",
        interconnect="InfiniBand NDR 200 Gbps × 1 port"),
    "genkai-g": dict(
        site="genkai", system="Genkai (Kyushu University), node group B", server="FUJITSU Server PRIMERGY GX2560 M7",
        cpu="2 × Intel Xeon Platinum 8490H (Sapphire Rapids, 60 cores, 1.90–3.50 GHz)",
        memory="1024 GiB DDR5-4800 (64 GiB × 8 × 2 sockets), 614.4 GB/s",
        gpu="4 × NVIDIA H100 (Hopper), 94 GiB HBM2e each (9,584 GB/s per node); NVLink between GPUs, PCIe Gen5 x16 "
            "to the CPUs",
        interconnect="InfiniBand NDR 400 Gbps × 2 ports"),
    "miyabi-g": dict(
        site="miyabi", system="Miyabi (JCAHPC: University of Tsukuba and University of Tokyo), Miyabi-G",
        server="Supermicro ARS-111GL-DNHR-LCC",
        cpu="1 × NVIDIA Grace CPU (72 cores, 3.0 GHz) of the GH200 Grace Hopper Superchip",
        memory="120 GB (CPU), 512 GB/s", gpu="1 × NVIDIA H100 (Hopper) of the GH200, 96 GB, 4.02 TB/s; NVLink-C2C to "
                                            "the CPU (450 GB/s per direction)",
        interconnect="InfiniBand NDR 200 Gbps"),
}
ENV_FIELDS = (("python", "Python"), ("jax", "JAX"), ("jaxlib", "jaxlib"), ("jax_cuda_plugin", "JAX CUDA plugin"),
              ("numpy", "NumPy"), ("mpi4py", "mpi4py"), ("mpi_library", "MPI library"), ("rustc", "Rust (rustc)"),
              ("nvidia_driver", "NVIDIA driver"), ("os", "OS kernel"))


def load_environment(jid, machine, root=ROOT):
    """results/environment/<jid>/<machine>.json (scripts/probe_environment.py), or None."""
    path = os.path.join(root, "results", "environment", jid or "", f"{machine}.json")
    if not jid or not os.path.isfile(path):
        return None
    with open(path) as f:
        return json.load(f)


def environment_section(jid, machines, root=ROOT):
    """'Environment' section: the software versions of the jQMC build on each machine, and its hardware."""
    if not machines:
        return []
    envs = {m: load_environment(jid, m, root) for m in machines}
    lines = ["## Environment", "",
             "Hardware: see [Machines](../machines.md) (public specifications). Software of the jQMC build used:", "",
             "| | " + " | ".join(machines) + " |", "|---|" + "---|" * len(machines)]
    for key, label in ENV_FIELDS:
        vals = [(envs[m] or {}).get(key) for m in machines]
        if any(vals):
            lines.append(f"| {label} | " + " | ".join(cell(v or NA) for v in vals) + " |")
    if not any(envs.values()):
        lines.append("| (not yet recorded) | " + " | ".join(NA for _ in machines) + " |")
    lines.append("")
    return lines


def machines_page():
    lines = ["# Machines", "",
             "Public specifications of the machines the results were computed on, from the operators' pages: "
             + ", ".join(f"[{k.capitalize()}]({u})" for k, u in SPEC_SOURCES.items()) + ".", ""]
    for m, kind, node, use in MACHINES:
        s = MACHINE_SPECS.get(m)
        lines += [f"## {m}", "", f"Used for: {use} ({kind}). Process layout: {node}.", ""]
        if s:
            lines += ["| | |", "|---|---|",
                      *(f"| {label} | {cell(s[key])} |" for key, label in
                        (("system", "System"), ("server", "Node"), ("cpu", "CPU"), ("memory", "Memory"),
                         ("gpu", "GPU"), ("interconnect", "Interconnect"))),
                      f"| Source | {SPEC_SOURCES[s['site']]} |", ""]
    return "\n".join(lines) + "\n"


LEGEND = """Legend: ✅ within 3σ (or the criterion the row names) · ❌ outside it · ℹ️ reported, no pass criterion ·
⏳ not yet available · 🚫 result rejected (computed with a different jQMC version) · — not applicable.
"ΔE" is jQMC − reference in mHa, with the combined 1σ error in parentheses. "ref: GPU" ("ref: CPU"): judged against
the other device's reference while this device's reference run is still running."""


def with_structures(page, doc_dir, section, key):
    """The page with doc/structures/<section>/<key>.png (if there is one) under its title."""
    if not os.path.isfile(os.path.join(doc_dir, "structures", section, f"{key}.png")):
        return page
    head, _, rest = page.partition("\n")
    return f"{head}\n\n![structures of {key}](../structures/{section}/{key}.png)\n{rest}"


def write_pages(doc_dir, root=ROOT):
    """Write doc/validation/{index,<check>}.md, doc/validation/figures/ and doc/machines.md."""
    vdir = os.path.join(doc_dir, "validation")
    figdir = os.path.join(vdir, "figures")
    os.makedirs(vdir, exist_ok=True)
    index = ["# Validation", "",
             "Each check compares jQMC with an exact or independent reference and passes when the two agree within 3σ "
             "(σ² = jQMC error² + reference error²), unless the row names another criterion.", "",
             LEGEND, "", "```{toctree}", ":maxdepth: 1", ""]
    for check in VALIDATION:
        with open(os.path.join(vdir, f"{check['key']}.md"), "w") as f:
            f.write(with_structures(check_page(check, root, figdir), doc_dir, "validation", check["key"]) + "\n")
        index.append(check["key"])
    index += ["```", ""]
    with open(os.path.join(vdir, "index.md"), "w") as f:
        f.write("\n".join(index))
    with open(os.path.join(doc_dir, "machines.md"), "w") as f:
        f.write(machines_page())
    from docs_benchmark import write_benchmark_pages  # noqa: E402  (imports this module)
    write_benchmark_pages(doc_dir, root)


if __name__ == "__main__":
    write_pages(os.path.join(ROOT, "doc"))
