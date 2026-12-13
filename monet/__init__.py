"""Monet: Authoritative player-input-centric narrative & persona orchestration registry."""
from __future__ import annotations

from .checker import MonetVerifier, VerificationReport
from .chord import (
    ActorReaction,
    BranchCategory,
    EdgeKind,
    InputChannel,
    MacroEdgeSpec,
    MomoTrack,
    OmegaHonestSlice,
    PlayerChoiceBranch,
    PlayerInputSpec,
    SupernodeSpec,
)
from .errors import (
    DuplicateRegistrationError,
    GraphVerificationError,
    MonetError,
    RegistryFrozenError,
    StateDomainError,
    UnregisteredReferenceError,
)
from .exporters import (
    export_mogents_contracts,
    export_motions_manifest,
    export_visualizer_payload,
    project_omega_bright_space,
    render_omega_bright_space_html,
)
from .personas import PersonaSpec, TopicDispositionRule, VoiceContract
from .primitives import (
    EffectorPrimitive,
    MotionPrimitive,
    SecretTopicSpec,
    StateVarSpec,
    VisagePrimitive,
)
from .registry import MonetRegistry, PresetRunTrace

__all__ = [
    "ActorReaction",
    "BranchCategory",
    "DuplicateRegistrationError",
    "EdgeKind",
    "EffectorPrimitive",
    "GraphVerificationError",
    "InputChannel",
    "MacroEdgeSpec",
    "MomoTrack",
    "MonetError",
    "MonetRegistry",
    "MonetVerifier",
    "MotionPrimitive",
    "OmegaHonestSlice",
    "PersonaSpec",
    "PlayerChoiceBranch",
    "PlayerInputSpec",
    "PresetRunTrace",
    "RegistryFrozenError",
    "SecretTopicSpec",
    "StateDomainError",
    "StateVarSpec",
    "SupernodeSpec",
    "TopicDispositionRule",
    "UnregisteredReferenceError",
    "VerificationReport",
    "VisagePrimitive",
    "VoiceContract",
    "export_mogents_contracts",
    "export_motions_manifest",
    "export_visualizer_payload",
    "project_omega_bright_space",
    "render_omega_bright_space_html",
]
