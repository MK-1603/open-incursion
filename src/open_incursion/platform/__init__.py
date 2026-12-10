"""Browser-first Open Incursion Platform HTTP server and UI package."""

from src.open_incursion.platform.server import (
    PLATFORM_SECTIONS,
    PlatformRequestHandler,
    PlatformServer,
    create_server,
    main,
)

__all__ = [
    "PLATFORM_SECTIONS",
    "PlatformRequestHandler",
    "PlatformServer",
    "create_server",
    "main",
]
