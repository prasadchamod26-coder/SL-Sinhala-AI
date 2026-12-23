"""Independent local orchestration core for SL Sinhala AI."""
from app.goals import INITIAL_GOALS
from app.memory import Memory
from app.planner import GoalPlanner
from app.policy import check_request
from app.self_improvement import review_capabilities


class SeedAgent:
    def __init__(self, memory: Memory):
        self.memory = memory
        self.planner = GoalPlanner()
        self._seed_goals_if_missing()

    def _seed_goals_if_missing(self):
        # Idempotent seed/migration: add newly introduced mission goals to
        # existing databases without deleting or duplicating user goals.
        existing_names = {goal["title"] for goal in self.memory.goals()}
        for goal in INITIAL_GOALS:
            if goal.name in existing_names:
                continue
            goal_id = self.memory.create_goal(goal.name, goal.target)
            self.memory.add_tasks(
                goal_id, [task.as_dict() for task in self.planner.decompose(goal.target)]
            )

    def status(self):
        goals = self.memory.goals()
        tasks = self.memory.tasks()
        completed = sum(1 for task in tasks if task["status"] == "done")
        return {
            "name": "SL Sinhala AI",
            "version": "0.2.0-core",
            "inference": "local deterministic engine; no external model",
            "goal_count": len(goals),
            "task_count": len(tasks),
            "completed_tasks": completed,
            "pending_approvals": len(self.memory.pending_approvals()),
            "recent_memory": self.memory.recent(5),
            "improvements": review_capabilities(),
        }

    def plan_goal(self, goal_text: str):
        decision = check_request("plan")
        if not decision.allowed:
            return decision.reason
        tasks = self.planner.decompose(goal_text)
        goal_id = self.memory.create_goal(goal_text, "User-provided goal; decomposition is a proposal.")
        self.memory.add_tasks(goal_id, [task.as_dict() for task in tasks])
        self.memory.remember("goal", goal_text)
        self.memory.record_decision(
            f"Created a five-stage plan for: {goal_text}",
            "Used the local, deterministic GoalPlanner; no external model was called.",
        )
        return self.planner.summarize(goal_text, tasks)

    def handle(self, user_text: str) -> str:
        decision = check_request("think")
        if not decision.allowed:
            return decision.reason
        cleaned = user_text.strip()
        if not cleaned:
            return "කරුණාකර ඉල්ලීමක් ලියන්න."

        lowered = cleaned.lower()
        if lowered in {"status", "තත්ත්වය", "ප්‍රගතිය", "progress"}:
            data = self.status()
            return (
                "SL Sinhala AI Core තත්ත්වය\n"
                f"ඉලක්ක: {data['goal_count']} | කාර්යයන්: {data['task_count']}\n"
                f"සම්පූර්ණ කළ කාර්යයන්: {data['completed_tasks']}\n"
                f"මිනිස් අනුමැතිය බලාපොරොත්තු වන ක්‍රියා: {data['pending_approvals']}\n"
                "දැනට ක්‍රියාත්මක වන්නේ දේශීය නීති-පාදක reasoning/planning පද්ධතියකි."
            )

        if cleaned.startswith("plan:") or cleaned.startswith("සැලසුම්:"):
            goal = cleaned.split(":", 1)[1].strip()
            return self.plan_goal(goal)

        self.memory.remember("observation", cleaned)
        return (
            "ඔබගේ පණිවිඩය දිගුකාලීන මතකයට සුරැකුවා.\n"
            "මට දැනට එය ස්වාධීනව පුළුල් භාෂා අවබෝධයකින් විශ්ලේෂණය කළ නොහැක. "
            "මෙම අදියරේදී මම දේශීය මතකය, ඉලක්ක සහ පැහැදිලි සැලසුම් නීති භාවිත කරමි.\n"
            "ඉලක්කයක් සඳහා සැලැස්මක් සෑදීමට 'සැලසුම්: [ඔබගේ ඉලක්කය]' ලෙස යොදන්න."
        )
