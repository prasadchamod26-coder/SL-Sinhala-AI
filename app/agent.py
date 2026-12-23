"""First safe orchestration loop for SL Sinhala AI."""

from app.goals import INITIAL_GOALS
from app.memory import Memory
from app.policy import check_request
from app.self_improvement import review_capabilities


class SeedAgent:
    def __init__(self, memory: Memory):
        self.memory = memory

    def status(self):
        return {
            "name": "SL Sinhala AI",
            "version": "0.1.0",
            "goals": INITIAL_GOALS,
            "improvements": review_capabilities(),
            "recent_memory": self.memory.recent(5),
        }

    def handle(self, user_text: str) -> str:
        decision = check_request("think")
        if not decision.allowed:
            return decision.reason

        cleaned = user_text.strip()
        if not cleaned:
            return "කරුණාකර කාර්යයක් ලියන්න."

        self.memory.remember("user_request", cleaned)
        return (
            "ඔබගේ ඉල්ලීම සුරැකුවා.\n"
            "මෙය Seed v0.1 පමණයි; තවම බාහිර ක්‍රියා සිදුකරන්නේ නැහැ.\n"
            "ඊළඟ පියවර: ඉල්ලීම විශ්ලේෂණය කර ආරක්ෂිත සැලැස්මක් යෝජනා කිරීම."
        )
