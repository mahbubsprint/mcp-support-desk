"""Ask Claude one question from code, on the Claude Code login.

Everywhere else in this project a person types and Claude calls our tools. Here
our own script is the one asking, so it runs `claude -p` directly. That uses the
same subscription the Claude app is signed into - no API key.
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path


class ClaudeError(Exception):
    """claude is missing, signed out, or did not return a usable answer."""


def ask(system: str, prompt: str, schema: dict, model: str = "claude-haiku-5-5") -> dict:
    """One prompt in, one object matching schema out."""
    exe = shutil.which("claude")
    if exe is None:
        raise ClaudeError("claude is not on PATH. Install Claude Code and run /login once.")

    with tempfile.TemporaryDirectory() as tmp:
        # The system prompt carries every tool description. Long text on a Windows
        # command line gets cut or mangled, so it goes in a file instead.
        system_file = Path(tmp) / "system.txt"
        system_file.write_text(system, encoding="utf-8")

        try:
            result = subprocess.run(
                [
                    exe, "-p",
                    "--model", model,
                    "--effort", "low",
                    "--tools", "",            # answer only, no file or shell access
                    "--strict-mcp-config",    # don't load support-desk into the judge
                    "--no-session-persistence",
                    "--output-format", "json",
                    "--system-prompt-file", str(system_file),
                    "--json-schema", json.dumps(schema),
                ],
                input=prompt,
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=tmp,  # keep this repo's CLAUDE.md out of the judge's context
                timeout=120,
            )
        except subprocess.TimeoutExpired as exc:
            raise ClaudeError("claude took over 120s to answer") from exc

    if result.returncode != 0:
        raise ClaudeError(f"claude exited {result.returncode}: {(result.stderr or result.stdout).strip()[:300]}")

    reply = json.loads(result.stdout)
    if reply.get("is_error") or reply.get("structured_output") is None:
        raise ClaudeError(f"no structured answer: {reply.get('result')}")

    return reply["structured_output"]
