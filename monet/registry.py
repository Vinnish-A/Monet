"""Authoritative Monet Registry (`MonetRegistry`).

Implements strict 'register-first, reference-later' fail-fast semantics with zero defensive fallbacks.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .chord import MacroEdgeSpec, PlayerChoiceBranch, SupernodeSpec
from .errors import (
    DuplicateRegistrationError,
    GraphVerificationError,
    RegistryFrozenError,
    StateDomainError,
    UnregisteredReferenceError,
)
from .personas import PersonaSpec
from .primitives import (
    EffectorPrimitive,
    MotionPrimitive,
    SecretTopicSpec,
    StateVarSpec,
    VisagePrimitive,
)

if TYPE_CHECKING:
    from .checker import VerificationReport


@dataclass(frozen=True)
class PresetRunTrace:
    """Registered canonical play-through trace for interactive audit & Ending Ω bright-space projection."""

    trace_id: str
    title: str
    ending_code: str
    summary: str
    chosen_branch_ids: tuple[str, ...]


class MonetRegistry:
    """Single Source of Truth (SSOT) registry for capabilities, personas, secrets, states, and choices."""

    def __init__(self, project_id: str, title: str, version: str = "1.0.0") -> None:
        self.project_id = project_id
        self.title = title
        self.version = version
        self._frozen = False

        self.motions: dict[str, MotionPrimitive] = {}
        self.visages: dict[str, VisagePrimitive] = {}
        self.effectors: dict[str, EffectorPrimitive] = {}
        self.state_vars: dict[str, StateVarSpec] = {}
        self.secrets: dict[str, SecretTopicSpec] = {}
        self.personas: dict[str, PersonaSpec] = {}
        self.supernodes: dict[str, SupernodeSpec] = {}
        self.choices_by_id: dict[str, tuple[str, PlayerChoiceBranch]] = {}
        self.edges: dict[str, MacroEdgeSpec] = {}
        self.preset_traces: dict[str, PresetRunTrace] = {}

    @property
    def is_frozen(self) -> bool:
        return self._frozen

    def _require_mutable(self) -> None:
        if self._frozen:
            raise RegistryFrozenError(f"Registry '{self.project_id}' is already frozen and immutable.")

    # ---------------- Layer 1: Primitives & State Domains ----------------

    def register_motion(self, spec: MotionPrimitive) -> MotionPrimitive:
        self._require_mutable()
        if spec.code in self.motions:
            raise DuplicateRegistrationError(f"Duplicate MotionPrimitive code: '{spec.code}'")
        self.motions[spec.code] = spec
        return spec

    def register_visage(self, spec: VisagePrimitive) -> VisagePrimitive:
        self._require_mutable()
        if spec.visage_id in self.visages:
            raise DuplicateRegistrationError(f"Duplicate VisagePrimitive id: '{spec.visage_id}'")
        if spec.requires_same_frame_sfx and (not spec.sfx_id or spec.sfx_id == "none"):
            raise GraphVerificationError(
                f"VisagePrimitive '{spec.visage_id}' has requires_same_frame_sfx=True "
                f"but binds no same-frame sound cue ('{spec.sfx_id}')."
            )
        self.visages[spec.visage_id] = spec
        return spec

    def register_effector(self, spec: EffectorPrimitive) -> EffectorPrimitive:
        self._require_mutable()
        if spec.effector_id in self.effectors:
            raise DuplicateRegistrationError(f"Duplicate EffectorPrimitive id: '{spec.effector_id}'")
        self.effectors[spec.effector_id] = spec
        return spec

    def register_state_var(self, spec: StateVarSpec) -> StateVarSpec:
        self._require_mutable()
        if spec.key in self.state_vars:
            raise DuplicateRegistrationError(f"Duplicate StateVarSpec key: '{spec.key}'")
        if len(spec.domain) < 2:
            raise StateDomainError(f"StateVarSpec '{spec.key}' must declare a finite domain of >= 2 values.")
        if len(set(spec.domain)) != len(spec.domain):
            raise StateDomainError(f"StateVarSpec '{spec.key}' contains duplicate domain values: {spec.domain}")
        if spec.initial not in spec.domain:
            raise StateDomainError(
                f"StateVarSpec '{spec.key}' initial value '{spec.initial}' is not in domain {spec.domain}."
            )
        self.state_vars[spec.key] = spec
        return spec

    def register_secret(self, spec: SecretTopicSpec) -> SecretTopicSpec:
        self._require_mutable()
        if spec.secret_id in self.secrets:
            raise DuplicateRegistrationError(f"Duplicate SecretTopicSpec id: '{spec.secret_id}'")
        self.secrets[spec.secret_id] = spec
        return spec

    # ---------------- Layer 2: Personas & Dispositions ----------------

    def register_persona(self, spec: PersonaSpec) -> PersonaSpec:
        self._require_mutable()
        if spec.actor_id in self.personas:
            raise DuplicateRegistrationError(f"Duplicate PersonaSpec actor_id: '{spec.actor_id}'")

        seen_secrets: set[str] = set()
        for disp in spec.dispositions:
            if disp.secret_id not in self.secrets:
                raise UnregisteredReferenceError(
                    f"Persona '{spec.actor_id}' references unregistered secret_id '{disp.secret_id}'."
                )
            if disp.secret_id in seen_secrets:
                raise DuplicateRegistrationError(
                    f"Persona '{spec.actor_id}' registers duplicate disposition for secret '{disp.secret_id}'."
                )
            seen_secrets.add(disp.secret_id)
            if disp.default_visage_id is not None and disp.default_visage_id not in self.visages:
                raise UnregisteredReferenceError(
                    f"Persona '{spec.actor_id}' disposition '{disp.secret_id}' references "
                    f"unregistered visage_id '{disp.default_visage_id}'."
                )
            if disp.default_motion_code is not None and disp.default_motion_code not in self.motions:
                raise UnregisteredReferenceError(
                    f"Persona '{spec.actor_id}' disposition '{disp.secret_id}' references "
                    f"unregistered motion_code '{disp.default_motion_code}'."
                )

        self.personas[spec.actor_id] = spec
        return spec

    # ---------------- Layer 3: Supernodes, Player Choices & Edges ----------------

    def _validate_guard_map(self, guard: dict[str, tuple[str, ...]], context: str) -> None:
        for state_key, allowed_vals in guard.items():
            if state_key not in self.state_vars:
                raise UnregisteredReferenceError(f"{context} references unregistered state_key '{state_key}'.")
            sv = self.state_vars[state_key]
            if not allowed_vals:
                raise StateDomainError(f"{context} guard on '{state_key}' cannot have an empty allowed set.")
            for val in allowed_vals:
                if val not in sv.domain:
                    raise StateDomainError(
                        f"{context} guard value '{val}' is outside finite domain {sv.domain} of '{state_key}'."
                    )

    def _validate_mutation_map(self, mutations: dict[str, str], context: str) -> None:
        for state_key, new_val in mutations.items():
            if state_key not in self.state_vars:
                raise UnregisteredReferenceError(f"{context} mutates unregistered state_key '{state_key}'.")
            sv = self.state_vars[state_key]
            if new_val not in sv.domain:
                raise StateDomainError(
                    f"{context} assigns '{new_val}' outside finite domain {sv.domain} of '{state_key}'."
                )

    def register_supernode(self, spec: SupernodeSpec) -> SupernodeSpec:
        self._require_mutable()
        if spec.node_id in self.supernodes:
            raise DuplicateRegistrationError(f"Duplicate SupernodeSpec node_id: '{spec.node_id}'")
        if spec.exit_port_key not in self.state_vars:
            raise UnregisteredReferenceError(
                f"Supernode '{spec.node_id}' exit_port_key '{spec.exit_port_key}' is not a registered StateVarSpec."
            )
        self._validate_guard_map(spec.precondition, f"Supernode '{spec.node_id}' precondition")

        if not spec.choices:
            raise GraphVerificationError(f"Supernode '{spec.node_id}' must register at least 1 PlayerChoiceBranch.")

        exit_sv = self.state_vars[spec.exit_port_key]
        for ch in spec.choices:
            ctx = f"Choice '{ch.choice_id}' in Supernode '{spec.node_id}'"
            if ch.choice_id in self.choices_by_id:
                raise DuplicateRegistrationError(f"Duplicate choice_id across registry: '{ch.choice_id}'")

            self._validate_guard_map(ch.guard, ctx)
            self._validate_mutation_map(ch.mutations, ctx)

            if ch.exit_port_value not in exit_sv.domain:
                raise StateDomainError(
                    f"{ctx} exit_port_value '{ch.exit_port_value}' not in '{spec.exit_port_key}' domain {exit_sv.domain}."
                )

            if not isinstance(ch.player_input.examples, tuple) or not ch.player_input.examples:
                raise GraphVerificationError(f"{ctx} player_input.examples must be a non-empty tuple[str, ...].")
            target = ch.player_input.target_actor
            if target not in ("all", "system") and target not in self.personas:
                raise UnregisteredReferenceError(f"{ctx} target_actor '{target}' is not a registered PersonaSpec.")

            if ch.player_input.touched_secret is not None and ch.player_input.touched_secret not in self.secrets:
                raise UnregisteredReferenceError(
                    f"{ctx} touched_secret '{ch.player_input.touched_secret}' is not a registered SecretTopicSpec."
                )

            if ch.momo.visage_id not in self.visages:
                raise UnregisteredReferenceError(
                    f"{ctx} references unregistered visage_id '{ch.momo.visage_id}'."
                )
            if ch.momo.motion_code not in self.motions:
                raise UnregisteredReferenceError(
                    f"{ctx} references unregistered motion_code '{ch.momo.motion_code}'."
                )
            for hm in ch.momo.homotopic_motions:
                if hm not in self.motions:
                    raise UnregisteredReferenceError(
                        f"{ctx} homotopic_motions references unregistered motion_code '{hm}'."
                    )
            for av in ch.momo.allowed_visages:
                if av not in self.visages:
                    raise UnregisteredReferenceError(
                        f"{ctx} allowed_visages references unregistered visage_id '{av}'."
                    )
            for eff_id in ch.momo.effectors:
                if eff_id not in self.effectors:
                    raise UnregisteredReferenceError(
                        f"{ctx} references unregistered effector_id '{eff_id}'."
                    )

            seen_cast: set[str] = set()
            for ar in ch.cast_reactions:
                if ar.actor_id not in self.personas:
                    raise UnregisteredReferenceError(
                        f"{ctx} cast_reactions references unregistered actor_id '{ar.actor_id}'."
                    )
                if ar.actor_id in seen_cast:
                    raise DuplicateRegistrationError(
                        f"{ctx} registers duplicate cast reaction for actor '{ar.actor_id}'."
                    )
                seen_cast.add(ar.actor_id)

            if ch.max_self_loops is not None and not (1 <= ch.max_self_loops <= 16):
                raise StateDomainError(f"{ctx} max_self_loops={ch.max_self_loops} must be within [1, 16].")

        if not spec.is_terminal and not any(c.is_default_absorption for c in spec.choices):
            raise GraphVerificationError(
                f"Non-terminal Supernode '{spec.node_id}' must declare at least one choice with "
                f"is_default_absorption=True so unexpected player input always has a registered character reaction."
            )

        self.supernodes[spec.node_id] = spec
        for ch in spec.choices:
            self.choices_by_id[ch.choice_id] = (spec.node_id, ch)
        return spec

    def register_edge(self, spec: MacroEdgeSpec) -> MacroEdgeSpec:
        self._require_mutable()
        if spec.edge_id in self.edges:
            raise DuplicateRegistrationError(f"Duplicate MacroEdgeSpec edge_id: '{spec.edge_id}'")
        if spec.from_node not in self.supernodes:
            raise UnregisteredReferenceError(
                f"Edge '{spec.edge_id}' references unregistered from_node '{spec.from_node}'."
            )
        if spec.to_node not in self.supernodes:
            raise UnregisteredReferenceError(
                f"Edge '{spec.edge_id}' references unregistered to_node '{spec.to_node}'."
            )
        self._validate_guard_map(spec.guard, f"Edge '{spec.edge_id}'")
        self.edges[spec.edge_id] = spec
        return spec

    def register_preset_trace(self, trace: PresetRunTrace) -> PresetRunTrace:
        self._require_mutable()
        if trace.trace_id in self.preset_traces:
            raise DuplicateRegistrationError(f"Duplicate PresetRunTrace id: '{trace.trace_id}'")
        for cid in trace.chosen_branch_ids:
            if cid not in self.choices_by_id:
                raise UnregisteredReferenceError(
                    f"PresetRunTrace '{trace.trace_id}' references unregistered choice_id '{cid}'."
                )
        self.preset_traces[trace.trace_id] = trace
        return trace

    def freeze(self) -> VerificationReport:
        """Locks the registry against further mutation and executes full static verification."""
        from .checker import MonetVerifier

        report = MonetVerifier.verify(self)
        self._frozen = True
        return report
