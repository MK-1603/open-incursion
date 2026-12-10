"""Direct entrypoint for OpenClone-Terminal.exe."""
from __future__ import annotations

import sys
from pathlib import Path

from src.openclone.desktop.app import launch_desktop


def main() -> int:
    ws = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    return launch_desktop(workspace_root=ws)


if __name__ == "__main__":
    sys.exit(main())
