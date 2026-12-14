"""Which frontmatter keys each profile accepts."""

from __future__ import annotations

from dataclasses import dataclass

SPEC_KEYS = frozenset(
    {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
)
CLAUDE_KEYS = frozenset(
    {
        "argument-hint",
        "disable-model-invocation",
        "user-invocable",
        "model",
        "context",
        "agent",
        "hooks",
    }
)
BOOLEAN_KEYS = ("disable-model-invocation", "user-invocable")
STRING_KEYS = ("argument-hint", "model", "agent")


@dataclass(frozen=True)
class Profile:
    name: str
    allowed: frozenset[str]
    unknown_level: str  # "error" or "warn"
    vendor_types: bool  # check the types of the Claude Code fields when they are present


PROFILES = {
    "spec": Profile("spec", SPEC_KEYS, "error", False),
    "claude-code": Profile("claude-code", SPEC_KEYS | CLAUDE_KEYS, "error", True),
    "lenient": Profile("lenient", SPEC_KEYS | CLAUDE_KEYS, "warn", True),
}


def get(name: str) -> Profile:
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError(
            f"unknown profile '{name}' (choose spec, claude-code or lenient)"
        ) from None
