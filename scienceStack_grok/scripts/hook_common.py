#!/usr/bin/env python3
r"""
hook_common.py - what every scienceStack hook script shares. Standard library only.

Grok hook protocol (checked against the documentation, Grok 2.1.310):
  PreToolUse   stdin {"hook_event_name", "tool_name", "tool_input", "cwd", "session_id", ...};
               stdout {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask"|"deny"|"allow",
               "permissionDecisionReason": ...}}. Several matching hooks run in parallel; deny beats ask beats allow.
  PostToolUse  stdin additionally "tool_response"; it cannot block (the tool already ran).
  Stop         stdin {"stop_hook_active", "last_assistant_message", "background_tasks", ...};
               stdout {"decision": "block", "reason": ...} keeps Claude working. Grok stops blocking after 8
               consecutive continuations. It does not run when the user interrupts.
  A hook that crashes, times out, or prints invalid output does not block the action. Grok fails open
  in that case and does not honor Claude's "onFailure" field.

Fail closed only after this code is running: a script error is turned into an "ask" prompt that shows the error.
Escape hatch for the person, not for an agent: SCIENCESTACK_HOOKS=off in Grok's environment turns the
hooks into no-ops, and `grok plugin disable sciencestack` turns off everything.

Opt-in: the test/reference protection and the stop gate act only in a git project that has already started using
scienceStack verification, i.e. it contains reference-checks.json, test-ratchet-approvals.json or a .verification/
directory. Everywhere else they do nothing.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Optional

MARKERS = ("reference-checks.json", "test-ratchet-approvals.json", ".verification")
MAX_FINDINGS_SHOWN = 8


# bypassPermissions auto-approves an "ask". Grok's auto mode does not: an ask still reaches the person.
UNATTENDED_MODES = {"bypassPermissions"}


def unattended(payload: Dict[str, Any]) -> bool:
    return payload.get("permission_mode") in UNATTENDED_MODES


def hooks_disabled() -> bool:
    return os.environ.get("SCIENCESTACK_HOOKS", "").strip().lower() == "off"


# Grok's PreToolUse event uses its own tool names and also sends Claude's names.
# Matchers alias Write/Edit/Bash, but the payload's tool_name is the real one.
_TOOL_ALIASES = {
    "write": "Write",
    "search_replace": "Edit",
    "hashline_edit": "Edit",
    "StrReplace": "Edit",
    "run_terminal_command": "Bash",
    "Shell": "Bash",
}


def normalize_tool_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Copy a hook payload so the guards can read Grok and Claude tool names the same way.

    Grok sends snake_case aliases of the top-level keys. File tools use file_path plus content
    (write) or old_string/new_string (search_replace). A Cursor-shaped payload uses path and contents.
    """
    if not isinstance(payload, dict):
        return payload
    tool = payload.get("tool_name")
    if tool is None:
        tool = payload.get("toolName")
    raw_input = payload.get("tool_input")
    if raw_input is None and "toolInput" in payload:
        raw_input = payload.get("toolInput")
    # A non-object tool_input is left as-is so the guard fails closed instead of treating it as empty.
    tool_input = dict(raw_input) if isinstance(raw_input, dict) else raw_input
    if isinstance(tool_input, dict) and "file_path" not in tool_input:
        for key in ("path", "filePath"):
            if isinstance(tool_input.get(key), str):
                tool_input["file_path"] = tool_input[key]
                break
    if isinstance(tool_input, dict) and "content" not in tool_input and isinstance(tool_input.get("contents"), str):
        tool_input["content"] = tool_input["contents"]
    out = dict(payload)
    out["tool_name"] = _TOOL_ALIASES.get(tool, tool)
    out["tool_input"] = tool_input
    if "permission_mode" not in out and "permissionMode" in out:
        out["permission_mode"] = out["permissionMode"]
    if "session_id" not in out and "sessionId" in out:
        out["session_id"] = out["sessionId"]
    return out


def project_root(start: Path) -> Optional[Path]:
    """The git top level containing `start` (a file or directory), or None."""
    directory = start if start.is_dir() else start.parent
    while not directory.exists() and directory != directory.parent:
        directory = directory.parent
    try:
        done = subprocess.run(["git", "-C", str(directory), "rev-parse", "--show-toplevel"], capture_output=True,
                              text=True, timeout=10, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else None


def opted_in(root: Optional[Path]) -> bool:
    return root is not None and any((root / marker).exists() for marker in MARKERS)


def pre_tool_output(decision: str, reason: str) -> Dict[str, Any]:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                   "permissionDecisionReason": reason}}


def shorten(findings: list, limit: int = MAX_FINDINGS_SHOWN) -> str:
    shown = [f"- {text}" for text in findings[:limit]]
    if len(findings) > limit:
        shown.append(f"- ... and {len(findings) - limit} more")
    return "\n".join(shown)


def run_pre_tool_hook(decide: Callable[[Dict[str, Any]], Optional[Dict[str, str]]], name: str) -> int:
    """Read the payload, call decide(payload) -> None | {"decision": "ask"|"deny", "reason": ...}, print the decision.

    Empty stdin means "no payload": print nothing. Anything unexpected (bad JSON, an exception) becomes an ask with the
    error text, never a silent allow."""
    raw = sys.stdin.read()
    if not raw.strip():
        return 0
    try:
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            raise ValueError("the hook input is not a JSON object")
        result = decide(payload)
    except Exception as exc:                                       # fail closed
        result = {"decision": "ask", "reason": f"[scienceStack {name}] the hook itself failed ({type(exc).__name__}: {exc}); "
                                              "nothing could be checked for this tool call. Approve it only if you "
                                              "have looked at it yourself."}
    if result:
        print(json.dumps(pre_tool_output(result["decision"], result["reason"])))
    return 0


# --------------------------------------------------------------------------------------------------------------
# Per-session memory shared by the recorder and the stop gate
# --------------------------------------------------------------------------------------------------------------

DOC_SUFFIXES = (".md", ".rst", ".txt", ".tex", ".pdf", ".png", ".svg", ".jpg", ".gitignore")
IGNORED_PARTS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".verification", ".git"}


def state_dir() -> Path:
    base = os.environ.get("SCIENCESTACK_STATE_DIR")
    if base:
        return Path(base)
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "sciencestack" / "hooks"


def state_path(session_id: Any) -> Path:
    name = str(session_id or "no-session")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", name):
        name = hashlib.sha256(name.encode()).hexdigest()[:32]
    return state_dir() / (name + ".json")


def load_state(session_id: Any) -> Dict[str, Any]:
    try:
        data = json.loads(state_path(session_id).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(session_id: Any, state: Dict[str, Any]) -> None:
    path = state_path(session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=1, sort_keys=True))
    os.replace(tmp, path)
    for old in path.parent.glob("*.json"):                     # forget sessions older than 30 days
        try:
            if old != path and old.stat().st_mtime < path.stat().st_mtime - 30 * 86400:
                old.unlink()
        except OSError:
            pass


def evidence_log(root: Path) -> Path:
    """The evidence log of a project, as the stop gate reads it."""
    directory = os.environ.get("VERIFICATION_EVIDENCE_DIR")
    return Path(directory) / "log.jsonl" if directory else root / ".verification" / "log.jsonl"


def _line_hashes(log: Path) -> list:
    try:
        return [hashlib.sha256(raw).hexdigest() for raw in log.read_bytes().split(b"\n") if raw.strip()]
    except OSError:
        return []


def log_tail_problem(state: Dict[str, Any], root: Path) -> Optional[str]:
    """Why the log no longer holds what this session saw, or None.

    The hash chain of verification_evidence.py looks backwards, so dropping the newest lines leaves a valid log. The
    session's memory of the newest line it saw covers that hole. Same design as fortranBridge's claim_guard.py."""
    head = (state.get("log_heads") or {}).get(str(root))
    if not head:
        return None
    log = evidence_log(root)
    hashes = _line_hashes(log)
    if len(hashes) >= head["records"] and head["last"] in hashes:
        return None
    return (f"the evidence log {log} shrank or its tail was rewritten since this session saw it ({head['records']} records -> "
            f"{len(hashes)}); the local log is not evidence any more: re-run the checks")


def remember_log_head(state: Dict[str, Any], root: Path, *, rebase: bool = False) -> bool:
    """Remember the newest log line. A log that shrank keeps the old head until the stop gate has reported it (rebase=True).
    Returns True if the state changed."""
    if log_tail_problem(state, root) and not rebase:
        return False
    hashes = _line_hashes(evidence_log(root))
    heads = state.setdefault("log_heads", {})
    new = {"records": len(hashes), "last": hashes[-1]} if hashes else None
    if heads.get(str(root)) == new or (new is None and str(root) not in heads):
        return False
    if new is None:
        del heads[str(root)]
    else:
        heads[str(root)] = new
    return True


def counts_as_edit(rel: str) -> bool:
    """A project file whose change can make verification stale: not documentation, caches or the evidence directory."""
    parts = rel.split("/")
    return not any(part in IGNORED_PARTS for part in parts) and not rel.endswith(DOC_SUFFIXES)
