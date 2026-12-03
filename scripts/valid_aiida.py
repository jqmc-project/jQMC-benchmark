"""Shared AiiDA helpers of the validation checks (data/validation/<NN_check>/run_validation.py).

The DFT steps are plain runs made once by hand; every jQMC step is an aiida-jqmc process:
    pyscf      plain run: scripts/run_dft.py <system dir> (its run_pyscf.py); the log is kept in the repository
               (it gives the reference energy), the TREXIO file stays there (git-ignored)
    pw.x       plain run: scripts/run_dft.py <qe dir>; the save directory stays there (git-ignored), the log is kept
    jqmc-tool  jqmc.tool (aiida-jqmc: conversions, post-processing)
    jqmc       jqmc.restart (aiida-jqmc); runs to a target error are continued from their checkpoint by this
               driver (Validation.sample), with aiida_jqmc.statistics
A check script builds :class:`aiida_dag.Step` objects with the methods of :class:`Validation` and calls
:meth:`Validation.run`. The steps go into the AiiDA group ``jqmc-bench/validation/<check>/<JQMC_ID>/<machine>``,
from which the results JSON (results/validation/<ID>/<check>.json, format: scripts/check_results.py) is made. The wave-function conversions (jqmc-tool on the [codes] tool computer)
do not depend on the QMC machine: they go once into ``jqmc-bench/validation/<check>/<JQMC_ID>/shared`` and every
machine's runs start from them, so that the CPU and GPU runs of a check validate the same wave function. The driver
of the CPU machine makes them; a GPU driver waits for them (run the CPU driver first, or at the same time). Every
jqmc run (MCMC, LRDMC, VMC) is made on each machine. The reference energies are read at collect time: pyscf from
its log in the repository, a reference branch from AiiDA.

Step metadata (the ``jqmc_bench`` extra, besides check / jqmc_id / machine; the shared steps have no machine):
    system   the suite row (``scripts/suite.py``)
    step     a name unique within the system (e.g. "wf", "02_mcmc_fp64")
    stage    of a run continued to its target error: 0 = first run, k = k-th continuation
    role     "reference" (the energy compared against), "result" (a jQMC energy that is compared), or absent
    variant  for "result": the suite variant / branch source name (e.g. "02_mcmc_fp64", "qe-bspline")

Site settings come from the git-ignored local/aiida/config.toml:
    [codes] tool                  jqmc-tool for the conversions (its computer must see the QE directories)
    [options.tool]                 its metadata.options
    [machines.<m>] code, tool      jqmc and jqmc-tool on the QMC machine; [machines.<m>.options] site options
                                   ([machines.<m>.tool_options]: of the serial jqmc-tool jobs, default the same)
The process layout (resources, walkers, wall time, threads) of each machine is declared by the check script
(public); a machine the check does not declare (e.g. a test cluster) gives ``[machines.<m>.validation]``.
"""
from __future__ import annotations

import argparse
import copy
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from aiida_dag import Step  # noqa: E402
from aiida_dag import run as run_dag  # noqa: E402
from bench_aiida import code_label, file_node, load_aiida, load_config, machine_config  # noqa: E402
from suite import ID_RE, MACHINE_DEVICE  # noqa: E402

MCMC_TARGET_ERROR = 1.0e-3  # Ha: common to every jQMC-benchmark validation check
SHARED_ONLY = False  # --shared-only: submit only the shared (machine-independent) steps, e.g. ahead of the CPU runs


SHARED = "shared"  # the group of the machine-independent steps (not a machine name)


def group_label(check: str, jqmc_id: str, machine: str) -> str:
    return f"jqmc-bench/validation/{check}/{jqmc_id}/{machine}"


class Validation:
    """One validation check on one machine for one campaign.

    ``layouts``: machine -> dict(resources=..., nw=..., wall=<s>, environment_variables={...} (optional),
    mpirun_extra_params=[...] (optional), queue_name=... (optional; overrides the site queue)). ``target_scale`` multiplies every target error (a quick test run uses
    e.g. 10; the published checks use 1).
    """

    def __init__(self, check: str, machine: str, jqmc_id: str, layouts: dict, target_scale: float = 1.0):
        self.check, self.machine, self.jqmc_id, self.target_scale = check, machine, jqmc_id, target_scale
        self.config = load_config()
        self.mcfg = machine_config(self.config, machine)
        self.layout = layouts.get(machine) or self.mcfg.get("validation")
        if not self.layout:
            sys.exit(f"{check}: no process layout for {machine!r} (have {', '.join(layouts)}); "
                     "or give [machines.<m>.validation] in the config")
        self.orm = load_aiida(self.config)
        self.group = group_label(check, jqmc_id, machine)

    # -- options and codes -----------------------------------------------------------------------------------------
    @property
    def nw(self) -> int:
        return self.layout["nw"]

    def jqmc_options(self, wall: int | None = None, layout: dict | None = None) -> dict:
        """metadata.options of a jqmc job: the site options of the machine with the check's layout (or ``layout``,
        a per-step layout of the same form, e.g. more nodes for a larger system)."""
        layout = layout or self.layout
        options = copy.deepcopy(self.mcfg.get("options", {}))
        options["resources"] = copy.deepcopy(layout["resources"])
        options["max_wallclock_seconds"] = int(wall or layout["wall"])
        if "queue_name" in layout:  # a check whose jobs exceed the site default queue's time limit
            options["queue_name"] = layout["queue_name"]
        if "environment_variables" in layout:
            options["environment_variables"] = {**options.get("environment_variables", {}),
                                                **layout["environment_variables"]}
        if "mpirun_extra_params" in layout:
            options["mpirun_extra_params"] = list(layout["mpirun_extra_params"])
        return options

    def code(self, name: str):
        """A code of [codes] (pyscf, pw, tool) or of the machine (jqmc, machine_tool)."""
        if name == "jqmc":
            label = self.mcfg["code"]
        elif name == "machine_tool":
            label = self.mcfg["tool"]
        else:
            label = self.config["codes"][name]
        return self.orm.load_code(code_label(label, self.jqmc_id))

    def site_options(self, kind: str) -> dict:
        return copy.deepcopy(self.config["options"][kind])

    def target(self, error: float) -> float:
        return error * self.target_scale

    # -- steps -------------------------------------------------------------------------------------------------------
    def trexio_to_hamiltonian(self, system: str, sys_dir: str, trexio: str, options: dict | None = None,
                              step: str = "wf") -> Step:
        """``jqmc-tool trexio convert-to`` of the TREXIO file ``trexio`` that ``sys_dir/run_pyscf.py`` wrote there."""
        from aiida.plugins import CalculationFactory

        path = os.path.join(sys_dir, trexio)
        if not os.path.isfile(path):
            sys.exit(f"{path} is missing: python scripts/run_dft.py {sys_dir}")

        def build(upstream):
            builder = CalculationFactory("jqmc.tool").get_builder()
            builder.code = self.code("tool")
            builder.command = self.orm.Str("trexio convert-to")
            if options:
                builder.options = self.orm.Dict(options)
            builder.input_file = file_node(path)
            builder.metadata.options = self.site_options("tool")
            return builder

        return Step(meta=_meta(system, step), build=build, check_commit=False, label=f"{step}-{system}", shared=True)

    def qe_to_hamiltonian(self, system: str, qe_dir: str, options: dict, step: str, input_file: str = "pw.in") -> Step:
        """``jqmc-tool qe`` of the QE save directory that ``pw.x -in input_file`` wrote in ``qe_dir``
        (scripts/run_dft.py; nscf runs read the same prefix). ``qe_dir`` is linked as ``pw/`` into the job, on the
        computer of the tool code (it must see this directory); the UPF files of the input are passed with ``-u``."""
        from aiida.plugins import CalculationFactory

        qe = qe_input(os.path.join(qe_dir, input_file))
        save = os.path.normpath(os.path.join(qe["outdir"], qe["prefix"] + ".save"))
        if not os.path.isdir(os.path.join(qe_dir, save)):
            sys.exit(f"{os.path.join(qe_dir, save)} is missing: python scripts/run_dft.py {qe_dir}")
        upf = [f"{name}={os.path.normpath(os.path.join('pw', qe['pseudo_dir'], f))}" for name, f in qe["species"].items()]

        def build(upstream):
            code = self.code("tool")
            folder = self.orm.RemoteData(computer=code.computer, remote_path=os.path.abspath(qe_dir)).store()
            builder = CalculationFactory("jqmc.tool").get_builder()
            builder.code = code
            builder.command = self.orm.Str("qe")
            opts = dict(options)
            # aiida-jqmc takes the tiling selectors through their own ports, not through `options`
            if "--tiling" in opts:
                builder.tiling = self.orm.List([int(x) for x in str(opts.pop("--tiling")).split()])
            if "--supertwist" in opts:
                builder.supertwist = self.orm.List([float(x) for x in str(opts.pop("--supertwist")).split()])
            builder.options = self.orm.Dict({**opts, "-u": upf})
            builder.parent_folders = {"pw": folder}
            builder.save_path = self.orm.Str(save)
            builder.metadata.options = self.site_options("tool")
            return builder

        return Step(meta=_meta(system, step), build=build, check_commit=False, label=f"{step}-{system}", shared=True)

    def sample(self, system: str, step: str, parameters: dict, hamiltonian, target_error: float | None,
               pilot_steps: int = 100, max_extensions: int = 2, role: str | None = "result",
               variant: str | None = None, wall: int | None = None, wiring=None, needs: dict | None = None,
               layout: dict | None = None) -> Step:
        """MCMC / LRDMC to ``target_error``: aiida-jqmc ``jqmc.restart`` runs continued from one checkpoint.

        Stage 0 runs ``pilot_steps`` steps (the steps of ``parameters`` without a target). Each of up to
        ``max_extensions`` later stages continues the previous checkpoint by the steps that
        ``aiida_jqmc.statistics.steps_to_target_error`` asks for, and is not run once the error is at most
        1.05 x the target. The returned step is the last stage; it stands for the last run made.

        ``hamiltonian`` = (upstream Step, output link) of the Hamiltonian, e.g. (wf, "output_hamiltonian"), or the
        path of a hamiltonian_data.h5, or a stored SinglefileData (a fixed wave function of a benchmark,
        bench_aiida.fixed_hamiltonian).
        ``wiring(upstream, parameters) -> parameters`` may set values from other upstream steps (``needs``).
        ``layout``: this step's process layout instead of the machine's (see :meth:`jqmc_options`).
        """
        import math

        from aiida.plugins import WorkflowFactory

        fixed = isinstance(hamiltonian, (str, self.orm.SinglefileData))
        if fixed:
            base_needs = dict(needs or {})
        else:
            source, link = hamiltonian
            base_needs = {"ham": source.meta, **(needs or {})}
        job_type = parameters["control"]["job_type"]
        steps_key = "num_mcmc_steps"
        target = self.target(target_error) if target_error is not None else None

        def inputs(upstream, num_steps=None, parent=None):
            p = copy.deepcopy(parameters)
            p.setdefault("control", {}).setdefault("number_of_walkers", (layout or self.layout)["nw"])
            if wiring is not None:
                p = wiring(upstream, p)
                p = p.get_dict() if isinstance(p, self.orm.Dict) else p
            if num_steps is not None:
                p[job_type][steps_key] = num_steps
            builder = WorkflowFactory("jqmc.restart").get_builder()
            builder.jqmc.code = self.code("jqmc")
            builder.jqmc.parameters = self.orm.Dict(p)
            if parent is not None:
                builder.jqmc.parent_folder = parent
            else:
                builder.jqmc.hamiltonian = (file_node(hamiltonian) if isinstance(hamiltonian, str) else hamiltonian
                                            if fixed else _output(upstream["ham"], link))
            builder.jqmc.metadata.options = self.jqmc_options(wall, layout)
            builder.max_iterations = self.orm.Int(self.mcfg.get("max_iterations", 5))
            return builder

        def extension(upstream):
            from aiida_jqmc.statistics import steps_to_target_error

            prev = upstream["prev"]
            error = prev.outputs.output_parameters.get_dict().get("energy_error")
            if error is None or not math.isfinite(error) or error <= 0:
                raise RuntimeError(f"{prev.label} <{prev.pk}> reports no energy error")
            if error <= 1.05 * target:
                return None
            return inputs(upstream, steps_to_target_error(prev, target), prev.outputs.remote_folder)

        label = f"{step}-{system}"
        chain = [Step(meta=_meta(system, step, role, variant, 0), label=label, needs=base_needs,
                      build=lambda upstream: inputs(upstream, pilot_steps if target is not None else None))]
        for stage in range(1, max_extensions + 1 if target is not None else 1):
            chain.append(Step(meta=_meta(system, step, role, variant, stage), build=extension, label=f"{label}-ext{stage}",
                              needs={**base_needs, "prev": chain[-1].meta}))
        final = chain[-1]
        final.chain = chain
        return final

    def vmc(self, system: str, step: str, parameters: dict, hamiltonian: tuple, target_error: float,
            pilot_opt_steps: int = 20, pilot_mcmc_steps: int = 50, wall: int | None = None) -> Step:
        """VMC optimization of ``parameters["vmc"]["num_opt_steps"]`` steps (aiida-jqmc ``jqmc.restart``).

        A pilot of ``pilot_opt_steps`` steps of ``pilot_mcmc_steps`` samples sets the samples per optimization step
        for ``target_error`` (``aiida_jqmc.statistics.vmc_sampling_steps_for_target_error``); the optimization then
        starts again from ``hamiltonian`` with that sampling. The returned step is the optimization."""
        from aiida.plugins import WorkflowFactory

        source, link = hamiltonian
        target = self.target(target_error)

        def inputs(upstream, p):
            p.setdefault("control", {}).setdefault("number_of_walkers", self.nw)
            builder = WorkflowFactory("jqmc.restart").get_builder()
            builder.jqmc.code = self.code("jqmc")
            builder.jqmc.parameters = self.orm.Dict(p)
            builder.jqmc.hamiltonian = _output(upstream["ham"], link)
            builder.jqmc.metadata.options = self.jqmc_options(wall)
            builder.max_iterations = self.orm.Int(self.mcfg.get("max_iterations", 5))
            return builder

        def pilot(upstream):
            p = copy.deepcopy(parameters)
            p["vmc"].update(num_opt_steps=pilot_opt_steps, num_mcmc_steps=pilot_mcmc_steps)
            return inputs(upstream, p)

        def optimization(upstream):
            from aiida_jqmc.statistics import vmc_sampling_steps_for_target_error

            p = copy.deepcopy(parameters)
            p["vmc"]["num_mcmc_steps"] = vmc_sampling_steps_for_target_error(upstream["pilot"], target)
            return inputs(upstream, p)

        first = Step(meta=_meta(system, step + "/pilot"), build=pilot, needs={"ham": source.meta},
                     label=f"{step}-pilot-{system}")
        final = Step(meta=_meta(system, step), build=optimization, needs={"ham": source.meta, "pilot": first.meta},
                     label=f"{step}-{system}")
        final.chain = [first, final]
        return final

    def qmc_tool(self, system: str, step: str, command: str, parents: dict, options: dict | None = None,
                 role: str | None = None, variant: str | None = None) -> Step:
        """jqmc-tool ``command`` on the QMC machine over the checkpoints of jqmc steps, e.g.
        ``lrdmc extrapolate-energy`` or ``mcmc compute-force``; ``parents``: folder name -> Step (its remote_folder).

        Serial job with the machine's site options, or ``[machines.<m>.tool_options]`` when given.
        """
        from aiida.plugins import CalculationFactory

        def build(upstream):
            builder = CalculationFactory("jqmc.tool").get_builder()
            builder.code = self.code("machine_tool")
            builder.command = self.orm.Str(command)
            if options:
                builder.options = self.orm.Dict(options)
            builder.parent_folders = {name: upstream[name].outputs.remote_folder for name in parents}
            site = copy.deepcopy(self.mcfg.get("tool_options") or self.mcfg.get("options", {}))
            site.pop("mpirun_extra_params", None)
            site["resources"] = {**site.get("resources", {}), "num_machines": 1, "num_mpiprocs_per_machine": 1}
            site["withmpi"] = False
            builder.metadata.options = site
            return builder

        return Step(meta=_meta(system, step, role, variant), build=build, check_commit=False,
                    needs={name: s.meta for name, s in parents.items()}, label=f"{step}-{system}")

    def run(self, steps: list[Step], poll: int = 120, retry_failed: bool = False) -> int:
        if SHARED_ONLY:
            steps = [c for s in steps for c in (s.chain or [s]) if c.shared]
        print(f"{self.check} on {self.machine}: {len(steps)} steps{' (shared only)' if SHARED_ONLY else ''}, "
              f"group {self.group}")
        max_active = int(self.mcfg.get("max_active_validation", 15))
        return run_dag(steps, self.group, dict(check=self.check, jqmc_id=self.jqmc_id, machine=self.machine),
                       max_active, self.jqmc_id, poll, retry_failed,
                       shared_group=group_label(self.check, self.jqmc_id, SHARED),
                       shared_extra=dict(check=self.check, jqmc_id=self.jqmc_id),
                       submit_shared=MACHINE_DEVICE.get(self.machine, "cpu") == "cpu")


def qe_input(path: str) -> dict:
    """prefix, outdir, pseudo_dir and {species: UPF file} of a pw.x input."""
    text = open(path).read()

    def value(key, default):
        m = re.search(rf"^\s*{key}\s*=\s*['\"]([^'\"]*)['\"]", text, re.M | re.I)
        return m.group(1) if m else default

    block = re.search(r"^\s*ATOMIC_SPECIES[^\n]*\n(.*?)(?=^\s*[A-Z_]{4,}|\Z)", text, re.M | re.S)
    species = {}
    for line in (block.group(1).splitlines() if block else []):
        parts = line.split()
        if len(parts) >= 3 and not parts[0].startswith(("!", "#")):
            species[parts[0]] = parts[2]
    return {"prefix": value("prefix", "pwscf"), "outdir": value("outdir", "./"), "pseudo_dir": value("pseudo_dir", "./"),
            "species": species}


def _meta(system, step, role=None, variant=None, stage=None) -> dict:
    meta = {"system": system, "step": step}
    if stage is not None:
        meta["stage"] = stage  # 0 = first run, k = k-th continuation (the results take the last)
    if role:
        meta["role"] = role
    if variant:
        meta["variant"] = variant
    return meta


def _output(node, link: str):
    """An output of a process node by link label, nested namespaces with '.'."""
    value = node.outputs
    for part in link.split("."):
        value = value[part]
    return value


def main_args(check: str, systems: list[str], extra: dict | None = None) -> argparse.Namespace:
    """The common CLI; ``extra``: option name -> add_argument keywords of a check's own options."""
    ap = argparse.ArgumentParser(description=f"jQMC-benchmark validation {check} through AiiDA.")
    for name, kwargs in (extra or {}).items():
        ap.add_argument(name, **kwargs)
    ap.add_argument("machine")
    ap.add_argument("systems", nargs="*", help=f"systems (default: all of {', '.join(systems)})")
    ap.add_argument("--jqmc", required=True, help="campaign ID <YYYYMMDD>_<hash> of the jQMC build behind the codes")
    ap.add_argument("--target-scale", type=float, default=1.0,
                    help="multiply every target error (a quick test run, e.g. 10; published checks use 1)")
    ap.add_argument("--retry-failed", action="store_true")
    ap.add_argument("--poll", type=int, default=120)
    ap.add_argument("--shared-only", action="store_true",
                    help="submit only the shared wave-function conversions (CPU machine), so that the GPU runs of "
                         "the check can start before the CPU runs")
    a = ap.parse_args()
    global SHARED_ONLY
    SHARED_ONLY = a.shared_only
    if a.shared_only and MACHINE_DEVICE.get(a.machine, "cpu") != "cpu":
        sys.exit("--shared-only is for the CPU machine: it makes the shared steps")
    if not re.fullmatch(ID_RE, a.jqmc):
        sys.exit(f"--jqmc must look like 20261021_a1b2c3d, got {a.jqmc!r}")
    unknown = [s for s in a.systems if s not in systems]
    if unknown:
        sys.exit(f"unknown systems {unknown}; {check} has {systems}")
    a.systems = a.systems or systems
    return a
