"""Strict contract exceptions for Monet.

Monet enforces a zero-defensive-programming policy:
- Every primitive (motion, visage, effector, state variable, secret topic), persona, and choice node
  MUST be explicitly registered before any downstream branch or runtime references it.
- Unknown IDs, duplicate registrations, out-of-domain state values, silent horror visuals without
  paired sound cues, or unreachable endings fail immediately at compile/freeze time.
"""
from __future__ import annotations


class MonetError(Exception):
    """Base exception for all Monet contract violations."""


class DuplicateRegistrationError(MonetError):
    """Raised when attempting to register an entity ID that already exists."""


class RegistryFrozenError(MonetError):
    """Raised when attempting to mutate a frozen MonetRegistry."""


class UnregisteredReferenceError(MonetError):
    """Raised when a persona, choice chord, or edge references an unregistered ID."""


class StateDomainError(MonetError):
    """Raised when a guard or mutation uses an invalid state key or out-of-domain value."""


class GraphVerificationError(MonetError):
    """Raised when static finite-state verification detects unreachable nodes, deadlocks, or invariant leaks."""
