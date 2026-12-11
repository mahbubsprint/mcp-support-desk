"""The one function in this project that asks Claude something with no human
typing it in.

Everything else talks to Claude the other way round: a person pastes a message,
Claude calls our tools. Here it's reversed - our own code is the one asking - so
it needs a way in that isn't a chat window. That's what the bridge is for.
"""

import json
import os

import httpx


class BridgeDisabled(Exception):
    """CLAUDE_CODE_BRIDGE_ENABLED is not "true"."""


class BridgeError(Exception):
    """The bridge reached `claude`, but it failed - signed out, over quota, or
    the OS could not start the process."""


def ask(system: str, prompt: str, schema: dict, model: str = "claude-haiku-5-5") -> dict:
    """Send one single-shot, structured-output question through the bridge.

    Mirrors ask() in llm-lab: one prompt in, one object matching schema out. The
    difference is where it goes - the subscription bridge, not a paid API - and
    that the caller here is a plain script, not a person.
    """
    if os.environ.get("CLAUDE_CODE_BRIDGE_ENABLED", "").lower() != "true":
        raise BridgeDisabled(
            "CLAUDE_CODE_BRIDGE_ENABLED is not set to true. "
            "Start the bridge (py -3 bridge.py) and set it in .env."
        )

    url = os.environ.get("CLAUDE_CODE_BRIDGE_URL", "http://127.0.0.1:8791")

    try:
        response = httpx.post(
            f"{url}/generate",
            json={"system": system, "prompt": prompt, "schema": schema, "model": model, "effort": "low"},
            timeout=120.0,
        )
    except httpx.RequestError as exc:
        raise BridgeError(f"Could not reach the bridge at {url}: {exc}") from exc

    if response.status_code != 200:
        detail = response.json().get("error", response.text) if response.content else response.text
        raise BridgeError(f"Bridge returned {response.status_code}: {detail}")

    return response.json()["output"]
