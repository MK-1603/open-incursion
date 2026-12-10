"""Unified integration lifecycle status taxonomy for OpenClone 3.0."""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict


class IntegrationStatus(str, Enum):
    INSTALLED = "INSTALLED"
    CONFIGURED = "CONFIGURED"
    CONNECTED = "CONNECTED"
    OPERATIONAL = "OPERATIONAL"
    VERIFIED = "VERIFIED"
    DEPRECATED = "DEPRECATED"


def classify_integration_health(
    *,
    installed: bool,
    configured: bool,
    connected: bool = False,
    operational: bool = False,
    verified: bool = False,
    deprecated: bool = False,
    reason: str = "",
) -> Dict[str, Any]:
    """Return an honest, non-inflated integration lifecycle status."""
    if deprecated:
        status = IntegrationStatus.DEPRECATED
    elif verified and operational:
        status = IntegrationStatus.VERIFIED
    elif operational:
        status = IntegrationStatus.OPERATIONAL
    elif connected:
        status = IntegrationStatus.CONNECTED
    elif configured:
        status = IntegrationStatus.CONFIGURED
    elif installed:
        status = IntegrationStatus.INSTALLED
    else:
        status = IntegrationStatus.CONFIGURED

    return {
        "status": status.value,
        "installed": installed,
        "configured": configured,
        "connected": connected,
        "operational": operational,
        "verified": verified,
        "reason": reason,
    }
