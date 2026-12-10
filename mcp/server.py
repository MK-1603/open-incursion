#!/usr/bin/env python3
"""Open Incursion UI/UX MCP Server (mcp/server.py).

Exposes 5 tools over MCP stdio (JSON-RPC 2.0):
- audit_page
- check_contrast
- generate_floorplan
- validate_tokens
- list_findings
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Dict, Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

try:
    from src.open_incursion.blueprint.models import LayoutType, PageDefinition
    from src.open_incursion.blueprint.wireframes import WireframeEngine
    from src.open_incursion.uiux.color_intelligence import ColorIntelligenceSystem
    from src.open_incursion.uiux.website_quality import run_website_audit
except ImportError:  # pragma: no cover - optional UI/UX modules
    LayoutType = PageDefinition = WireframeEngine = ColorIntelligenceSystem = run_website_audit = None

try:
    from tools.run_audit import run_audit
except ImportError:  # pragma: no cover
    run_audit = None


def tool_audit_page(target: str, threshold: float = 90.0) -> Dict[str, Any]:
    return run_audit(Path(target), threshold=threshold)


def tool_audit_website(target: str, mode: str = "A", threshold: float = 90.0) -> Dict[str, Any]:
    return run_website_audit(Path(target), mode=mode, threshold=threshold)


def tool_check_contrast(fg_hex: str, bg_hex: str, min_ratio: float = 4.5) -> Dict[str, Any]:
    wcag = ColorIntelligenceSystem.validate_pair("pair", fg_hex, bg_hex, min_ratio=min_ratio)
    apca_lc = ColorIntelligenceSystem.apca_contrast(fg_hex, bg_hex)
    return {
        "foreground": fg_hex,
        "background": bg_hex,
        "wcag_ratio": wcag.ratio,
        "passes_aa_normal": wcag.passes_aa_normal,
        "passes_aa_large": wcag.passes_aa_large,
        "passes_aaa_normal": wcag.passes_aaa_normal,
        "apca_lc": apca_lc,
        "issue": wcag.issue,
    }


def tool_generate_floorplan(title: str, layout: str = "landing") -> Dict[str, Any]:
    layout_map = {
        "landing": LayoutType.LANDING,
        "sidebar": LayoutType.SIDEBAR_WORKSPACE,
        "auth": LayoutType.AUTH_CARD,
    }
    page = PageDefinition(
        page_id=title.lower().replace(" ", "-"),
        title=title,
        route="/",
        layout=layout_map.get(layout.lower(), LayoutType.LANDING),
    )
    return WireframeEngine.generate_spatial_floorplan(page)


def tool_validate_tokens(tokens_path: str = "tokens/tokens.dtcg.json") -> Dict[str, Any]:
    p = Path(tokens_path)
    if not p.is_absolute():
        p = REPO_ROOT / p
    data = json.loads(p.read_text(encoding="utf-8"))
    themes = data.get("themes", {})
    failures = []
    for theme_name, vals in themes.items():
        bg = vals.get("bg-primary", {}).get("$value", "")
        fg = vals.get("text-primary", {}).get("$value", "")
        if bg and fg:
            res = ColorIntelligenceSystem.validate_pair(f"{theme_name}:body", fg, bg, min_ratio=4.5)
            if res.issue:
                failures.append(res.issue)
    return {
        "valid": len(failures) == 0,
        "themes_checked": list(themes.keys()),
        "failures": failures,
    }


def tool_list_findings(target: str, severity: Optional[str] = None) -> Dict[str, Any]:
    res = run_audit(Path(target))
    findings = res.get("findings", [])
    if severity:
        findings = [f for f in findings if f.get("severity") == severity.lower()]
    return {"target": target, "count": len(findings), "findings": findings}


TOOLS_REGISTRY = {
    "audit_page": {
        "description": "Run 29 UI/UX auditors against an HTML/CSS target and return score + findings.",
        "handler": lambda args: tool_audit_page(args["target"], float(args.get("threshold", 90.0))),
    },
    "audit_website": {
        "description": "Run Global Website Quality Engineering audit across all routes, shared chrome, 7 viewports, and P0-P3 defects.",
        "handler": lambda args: tool_audit_website(args["target"], args.get("mode", "A"), float(args.get("threshold", 90.0))),
    },
    "check_contrast": {
        "description": "Compute WCAG 2.2 contrast ratio and APCA Lc for a foreground/background hex pair.",
        "handler": lambda args: tool_check_contrast(args["fg_hex"], args["bg_hex"], float(args.get("min_ratio", 4.5))),
    },
    "generate_floorplan": {
        "description": "Generate a 12/8/4-column responsive spatial floorplan and ASCII blueprint.",
        "handler": lambda args: tool_generate_floorplan(args["title"], args.get("layout", "landing")),
    },
    "validate_tokens": {
        "description": "Validate W3C DTCG tokens and theme contrast pairs (>= 4.5:1).",
        "handler": lambda args: tool_validate_tokens(args.get("tokens_path", "tokens/tokens.dtcg.json")),
    },
    "list_findings": {
        "description": "List structured UI/UX findings for a target, optionally filtered by severity.",
        "handler": lambda args: tool_list_findings(args["target"], args.get("severity")),
    },
}


def handle_jsonrpc(req: Dict[str, Any]) -> Dict[str, Any]:
    method = req.get("method", "")
    req_id = req.get("id")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "open-incursion-uiux-mcp", "version": (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip() if (REPO_ROOT / "VERSION").exists() else "0.1.0"},
            },
        }
    if method == "tools/list":
        tools = [
            {"name": name, "description": meta["description"], "inputSchema": {"type": "object"}}
            for name, meta in TOOLS_REGISTRY.items()
        ]
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}
    if method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        if name not in TOOLS_REGISTRY:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unknown tool: {name}"}}
        out = TOOLS_REGISTRY[name]["handler"](args)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]},
        }
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}


def main() -> int:
    for raw in sys.stdin:
        line = raw.strip()
        if not line:
            continue
        req = json.loads(line)
        if "id" not in req:
            continue
        resp = handle_jsonrpc(req)
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
