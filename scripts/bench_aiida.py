#!/usr/bin/env python3
"""AiiDA driver of the jQMC-benchmark benchmarks: every jqmc run is an aiida-jqmc ``JqmcRestartWorkChain``.

A case script (data/benchmark/<NN_case>/run_benchmark.py) declares its systems and run parameters as a
:class:`Case` and calls :func:`main`. For each (system, orbitals, precision, walkers per rank) this module submits

    lrdmc_tau -> mcmc -> lrdmc_bra
              -> mcmc_force, vmc_dlnpsi, vmc_deloc, lrdmc_{tau,bra}_force   (derivative benchmarks)
              -> {mcmc,lrdmc_tau,lrdmc_bra}_stress                           (periodic cases only)

lrdmc_tau (GFMC_t) measures the average number of projections between branchings. That number is the
decorrelation step count (num_mcmc_per_measurement) of every MCMC / VMC run and the projection count per
measurement of every lrdmc_bra (GFMC_n) run, whose E_scf is the MCMC energy. A calcfunction wires these values in,
so they are in the provenance graph. Every run has a fixed number of steps (no pilot, no target error), so wall
times are comparable between jQMC commits. The derivative runs do not change the stored wave function.

Site settings
    Everything site-specific (AiiDA profile, code labels, accounts, resource groups, environment) lives in the
    git-ignored local/aiida/config.toml. The AiiDA database and file repository (inputs, outputs, remote paths,
    host names) stay local and are never published: the only published result is the JSON
    results/benchmark/<case>/<JQMC_ID>/run<N>_<machine>.json (format: scripts/check_results.py).

Bookkeeping and restart
    Each work chain carries the extra ``jqmc_bench`` = {case, jqmc_id, run, machine, system, orb, precision, nw,
    kind} and is a member of the group ``jqmc-bench/benchmark/<case>/<JQMC_ID>/run<N>/<machine>``, which is what
    the collector reads. Starting the same command again skips what the group already holds (finished, running or
    waiting), so an interrupted driver is resumed by starting it again. Failed runs are reported, not resubmitted;
    with --retry-failed they are removed from the group (they stay in the database) and submitted again.
    The first run that finishes must report the jQMC commit given by --jqmc; on a mismatch nothing more is
    submitted.

Requires aiida-core >= 2.6 and aiida-jqmc, a running AiiDA daemon (``verdi daemon start``) for the profile, and,
for the fixed wave functions (:func:`fixed_hamiltonian`), the DFT outputs made in place by scripts/run_dft.py.
"""
from __future__ import annotations

import argparse
import copy
import dataclasses
import hashlib
import math
import os
import re
import sys
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from suite import BENCH_VMC_OPT, ID_RE  # noqa: E402

CONFIG = os.environ.get("JQMC_BENCH_AIIDA_CONFIG", os.path.join(ROOT, "local", "aiida", "config.toml"))
# Optional plan of the runs to submit (git-ignored, like the config): [[select]] and [[drop]] tables, see plan_filter.
PLAN = os.environ.get("JQMC_BENCH_PLAN", os.path.join(ROOT, "local", "aiida", "bench_plan.toml"))
EXTRA = "jqmc_bench"
PRECISIONS = ("full", "mixed")  # every kind is measured in both precision modes
DEFAULT_MAX_ACTIVE = 15
DEFAULT_MAX_ITERATIONS = 2  # one continuation if a job stops on max_time (as max_continuation = 1 before)


def group_label(case: str, jqmc_id: str, run: int, machine: str) -> str:
    return f"jqmc-bench/benchmark/{case}/{jqmc_id}/run{run}/{machine}"


def load_config() -> dict:
    if not os.path.isfile(CONFIG):
        sys.exit(f"{os.path.relpath(CONFIG)} not found")
    with open(CONFIG, "rb") as handle:
        return tomllib.load(handle)


def load_aiida(config: dict):
    """Select the AiiDA configuration directory and profile of the config file; return aiida.orm."""
    if config.get("aiida_path"):
        os.environ["AIIDA_PATH"] = os.path.expanduser(config["aiida_path"])
    from aiida import load_profile, orm

    load_profile(os.environ.get("AIIDA_PROFILE", config["profile"]))
    return orm


def code_label(template: str, jqmc_id: str) -> str:
    """AiiDA code label of a campaign: {hash} / {jqmc_id} in the config are replaced (one code per jQMC build)."""
    return template.format(hash=jqmc_id.split("_", 1)[1], jqmc_id=jqmc_id)


def machine_config(config: dict, machine: str) -> dict:
    machines = config.get("machines", {})
    if machine not in machines:
        sys.exit(f"machine {machine!r} is not in {os.path.relpath(CONFIG)} (have: {', '.join(machines) or 'none'})")
    return machines[machine]


# ----------------------------------------------------------------------------------------------- case definition
# Walkers per MPI rank on each machine (a list is a sweep).
STANDARD_NW = {
    "genkai-c": [120],  # 1 process x 120 rayon threads
    "genkai-c-mpi": [1],  # the same node as 120 MPI ranks x 1 rayon thread (120 walkers per node, as genkai-c)
    "genkai-g": [64, 256, 1024, 4096],  # 4 ranks, 1 per H100
    "miyabi-g": [64, 256, 1024, 4096, 8192],  # 1 rank on 1 GH200 (H2O_1 not saturated at 8192)
}
# Full GPU walker sweep (v0.2.2 paper): every GPU measurement first sweeps nw on 1 node and then uses the nw with
# the maximum throughput. A case caps it per system with Case.nw_cap.
GPU_NW_SWEEP = [2**k for k in range(2, 14)]  # 4 ... 8192
# Run lengths and LRDMC settings shared by the cases (a case overrides mcmc_dt and opt_flags).
STANDARD_PARAMS = dict(
    mcmc_num_steps=500, mcmc_dt=2.0, mcmc_num_warmup=20, mcmc_num_bin_blocks=10,
    # derivative benchmarks: fixed steps, Dt and decorrelation steps as MCMC
    deriv_num_steps=100, deriv_num_warmup=10, deriv_num_bin_blocks=10,
    sr_kwargs=dict(method="sr", delta=0.15, epsilon=0.001),
    lrdmc_deriv_num_projections=100,  # GFMC derivative benchmarks: branching steps (a, tau, collect as below)
    lrdmc_deriv_num_warmup=30,  # >= GFMC_MIN_WARMUP_STEPS (25)
    lrdmc_deriv_num_bin_blocks=10,
    lrdmc_alat=0.30, lrdmc_non_local="tmove", lrdmc_tau=0.10, lrdmc_num_projections=300, lrdmc_num_warmup=30,
    lrdmc_num_bin_blocks=20, lrdmc_num_collect=10,
)


@dataclasses.dataclass
class Case:
    """One benchmark case: what to run. ``params`` holds the run lengths and the LRDMC settings:

    mcmc_num_steps, mcmc_dt, mcmc_num_warmup, mcmc_num_bin_blocks,
    deriv_num_steps, deriv_num_warmup, deriv_num_bin_blocks, opt_flags (dict), sr_kwargs (dict),
    lrdmc_deriv_num_projections, lrdmc_deriv_num_warmup, lrdmc_deriv_num_bin_blocks,
    lrdmc_alat, lrdmc_non_local, lrdmc_tau, lrdmc_num_projections, lrdmc_num_warmup, lrdmc_num_bin_blocks,
    lrdmc_num_collect.
    """

    key: str
    periodic: bool
    systems: list[str]
    orbitals: list[str]
    nw: dict[str, list[int]]  # machine -> walkers per MPI rank (a list is a sweep)
    params: dict
    hamiltonian: object  # callable (system, orb, ctx) -> path of hamiltonian_data.h5, or an orm.SinglefileData
    vmc_opt: bool = False  # optimizer case: only the vmc_sr / vmc_lm / vmc_lm_full runs (see vmc_opt_runs)
    nw_cap: dict[str, dict[str, int]] = dataclasses.field(default_factory=dict)  # machine -> {system: max nw}


@dataclasses.dataclass
class Run:
    system: str
    orb: str
    precision: str
    nw: int
    kind: str
    parameters: dict  # jqmc TOML input without the control keys set by the plugin
    wiring: dict  # "<section>.<key>" -> [source kind, output_parameters key, "int" | "float"]

    def wiring_list(self) -> list:
        """The wiring as [section, key, source kind, output key, cast] rows (node keys cannot contain '.')."""
        return [[*target.split(".", 1), *source] for target, source in self.wiring.items()]

    @property
    def key(self) -> tuple:
        return (self.system, self.orb, self.precision, self.nw, self.kind)

    def source(self, kind: str) -> tuple:
        return (self.system, self.orb, self.precision, self.nw, kind)


def vmc_opt_runs(case: Case, system: str, orb: str, precision: str, nw: int, ranks: int) -> list[Run]:
    """One VMC optimization step per optimizer, for a fixed TOTAL sample count (params["vmc_total_samples"] =
    walkers x ranks x measurements), so that every machine solves the same-size problem. Only the optimizer timers
    are the result (opt_ms = gF + optimizer + parameter update); the Jastrow values need not be optimized.

    At large nw only a few measurements remain. The bins only give the energy error bar, not the solver input, so
    they are cut to measurements - 1 (jQMC needs more measurements than bins). An nw with fewer than 2
    measurements is skipped (no runs)."""
    p = case.params
    measurements = math.ceil(p["vmc_total_samples"] / (nw * ranks))
    if measurements < 2:
        print(f"  [skip] {system} {orb} nw={nw}: {measurements} measurement(s) of {p['vmc_total_samples']} samples")
        return []
    section = dict(num_opt_steps=1, num_mcmc_steps=p["vmc_warmup"] + measurements, Dt=p["mcmc_dt"],
                   num_mcmc_warmup_steps=p["vmc_warmup"], num_mcmc_bin_blocks=min(p["vmc_bin_blocks"], measurements - 1),
                   num_mcmc_per_measurement=p["vmc_num_mcmc_per_measurement"],
                   **p.get("opt_flags_by_orb", {}).get(orb, p["opt_flags"]))  # case 04: orb = parameter set
    optimizers = {"vmc_sr": dict(p["sr_kwargs"], use_lm=False),
                  "vmc_lm": dict(p["sr_kwargs"], use_lm=True, lm_subspace_dim=p["lm_subspace_dim"]),
                  "vmc_lm_full": dict(p["sr_kwargs"], use_lm=True, lm_subspace_dim=-1)}
    return [Run(system, orb, precision, nw, kind, {
        "control": {"job_type": "vmc", "number_of_walkers": nw, "verbosity": "high"},
        "vmc": dict(section, optimizer_kwargs=kwargs), "precision": {"mode": precision}}, {})
        for kind, kwargs in optimizers.items()]


def benchmark_runs(case: Case, system: str, orb: str, precision: str, nw: int) -> list[Run]:
    """The runs of one (system, orbitals, precision, walkers): the DAG of the module docstring."""
    p = case.params
    runs = []

    def add(kind, job_type, section, wiring=None):
        parameters = {
            "control": {"job_type": job_type, "number_of_walkers": nw, "verbosity": "high"},
            job_type: section,
            "precision": {"mode": precision},
        }
        runs.append(Run(system, orb, precision, nw, kind, parameters, wiring or {}))

    nmpm = ["lrdmc_tau", "avg_num_projections", "int"]
    e_scf = ["mcmc", "energy", "float"]
    lrdmc = dict(alat=p["lrdmc_alat"], non_local_move=p["lrdmc_non_local"], num_gfmc_warmup_steps=p["lrdmc_num_warmup"],
                 num_gfmc_bin_blocks=p["lrdmc_num_bin_blocks"], num_gfmc_collect_steps=p["lrdmc_num_collect"])
    add("lrdmc_tau", "lrdmc-tau", dict(num_mcmc_steps=p["lrdmc_num_projections"], tau=p["lrdmc_tau"], **lrdmc))
    add("mcmc", "mcmc", dict(num_mcmc_steps=p["mcmc_num_steps"], Dt=p["mcmc_dt"], num_mcmc_warmup_steps=p["mcmc_num_warmup"],
                             num_mcmc_bin_blocks=p["mcmc_num_bin_blocks"]), {"mcmc.num_mcmc_per_measurement": nmpm})
    add("lrdmc_bra", "lrdmc-bra", dict(num_mcmc_steps=p["lrdmc_num_projections"], **lrdmc),
        {"lrdmc-bra.num_mcmc_per_measurement": nmpm, "lrdmc-bra.E_scf": e_scf})
    # derivative benchmarks
    gfmc_deriv = dict(lrdmc, num_mcmc_steps=p["lrdmc_deriv_num_projections"], num_gfmc_warmup_steps=p["lrdmc_deriv_num_warmup"],
                      num_gfmc_bin_blocks=p["lrdmc_deriv_num_bin_blocks"])
    for what, flag in (("force", "atomic_force"), ("stress", "compute_stress")):
        if what == "stress" and not case.periodic:
            continue
        add(f"lrdmc_tau_{what}", "lrdmc-tau", dict(gfmc_deriv, tau=p["lrdmc_tau"], **{flag: True}))
        add(f"lrdmc_bra_{what}", "lrdmc-bra", dict(gfmc_deriv, **{flag: True}),
            {"lrdmc-bra.num_mcmc_per_measurement": nmpm, "lrdmc-bra.E_scf": e_scf})
    deriv = dict(num_mcmc_steps=p["deriv_num_steps"], Dt=p["mcmc_dt"], num_mcmc_warmup_steps=p["deriv_num_warmup"],
                 num_mcmc_bin_blocks=p["deriv_num_bin_blocks"])
    add("mcmc_force", "mcmc", dict(deriv, atomic_force=True), {"mcmc.num_mcmc_per_measurement": nmpm})
    if case.periodic:
        add("mcmc_stress", "mcmc", dict(deriv, compute_stress=True), {"mcmc.num_mcmc_per_measurement": nmpm})
    for kind, use_lm in (("vmc_dlnpsi", False), ("vmc_deloc", True)):
        add(kind, "vmc", dict(deriv, num_opt_steps=1, optimizer_kwargs=dict(p["sr_kwargs"], use_lm=use_lm), **p["opt_flags"]),
            {"vmc.num_mcmc_per_measurement": nmpm})
    return runs


# ----------------------------------------------------------------------------------------------- AiiDA helpers
def _calcfunctions():
    from aiida import orm
    from aiida.engine import calcfunction

    @calcfunction
    def wired_parameters(parameters, wiring, **sources):  # Dict nodes (no type hints: postponed annotations)
        """``parameters`` with values taken from upstream results (e.g. num_mcmc_per_measurement, E_scf)."""
        result = parameters.get_dict()
        for section, name, source, key, cast in wiring.get_list():
            value = sources[source][key]
            if value is None:
                raise ValueError(f"{source} reported no {key}")
            result[section][name] = int(round(float(value))) if cast == "int" else float(value)
        return orm.Dict(result)

    @calcfunction
    def injected_jastrow(jastrow, hamiltonian):  # SinglefileData nodes
        """``hamiltonian`` with the Jastrow factor of ``jastrow`` (scripts/transplant_jastrow.py inject)."""
        import tempfile

        from transplant_jastrow import inject

        with tempfile.TemporaryDirectory() as tmp, jastrow.as_path() as jas, hamiltonian.as_path() as ham:
            out = os.path.join(tmp, "hamiltonian_data.h5")
            inject(str(jas), str(ham), out)
            return orm.SinglefileData(out, filename="hamiltonian_data.h5")

    return wired_parameters, injected_jastrow


def fixed_hamiltonian(case: str, system: str, orb: str, jqmc_id: str, code, tool_options: dict, command: str,
                      options: dict, jastrow: str, input_file: str | None = None, qe_dir: str | None = None,
                      save: str | None = None):
    """The fixed wave function (``system``, ``orb``) of a benchmark, as a stored SinglefileData.

    The Hamiltonians are not kept in the repository: the DFT output of the repository's inputs (made in place by
    scripts/run_dft.py) is converted by ``jqmc-tool <command>`` with ``options`` (aiida-jqmc ``jqmc.tool`` on
    ``code``), either of the file ``input_file`` (a TREXIO file) or of the QE save directory ``save`` in
    ``qe_dir`` (linked as ``pw/``, so the tool computer must see it). The stored optimized Jastrow factor
    ``jastrow`` (JSON, scripts/transplant_jastrow.py) then replaces the converter's one, in a calcfunction. The result
    is built once per jQMC ID and kept in the group ``jqmc-bench/benchmark/<case>/<ID>/hamiltonians``, which every
    run, machine and validation 08 reuse.
    """
    from aiida import orm
    from aiida.engine import run_get_node
    from aiida.plugins import CalculationFactory

    tag = {"system": system, "orb": orb}
    group, _ = orm.Group.collection.get_or_create(label=f"jqmc-bench/benchmark/{case}/{jqmc_id}/hamiltonians")
    for node in group.nodes:
        if node.base.extras.get("jqmc_bench_hamiltonian", None) == tag:
            return node
    builder = CalculationFactory("jqmc.tool").get_builder()
    builder.code = code
    builder.command = orm.Str(command)
    builder.options = orm.Dict(options)
    if input_file is not None:
        if not os.path.isfile(input_file):
            sys.exit(f"{input_file} is missing: python scripts/run_dft.py {os.path.dirname(input_file)}")
        builder.input_file = file_node(input_file)
    else:
        if not os.path.isdir(os.path.join(qe_dir, save)):
            sys.exit(f"{os.path.join(qe_dir, save)} is missing: python scripts/run_dft.py {qe_dir}")
        builder.parent_folders = {"pw": orm.RemoteData(computer=code.computer, remote_path=os.path.abspath(qe_dir)).store()}
        builder.save_path = orm.Str(save)
    builder.metadata.options = copy.deepcopy(tool_options)
    builder.metadata.label = f"fixed-wf-{case}-{system}-{orb}"
    print(f"  building the fixed {system} {orb} Hamiltonian (jqmc-tool {command}, then the stored Jastrow)", flush=True)
    _, tool = run_get_node(builder)
    if not tool.is_finished_ok:
        sys.exit(f"{system} {orb}: jqmc-tool {command} failed <{tool.pk}> [{tool.exit_status}] {tool.exit_message}")
    _, injected_jastrow = _calcfunctions()
    node = injected_jastrow(file_node(jastrow), tool.outputs.output_hamiltonian)
    node.base.extras.set("jqmc_bench_hamiltonian", tag)
    group.add_nodes([node])
    return node


def file_node(path: str):
    """Stored SinglefileData of a local file, reused when the same content was stored before (sha256 extra)."""
    from aiida import orm

    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 24), b""):
            digest.update(block)
    digest = digest.hexdigest()
    qb = orm.QueryBuilder().append(orm.SinglefileData, filters={"extras.jqmc_bench_sha256": digest})
    found = qb.first(flat=True)
    if found is not None:
        return found
    node = orm.SinglefileData(path, filename=os.path.basename(path)).store()
    node.base.extras.set("jqmc_bench_sha256", digest)
    return node


@dataclasses.dataclass
class Context:
    """What a case's hamiltonian() callable may use: the config, the machine, the campaign."""

    config: dict
    machine: str
    case: str
    jqmc_id: str


# ----------------------------------------------------------------------------------------------- plan
def load_plan(path: str = PLAN) -> dict:
    """The plan file, or no plan (every run of the case is submitted) when there is none."""
    if not os.path.isfile(path):
        return {}
    with open(path, "rb") as f:
        return tomllib.load(f)


def _rule_applies(rule: dict, case: str, machine: str, r) -> bool:
    return (rule.get("case", case) == case and rule.get("machine", machine) == machine
            and r.kind in rule.get("kinds", [r.kind]) and r.precision in rule.get("precisions", [r.precision])
            and r.system in rule.get("systems", [r.system]))


def plan_filter(runs: list, case: str, machine: str, plan: dict) -> list:
    """Keep the runs the plan allows. A [[select]] rule (case, machine, kinds, precisions, systems: which runs it covers)
    keeps of those only the given orbitals and the walker counts in [nw_min, nw_max], and with dense / every thins each
    walker sweep (see thin); a [[drop]] rule removes the
    runs that match all of its fields (case, machine, kind, system, orb, precision, nw; a list matches any of its
    values)."""
    def selected(r):
        for rule in plan.get("select", []):
            if not _rule_applies(rule, case, machine, r):
                continue
            if r.orb not in rule.get("orbitals", [r.orb]):
                return False
            if not rule.get("nw_min", r.nw) <= r.nw <= rule.get("nw_max", r.nw):
                return False
        return True

    def dropped(r):
        fields = dict(case=case, machine=machine, kind=r.kind, system=r.system, orb=r.orb, precision=r.precision,
                      nw=r.nw)
        return any(all(fields[k] in (v if isinstance(v, list) else [v]) for k, v in rule.items())
                   for rule in plan.get("drop", []))

    runs = [r for r in runs if selected(r) and not dropped(r)]
    # thinning: of each walker sweep a rule covers, keep the `dense` largest walker counts, then every `every`-th
    for rule in (x for x in plan.get("select", []) if "dense" in x):
        sweeps = {}
        for r in runs:
            if _rule_applies(rule, case, machine, r):
                sweeps.setdefault((r.system, r.orb, r.precision, r.kind), set()).add(r.nw)
        keep = {key: thin(nws, rule["dense"], rule["every"]) for key, nws in sweeps.items()}
        runs = [r for r in runs if (r.system, r.orb, r.precision, r.kind) not in keep
                or r.nw in keep[(r.system, r.orb, r.precision, r.kind)]]
    return runs


def thin(walkers, dense: int, every: int) -> set:
    """The `dense` largest walker counts of a sweep, then every `every`-th of the smaller ones."""
    w = sorted(walkers, reverse=True)
    return set(w[:dense]) | set(w[dense - 1::every])


# ----------------------------------------------------------------------------------------------- driver
def launch(case: Case, machine: str, run: int, jqmc_id: str, systems: list[str], dry_run: bool, retry_failed: bool,
           poll: int, skip_kinds: tuple = (), kinds: tuple = (), nw_only: tuple = (), orbs: tuple = (),
           precisions: tuple = ()) -> int:
    config = load_config()
    mcfg = machine_config(config, machine)
    walkers = case.nw.get(machine) or mcfg.get("nw")  # a machine outside the suite (e.g. a test cluster) sets nw itself
    if not walkers:
        sys.exit(f"{case.key} defines no walker counts for {machine!r} (have: {', '.join(case.nw)}); or set nw in the config")
    if nw_only:
        walkers = list(nw_only)
    cap = case.nw_cap.get(machine, {})
    runs = []
    for system in systems:
        for orb in (o for o in case.orbitals if not orbs or o in orbs):
            for precision in (p for p in PRECISIONS if not precisions or p in precisions):
                for nw in (n for n in walkers if n <= cap.get(system, n)):
                    if case.vmc_opt:
                        resources = mcfg["options"]["resources"]
                        ranks = resources.get("num_machines", 1) * resources.get("num_mpiprocs_per_machine", 1)
                        runs.extend(vmc_opt_runs(case, system, orb, precision, nw, ranks))
                    else:
                        runs.extend(benchmark_runs(case, system, orb, precision, nw))
    runs = plan_filter(runs, case.key, machine, load_plan())
    if skip_kinds:  # case 04 only: its runs are independent (no upstream run to lose)
        runs = [r for r in runs if r.kind not in skip_kinds]
    if kinds:  # a selected run must find its upstream runs in the group already (or be selected with them)
        unknown = set(kinds) - {r.kind for r in runs}
        if unknown:
            sys.exit(f"unknown kinds {sorted(unknown)}; {case.key} has {sorted({r.kind for r in runs})}")
        runs = [r for r in runs if r.kind in kinds]
    label = group_label(case.key, jqmc_id, run, machine)
    print(f"{case.key} on {machine}: {len(runs)} runs, nw = {walkers}, group {label}")
    if dry_run:
        first = [r for r in runs if (r.system, r.orb, r.precision, r.nw) == (runs[0].system, runs[0].orb, "full", runs[0].nw)]
        for r in first:
            print(f"  {r.kind:18s} {r.parameters} wiring={r.wiring}")
        return 0

    orm = load_aiida(config)
    from aiida.plugins import WorkflowFactory

    from aiida_dag import Step, check_aiida_ready
    from aiida_dag import run as run_dag

    check_aiida_ready()
    workchain = WorkflowFactory("jqmc.restart")
    wired_parameters, _ = _calcfunctions()
    code_name = code_label(mcfg["code"], jqmc_id)
    orm.load_code(code_name)  # fails early on a missing code
    ctx = Context(config, machine, case.key, jqmc_id)
    hamiltonians = {}  # (system, orb) -> pk; only pks are kept across the polling loop
    for r in runs:  # every input first (fails early on a missing file; rebuild steps run here)
        if (r.system, r.orb) not in hamiltonians:
            source = case.hamiltonian(r.system, r.orb, ctx)
            node = source if isinstance(source, orm.SinglefileData) else file_node(source)
            hamiltonians[(r.system, r.orb)] = node.pk

    def meta(key):
        return dict(zip(("system", "orb", "precision", "nw", "kind"), key))

    def builder_of(r):
        def build(upstream):
            parameters = orm.Dict(r.parameters)
            if r.wiring:
                parameters = wired_parameters(parameters, orm.List(r.wiring_list()),
                                              **{kind: node.outputs.output_parameters for kind, node in upstream.items()})
            builder = workchain.get_builder()
            builder.jqmc.code = orm.load_code(code_name)
            builder.jqmc.parameters = parameters
            builder.jqmc.hamiltonian = orm.load_node(hamiltonians[(r.system, r.orb)])
            builder.jqmc.metadata.options = copy.deepcopy(mcfg["options"])
            builder.max_iterations = orm.Int(mcfg.get("max_iterations", DEFAULT_MAX_ITERATIONS))
            return builder
        return build

    steps = [Step(meta=meta(r.key), build=builder_of(r), label=f"{r.kind}-{r.system}-{r.orb}-{machine}-{r.precision}-nw{r.nw}",
                  needs={kind: meta(r.source(kind)) for kind in {source for source, _, _ in r.wiring.values()}})
             for r in runs]
    return run_dag(steps, label, dict(case=case.key, jqmc_id=jqmc_id, run=run, machine=machine),
                   int(mcfg.get("max_active_bench", DEFAULT_MAX_ACTIVE)), jqmc_id, poll, retry_failed)


def main(case: Case) -> None:
    ap = argparse.ArgumentParser(description=f"jQMC-benchmark benchmark {case.key} through AiiDA (aiida-jqmc).")
    ap.add_argument("machine", help=f"machine (walker counts defined for: {', '.join(case.nw)})")
    ap.add_argument("systems", nargs="*", help=f"systems (default: all of {', '.join(case.systems)})")
    ap.add_argument("--run", type=int, required=True, help="run index within the campaign (one measurement per machine)")
    ap.add_argument("--jqmc", required=True, help="campaign ID <YYYYMMDD>_<hash> of the jQMC build behind the code")
    ap.add_argument("--dry-run", action="store_true", help="print the runs of the first system, submit nothing")
    ap.add_argument("--retry-failed", action="store_true", help="submit failed runs of the group again")
    ap.add_argument("--poll", type=int, default=60, help="seconds between status checks")
    if not case.vmc_opt:
        ap.add_argument("--kinds", default="", help="comma-separated run kinds to submit (default: all), e.g. "
                        "lrdmc_tau,mcmc,lrdmc_bra for a walker sweep; the others later reuse them from the group")
    ap.add_argument("--nw", type=int, nargs="+", default=[], help="walkers per rank to submit (default: the case's)")
    ap.add_argument("--orb", action="append", default=[], help="orbitals to submit (repeatable; default: all)")
    ap.add_argument("--precision", action="append", default=[], choices=PRECISIONS,
                    help="precision modes to submit (repeatable; default: both)")
    if case.vmc_opt:
        ap.add_argument("--skip-kind", action="append", default=[], choices=sorted(BENCH_VMC_OPT),
                        help="do not submit this optimizer (repeatable), e.g. one that cannot finish in the queue limit")
    a = ap.parse_args()
    if not re.fullmatch(ID_RE, a.jqmc):
        sys.exit(f"--jqmc must look like 20261021_a1b2c3d (commit date + short hash), got {a.jqmc!r}")
    unknown = [s for s in a.systems if s not in case.systems]
    if unknown:
        sys.exit(f"unknown systems {unknown}; {case.key} has {case.systems}")
    unknown = [o for o in a.orb if o not in case.orbitals]
    if unknown:
        sys.exit(f"unknown orbitals {unknown}; {case.key} has {case.orbitals}")
    kinds = tuple(k for k in getattr(a, "kinds", "").split(",") if k)
    sys.exit(launch(case, a.machine, a.run, a.jqmc, a.systems or case.systems, a.dry_run, a.retry_failed, a.poll,
                    tuple(getattr(a, "skip_kind", ())), kinds, tuple(a.nw), tuple(a.orb), tuple(a.precision)))
