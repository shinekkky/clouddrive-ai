"""Feature-status convention.

Requirement: every module must carry an explicit implementation status, and
services that are not yet implemented must return an *honest* status instead of
a fabricated AI result.

Statuses:
    IMPLEMENTED       real, runnable behavior in this round.
    INTERFACE_ONLY    contracts + entry points exist; logic is a placeholder that
                      reports itself as not implemented (no fake results).
    NOT_IMPLEMENTED   no code yet beyond the contract definition.
"""

from __future__ import annotations

from enum import Enum


class FeatureStatus(str, Enum):
    IMPLEMENTED = "implemented"
    INTERFACE_ONLY = "interface_established"
    NOT_IMPLEMENTED = "not_implemented"


class FeatureNotImplemented(Exception):
    """Raised by a service whose contract exists but whose logic is not yet built.

    Maps to HTTP 501 with a machine-readable body; never emits fabricated AI output.
    """

    def __init__(self, feature: str, detail: str | None = None):
        self.feature = feature
        self.detail = detail or f"{feature} is not implemented yet."
        super().__init__(self.detail)


def not_implemented(feature: str, detail: str | None = None) -> FeatureNotImplemented:
    return FeatureNotImplemented(feature, detail)
