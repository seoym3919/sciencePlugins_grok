#!/usr/bin/env python3
r"""
theoryExtractor Grok MCP server (JSON-RPC 2.0 over stdio).

Exposes 4 deterministic scientific reverse-engineering tools directly to Grok
without external MCP library dependencies:
- extract_codebase_theory
- decompile_stencil
- solve_buckingham_pi
- calculate_earthshine_straylight
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent

TOOLS = [
    {
        "name": "extract_codebase_theory",
        "description": "Scan a directory or source file to extract continuous LaTeX equations, CODATA/IAU constants, stencils, and BibTeX citations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "description": "Directory or file path to analyze."},
                "domain": {"type": "string", "description": "Optional scientific domain hint (e.g., Astrophysics, Optics, CFD)."},
            },
            "required": ["target"],
        },
    },
    {
        "name": "decompile_stencil",
        "description": "Decompile discrete 1D/2D finite-difference stencil weights into continuous differential operators and Taylor truncation error order.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "stencil": {"type": "string", "description": "Stencil specification (e.g., '-1:1, 0:-2, 1:1 / dx^2')."},
            },
            "required": ["stencil"],
        },
    },
    {
        "name": "solve_buckingham_pi",
        "description": "Compute dimensionless Buckingham Pi scaling groups from comma-separated variable=unit pairs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "variables": {"type": "string", "description": "Variable units (e.g., 'rho=M/L^3, v=L/T, D=L, mu=M/(L*T)')."},
            },
            "required": ["variables"],
        },
    },
    {
        "name": "calculate_earthshine_straylight",
        "description": "Compute spacecraft Earthshine irradiance, Harvey-Shack mirror BRDF, TIS, and off-axis Point Source Transmission (PST).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "altitude_km": {"type": "number", "description": "Orbit altitude in km (default: 550)."},
                "phase_deg": {"type": "number", "description": "Earth phase angle in degrees (default: 30)."},
                "off_axis_deg": {"type": "number", "description": "Off-axis straylight angle in degrees (default: 45)."},
                "sigma_rms_nm": {"type": "number", "description": "Mirror RMS roughness in nm (default: 1.2)."},
            },
        },
    },
]


def _run_script(script_name: str, args: list[str]) -> str:
    cmd = [sys.executable, str(SCRIPTS_DIR / script_name), *args]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    output = (res.stdout or "") + ("\n" + res.stderr if res.stderr else "")
    return output.strip() or "Completed with no output."


def _handle_tool_call(name: str, arguments: dict) -> dict:
    try:
        if name == "extract_codebase_theory":
            target = str(arguments.get("target", "."))
            cmd_args = [target]
            if arguments.get("domain"):
                cmd_args.extend(["--domain", str(arguments["domain"])])
            out = _run_script("reverse_theory_cli.py", cmd_args)
        elif name == "decompile_stencil":
            stencil = str(arguments.get("stencil", "-1:1, 0:-2, 1:1 / dx^2"))
            out = _run_script("stencil_analyzer.py", [stencil])
        elif name == "solve_buckingham_pi":
            variables = str(arguments.get("variables", ""))
            out = _run_script("buckingham_pi.py", ["--vars", variables])
        elif name == "calculate_earthshine_straylight":
            cmd_args = [
                "--altitude", str(arguments.get("altitude_km", 550.0)),
                "--phase", str(arguments.get("phase_deg", 30.0)),
                "--off-axis", str(arguments.get("off_axis_deg", 45.0)),
                "--sigma-rms", str(arguments.get("sigma_rms_nm", 1.2)),
            ]
            out = _run_script("earthshine_straylight_calculator.py", cmd_args)
        else:
            return {
                "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
                "isError": True,
            }
        return {"content": [{"type": "text", "text": out}], "isError": False}
    except Exception as exc:
        return {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True}


def _handle_request(req: dict) -> dict | None:
    method = req.get("method", "")
    req_id = req.get("id")

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "theoryextractor-mcp", "version": "0.4.0"},
            },
        }
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = req.get("params", {})
        result = _handle_tool_call(params.get("name", ""), params.get("arguments", {}) or {})
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    if req_id is not None:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    return None


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line or line.startswith("Content-Length:"):
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        resp = _handle_request(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
