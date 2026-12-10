"""OpenClone — Universal AI Software Engineering Platform."""
from pathlib import Path as _P
import sys as _sys


def _read_version() -> str:
    candidates = []
    if getattr(_sys, "frozen", False) and hasattr(_sys, "_MEIPASS"):
        candidates.append(_P(getattr(_sys, "_MEIPASS")) / "VERSION")
    candidates.append(_P(__file__).resolve().parents[2] / "VERSION")
    for cand in candidates:
        try:
            if cand.is_file():
                return cand.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return "1.0.0"


__version__ = _read_version()
__product__ = "OpenClone"
__platform__ = "OpenClone"
__standard__ = "AIEF"
