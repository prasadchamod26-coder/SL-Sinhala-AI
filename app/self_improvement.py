"""Self-improvement proposals only; no self-modifying execution."""


def review_capabilities():
    """Return a small, human-reviewable improvement backlog."""
    return [
        {
            "title": "Connect a language model",
            "reason": "The seed currently has no reasoning model connection.",
            "risk": "medium",
            "needs_human_approval": True,
        },
        {
            "title": "Add automated tests",
            "reason": "Tests are needed before adding tools or changing code.",
            "risk": "low",
            "needs_human_approval": True,
        },
        {
            "title": "Add a customer-value experiment",
            "reason": "Revenue should come from a useful service validated with real users.",
            "risk": "low",
            "needs_human_approval": True,
        },
    ]
