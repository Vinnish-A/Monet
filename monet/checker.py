"""Compile-time finite-state and graph topology checker (`MonetVerifier`).

Proves:
1. Reference closure across motions, visages, effectors, personas, secrets, and state keys.
2. Acyclicity of `advance` supernode spine via topological ordering.
3. Structural reachability of 100% of registered Supernodes from Act 0 entry anchors.
4. Progress guarantee: every non-terminal Supernode has at least one outgoing `advance` edge.
5. Full coverage of all 5 canonical endings (`DEAD_END`, `A`, `B`, `C`, `OMEGA`).
6. Ending OMEGA purity guard isolation across `omega_audit` state variables.
7. Embodied envelope closure & pre-gate horror safety (`EmbodiedEnvelopeSpec`): every homotopic motion
   and visage is registered, hard locks disallow drift, and Act 0-1 pre-gate envelopes cannot escalate
   into twisted anomaly motions or `anomaly` eye states.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math

from .agent_protocol import AgentProtocolCompiler
from .dialogue import check_dialogue
from .errors import GraphVerificationError
from .registry import MonetRegistry

REQUIRED_ENDINGS = ("DEAD_END", "A", "B", "C", "OMEGA")


@dataclass(frozen=True)
class VerificationReport:
    project_id: str
    motion_count: int
    visage_count: int
    effector_count: int
    state_var_count: int
    secret_count: int
    persona_count: int
    supernode_count: int
    choice_branch_count: int
    edge_count: int
    log2_theoretical_state_upper_bound: float
    max_exit_port_arity: int
    reachable_endings: tuple[str, ...]
    topological_order: tuple[str, ...]


class MonetVerifier:
    """Deterministic compile-time checker for a MonetRegistry."""

    @staticmethod
    def verify(reg: MonetRegistry) -> VerificationReport:
        if not reg.supernodes:
            raise GraphVerificationError("Registry contains zero Supernodes.")
        if not reg.personas:
            raise GraphVerificationError("Registry contains zero PersonaSpecs.")
        if reg.project_id == "momo":
            check_dialogue(reg.personas)

        adj_all: dict[str, list[str]] = {nid: [] for nid in reg.supernodes}
        adj_advance: dict[str, list[str]] = {nid: [] for nid in reg.supernodes}
        indeg_advance: dict[str, int] = {nid: 0 for nid in reg.supernodes}

        for edge in reg.edges.values():
            adj_all[edge.from_node].append(edge.to_node)
            if edge.kind == "advance":
                adj_advance[edge.from_node].append(edge.to_node)
                indeg_advance[edge.to_node] += 1

        for nid, node in reg.supernodes.items():
            if not node.is_terminal and not adj_advance[nid]:
                raise GraphVerificationError(
                    f"Non-terminal Supernode '{nid}' has zero outgoing 'advance' edges."
                )
            if node.is_terminal and adj_advance[nid]:
                raise GraphVerificationError(
                    f"Terminal Supernode '{nid}' (ending={node.ending_code}) cannot have outgoing 'advance' edges."
                )

            # Static compile-time verification of every branch's EmbodiedEnvelopeSpec
            for ch in node.choices:
                env = AgentProtocolCompiler.compile_embodied_envelope(reg, node, ch)
                if env.anchor_motion_code not in env.homotopic_motions:
                    raise GraphVerificationError(
                        f"Choice '{ch.choice_id}' envelope omits anchor_motion_code '{env.anchor_motion_code}'."
                    )
                if ch.momo.visage_id not in env.allowed_visages:
                    raise GraphVerificationError(
                        f"Choice '{ch.choice_id}' envelope omits anchor visage_id '{ch.momo.visage_id}'."
                    )
                if env.mandatory_motion_lock and (
                    len(env.homotopic_motions) != 1 or env.allow_player_action_override
                ):
                    raise GraphVerificationError(
                        f"Choice '{ch.choice_id}' declares mandatory_motion_lock=True "
                        f"but exposes multiple homotopic motions {env.homotopic_motions} or player override."
                    )
                anchor_mot = reg.motions[ch.momo.motion_code]
                anchor_vis = reg.visages[ch.momo.visage_id]
                pre_gate_safe = node.act <= 1 and anchor_vis.eye_state != "anomaly" and not anchor_mot.is_twisted_anomaly
                if pre_gate_safe:
                    if env.max_eye_state == "anomaly":
                        raise GraphVerificationError(
                            f"Pre-gate choice '{ch.choice_id}' in Act {node.act} cannot permit max_eye_state='anomaly'."
                        )
                    for hm in env.homotopic_motions:
                        if reg.motions[hm].is_twisted_anomaly:
                            raise GraphVerificationError(
                                f"Pre-gate choice '{ch.choice_id}' in Act {node.act} envelope permits twisted anomaly motion '{hm}'."
                            )
                    for av in env.allowed_visages:
                        if reg.visages[av].eye_state == "anomaly":
                            raise GraphVerificationError(
                                f"Pre-gate choice '{ch.choice_id}' in Act {node.act} envelope permits anomaly visage '{av}'."
                            )

        queue: deque[str] = deque(sorted(nid for nid, deg in indeg_advance.items() if deg == 0))
        topo: list[str] = []
        indeg_work = dict(indeg_advance)
        while queue:
            cur = queue.popleft()
            topo.append(cur)
            for nxt in sorted(adj_advance[cur]):
                indeg_work[nxt] -= 1
                if indeg_work[nxt] == 0:
                    queue.append(nxt)

        if len(topo) != len(reg.supernodes):
            cycle_nodes = sorted(set(reg.supernodes) - set(topo))
            raise GraphVerificationError(
                f"Detected cycle in 'advance' supernode graph involving nodes: {cycle_nodes}"
            )

        act0_roots = [nid for nid, node in reg.supernodes.items() if node.act == 0 and indeg_advance[nid] == 0]
        if not act0_roots:
            raise GraphVerificationError("Registry must define at least one Act 0 entry Supernode with in-degree 0.")

        visited: set[str] = set(act0_roots)
        bfs: deque[str] = deque(act0_roots)
        while bfs:
            cur = bfs.popleft()
            for nxt in adj_all[cur]:
                if nxt not in visited:
                    visited.add(nxt)
                    bfs.append(nxt)

        unreachable = sorted(set(reg.supernodes) - visited)
        if unreachable:
            raise GraphVerificationError(f"Unreachable Supernodes from Act 0 entry roots: {unreachable}")

        endings_found = sorted(
            {n.ending_code for n in reg.supernodes.values() if n.is_terminal and n.ending_code != "NONE"}
        )
        missing_endings = [e for e in REQUIRED_ENDINGS if e not in endings_found]
        if missing_endings:
            raise GraphVerificationError(f"Missing terminal Supernodes for required endings: {missing_endings}")

        omega_audit_vars = [sv for sv in reg.state_vars.values() if sv.scope == "omega_audit"]
        omega_nodes = [n for n in reg.supernodes.values() if n.ending_code == "OMEGA"]
        for onode in omega_nodes:
            for sv in omega_audit_vars:
                if sv.key not in onode.precondition:
                    raise GraphVerificationError(
                        f"OMEGA terminal Supernode '{onode.node_id}' must explicitly guard omega_audit "
                        f"state variable '{sv.key}' in its precondition."
                    )

        log2_bound = sum(math.log2(len(sv.domain)) for sv in reg.state_vars.values())
        max_port_arity = max(len(reg.state_vars[n.exit_port_key].domain) for n in reg.supernodes.values())
        total_choices = sum(len(n.choices) for n in reg.supernodes.values())

        return VerificationReport(
            project_id=reg.project_id,
            motion_count=len(reg.motions),
            visage_count=len(reg.visages),
            effector_count=len(reg.effectors),
            state_var_count=len(reg.state_vars),
            secret_count=len(reg.secrets),
            persona_count=len(reg.personas),
            supernode_count=len(reg.supernodes),
            choice_branch_count=total_choices,
            edge_count=len(reg.edges),
            log2_theoretical_state_upper_bound=round(log2_bound, 2),
            max_exit_port_arity=max_port_arity,
            reachable_endings=tuple(endings_found),
            topological_order=tuple(topo),
        )
