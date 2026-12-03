"""Submit a DAG of AiiDA processes to the daemon and wait, resumable through a group (benchmark and validation).

A :class:`Step` has a ``meta`` dict, stored on its process node as the extra ``jqmc_bench`` and identifying the step
within the group, the metas of the steps it needs, and ``build(upstream)``. ``build`` receives the finished
upstream process nodes keyed by their ``name`` and returns a process builder, or None when the step is not needed
(e.g. an extension of a run that already reached its target): the step then stands for its upstream ``prev``. It may run calcfunctions first, e.g.
to wire an upstream value into an input, so that the value stays in the provenance graph.

:func:`run` submits every step whose upstream steps finished, at most ``max_active`` at a time, and returns when
nothing is left to submit or running. Steps already in the group (finished, running or waiting) are not submitted
again, so an interrupted driver is resumed by running it again. With ``retry_failed`` failed ones are removed from
the group and submitted again; they stay in the database. A step whose upstream failed is reported, not submitted.

Shared steps (``Step.shared``, e.g. the wave-function conversions of a validation check, which do not depend on
the QMC machine) go into ``shared_group`` with ``shared_extra`` instead: drivers of several machines use the same
node. Only a driver with ``submit_shared`` (the CPU machine) submits them; the others wait until they appear in
``shared_group``. :func:`run` looks there again before each one, so a step another driver made is not duplicated.

Lost submissions: a driver that keeps running across a daemon (broker) restart sends its later submissions to the
old broker, and those processes stay ``Created`` forever. On start, :func:`run` revives the group's processes that
have stayed Created for more than LOST_AFTER seconds. While running, it stops and asks to be restarted when one of
its own submissions stays Created that long.

``jqmc_id``: the first finished step with ``check_commit`` must report that jQMC commit in
``output_parameters.environment.git_commit``. Until then only one such step runs; on a mismatch nothing more is
submitted.
"""
from __future__ import annotations

import dataclasses
import json
import os
import sys
import time
from typing import Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suite import check_hash  # noqa: E402

EXTRA = "jqmc_bench"
LOST_AFTER = 900  # s: a process still Created after this was never picked up by a daemon worker


@dataclasses.dataclass
class Step:
    meta: dict  # identifies the step in its group (stored as the extra, with the run-wide fields)
    build: Callable  # build(upstream: dict[name, ProcessNode]) -> ProcessBuilder
    needs: dict = dataclasses.field(default_factory=dict)  # name -> meta of an upstream step
    check_commit: bool = True  # a jqmc run: its output reports the jQMC commit
    label: str = ""
    chain: list = dataclasses.field(default_factory=list)  # steps submitted with this one (run() adds them)
    shared: bool = False  # machine-independent: kept in run()'s shared_group, used by every machine

    @property
    def key(self) -> str:
        return _key(self.meta)


def _key(meta: dict) -> str:
    return json.dumps(meta, sort_keys=True)


def fresh_states(orm, pks) -> dict:
    """pk -> ok | failed | active, read from the database now.

    A node loaded once keeps the attributes it had then (the ORM caches them), so a long-running driver projects
    the process state by a query instead of reading it from loaded nodes.
    """
    states = {}
    if not pks:
        return states
    qb = orm.QueryBuilder().append(orm.ProcessNode, filters={"id": {"in": list(pks)}},
                                   project=["id", "attributes.process_state", "attributes.exit_status"])
    for pk, process_state, exit_status in qb.all():
        if process_state == "finished":
            states[pk] = "ok" if exit_status == 0 else "failed"
        elif process_state in ("excepted", "killed"):
            states[pk] = "failed"
        else:
            states[pk] = "active"
    return states


def lost_processes(orm, pks) -> list:
    """pks of processes still Created more than LOST_AFTER seconds after their creation."""
    import datetime

    if not pks:
        return []
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(seconds=LOST_AFTER)
    qb = orm.QueryBuilder().append(orm.ProcessNode, project=["id"], filters={
        "id": {"in": list(pks)}, "attributes.process_state": "created", "ctime": {"<": cutoff}})
    return [pk for (pk,) in qb.all()]


def check_aiida_ready():
    """The daemon runs and caching is off for jqmc (a run taken from the cache measures and validates nothing)."""
    from aiida.engine.daemon.client import get_daemon_client
    from aiida.manage.caching import get_use_cache

    if not get_daemon_client().is_daemon_running:
        sys.exit("the AiiDA daemon is not running for this profile: verdi daemon start")
    if get_use_cache(identifier="aiida.calculations:jqmc.jqmc"):
        sys.exit("AiiDA caching is enabled for jqmc.jqmc; verdi config set caching.disabled_for aiida.calculations:jqmc.jqmc")


def _group_nodes(orm, label: str, extra: dict) -> dict:
    """step key -> node of the steps in group ``label`` (created if missing)."""
    group, _ = orm.Group.collection.get_or_create(label=label)
    found = {}
    for node in group.nodes:
        meta = node.base.extras.get(EXTRA, None)
        if meta is not None:
            found[_key({k: v for k, v in meta.items() if k not in extra})] = node
    return found


def run(steps: list[Step], group_label: str, extra: dict, max_active: int, jqmc_id: str | None, poll: int = 60,
        retry_failed: bool = False, shared_group: str | None = None, shared_extra: dict | None = None,
        submit_shared: bool = True) -> int:
    """Submit ``steps`` (see the module docstring); 0 when every step finished, 1 otherwise."""
    from aiida import orm
    from aiida.engine import submit

    check_aiida_ready()
    steps = [c for s in steps for c in (s.chain or [s])]
    by_key = {s.key: s for s in steps}
    if any(s.shared for s in steps) and shared_group is None:
        sys.exit("shared steps need a shared_group")
    home = {False: (group_label, extra), True: (shared_group, shared_extra or {})}  # step.shared -> group, extra
    nodes = {}  # step key -> pk
    for label, ext in [home[False]] + ([home[True]] if shared_group else []):
        for key, node in _group_nodes(orm, label, ext).items():
            if retry_failed and fresh_states(orm, [node.pk]).get(node.pk) == "failed":
                orm.Group.collection.get(label=label).remove_nodes([node])
                print(f"  retry {node.label} (was <{node.pk}>)")
                continue
            nodes[key] = node.pk
    print(f"  {len(nodes)} of {len(steps)} steps already in {group_label}"
          + (f" and {shared_group}" if shared_group else ""), flush=True)
    lost = lost_processes(orm, nodes.values())
    if lost:
        from aiida.engine.processes.control import revive_processes

        revive_processes([orm.load_node(pk) for pk in lost], wait=False)
        print(f"  revived {len(lost)} process(es) that were never picked up by the daemon: {lost}", flush=True)
    commit_checked = jqmc_id is None
    blocked = {}
    told = set()  # shared steps this driver waits for (made by another driver), reported once
    while True:
        by_pk = fresh_states(orm, nodes.values())
        states = {key: by_pk.get(pk, "active") for key, pk in nodes.items()}
        if not commit_checked:
            done = [orm.load_node(nodes[k]) for k, s in states.items() if s == "ok" and k in by_key and by_key[k].check_commit]
            if done:
                env = done[0].outputs.output_parameters.get_dict().get("environment") or {}
                ok, note = check_hash(jqmc_id, (env.get("git_commit") or "").lower() or None, True)
                if not ok:
                    print(f"STOP: {done[0].label}: {note}; nothing more is submitted (wrong code for {jqmc_id}?)")
                    return 1
                commit_checked = True
        active = sum(s == "active" for s in states.values())
        jqmc_active = sum(s == "active" and k in by_key and by_key[k].check_commit for k, s in states.items())
        waiting = []
        shared_nodes = None
        for step in steps:
            if step.key in nodes or step.key in blocked:
                continue
            if step.shared:  # made by another driver meanwhile?
                if shared_nodes is None:
                    shared_nodes = _group_nodes(orm, *home[True])
                other = shared_nodes.get(step.key)
                if other is not None:
                    nodes[step.key] = other.pk
                    states[step.key] = fresh_states(orm, [other.pk]).get(other.pk, "active")
                    print(f"  using {other.label} <{other.pk}> from {shared_group}", flush=True)
                    continue
                if not submit_shared:
                    if step.key not in told:
                        print(f"  waiting for {step.label or step.key} in {shared_group} (the CPU driver makes it)",
                              flush=True)
                        told.add(step.key)
                    waiting.append(step)
                    continue
            upstream = {name: _key(meta) for name, meta in step.needs.items()}
            if any(states.get(k) == "failed" for k in upstream.values()):
                blocked[step.key] = "upstream step failed"
                continue
            if any(k in blocked for k in upstream.values()):
                blocked[step.key] = "upstream step not submitted"
                continue
            if any(states.get(k) != "ok" for k in upstream.values()) or active >= max_active:
                waiting.append(step)
                continue
            if step.check_commit and not commit_checked and jqmc_active:
                waiting.append(step)  # one jqmc run first: its output shows the jQMC commit
                continue
            try:
                builder = step.build({name: orm.load_node(nodes[k]) for name, k in upstream.items()})
            except Exception as exception:  # e.g. an upstream output that a wiring calcfunction needs is missing
                blocked[step.key] = f"inputs not available: {exception!r}"
                continue
            if builder is None:  # not needed: stands for its upstream "prev"
                nodes[step.key] = nodes[upstream["prev"]]
                states[step.key] = "ok"
                continue
            label, ext = home[step.shared]
            builder.metadata.label = step.label or "-".join(str(v) for v in step.meta.values())
            node = submit(builder)
            node.base.extras.set(EXTRA, {**ext, **step.meta})
            orm.Group.collection.get(label=label).add_nodes([node])
            nodes[step.key] = node.pk
            states[step.key] = "active"
            active += 1
            jqmc_active += step.check_commit
            print(f"  submitted {node.label} <{node.pk}>", flush=True)
        if not waiting and not active:
            break
        if lost_processes(orm, nodes.values()):
            print("STOP: submissions were not picked up by the daemon (was it restarted after this driver started?); "
                  "run the same command again, it resumes and revives them")
            return 1
        time.sleep(poll)
    failed = [k for k, s in states.items() if s == "failed"]
    print(f"done: {sum(s == 'ok' for s in states.values())} finished, {len(failed)} failed, {len(blocked)} not submitted")
    for key in failed:
        node = orm.load_node(nodes[key])
        print(f"  FAILED {node.label} <{node.pk}> [{node.exit_status}] {node.exit_message}")
    for key, why in blocked.items():
        print(f"  NOT SUBMITTED {by_key[key].label or key}: {why}")
    return 0 if not failed and not blocked else 1
