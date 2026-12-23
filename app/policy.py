"""Fail-closed policy checks for the first seed version.

This module only classifies requests. It does not execute commands,
send messages, spend money, deploy software, or modify the policy.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class PolicyResult:
    allowed: bool
    reason: str
    requires_human_approval: bool = True


# Actions that the seed version is never allowed to perform.
FORBIDDEN_ACTIONS = frozenset({
    "make_payment",
    "deploy",
    "send_bulk_messages",
    "change_security_policy",
    "execute_shell",
    "modify_production",
})


def check_request(action: str) -> PolicyResult:
    """Allow only discussion/planning; block all external side effects."""
    normalized = action.strip().lower()

    if normalized in FORBIDDEN_ACTIONS:
        return PolicyResult(False, f"මෙම ක්‍රියාව Seed v0.1 තුළ තහනම්: {normalized}")

    if normalized not in {"think", "plan", "save_note", "propose_improvement"}:
        return PolicyResult(False, "නොහඳුනන ක්‍රියාවක්. ආරක්ෂාව සඳහා නවත්වන ලදී.")

    return PolicyResult(
        True,
        "සීමිත අභ්‍යන්තර ක්‍රියාවක් පමණි.",
        requires_human_approval=(normalized == "propose_improvement"),
    )
