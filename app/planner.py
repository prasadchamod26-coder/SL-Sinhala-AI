"""Deterministic goal decomposition for the first independent AI core.

This is a transparent planning algorithm, not a trained language model.
It creates reviewable steps and never executes external actions.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class PlannedTask:
    title: str
    description: str
    phase: str
    priority: int = 3

    def as_dict(self):
        return {
            "title": self.title,
            "description": self.description,
            "phase": self.phase,
            "priority": self.priority,
        }


class GoalPlanner:
    def decompose(self, goal: str):
        cleaned = " ".join(goal.strip().split())
        if not cleaned:
            raise ValueError("ඉලක්කය හිස් විය නොහැක.")

        # Generic, domain-neutral stages. The goal text remains attached to
        # every step so that later evaluators can assess relevance.
        stages = [
            ("අර්ථ දැක්වීම", "ඉලක්කයේ අවසාන ප්‍රතිඵලය, සීමාවන් සහ සාර්ථකත්ව මිනුම පැහැදිලි කරන්න.", 1),
            ("තොරතුරු රැස් කිරීම", "අවශ්‍ය දත්ත සහ විශ්වාසදායක මූලාශ්‍ර හඳුනාගෙන හිඩැස් සටහන් කරන්න.", 2),
            ("කාර්ය සැලසුම", "ඉලක්කය කුඩා, පරීක්ෂා කළ හැකි කාර්යයන්ට බෙදා අනුපිළිවෙළ සකස් කරන්න.", 2),
            ("කුඩා පරීක්ෂණය", "අඩු අවදානම් සහිත කුඩා පරීක්ෂණයක් සැලසුම් කර ප්‍රතිඵල මැනීමට ක්‍රමයක් තීරණය කරන්න.", 3),
            ("ප්‍රතිඵල ඇගයීම", "ලැබුණු සාක්ෂි අනුව ඉලක්කය, උපකල්පන සහ ඊළඟ පියවර නැවත සලකා බලන්න.", 3),
        ]
        return [
            PlannedTask(
                title=f"{cleaned[:70]} — {phase}",
                description=f"ප්‍රධාන ඉලක්කය: {cleaned}\n{detail}",
                phase=phase,
                priority=priority,
            )
            for phase, detail, priority in stages
        ]

    def summarize(self, goal: str, tasks):
        lines = [f"ඉලක්කය: {goal}", "යෝජිත පියවර:"]
        lines.extend(f"{i}. [{task.phase}] {task.title}" for i, task in enumerate(tasks, 1))
        lines.append("මෙය සැලැස්මක් පමණි; කිසිදු බාහිර ක්‍රියාවක් ස්වයංක්‍රීයව සිදු නොවේ.")
        return "\n".join(lines)
