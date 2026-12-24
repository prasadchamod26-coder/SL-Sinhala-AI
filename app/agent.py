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

    def _status_reply(self):
        data = self.status()
        return (
            "SL Sinhala AI Core තත්ත්වය\\n"
            f"ඉලක්ක: {data['goal_count']} | කාර්යයන්: {data['task_count']}\\n"
            f"සම්පූර්ණ කළ කාර්යයන්: {data['completed_tasks']}\\n"
            f"මිනිස් අනුමැතිය බලාපොරොත්තු වන ක්‍රියා: {data['pending_approvals']}\\n"
            "දැනට ක්‍රියාත්මක වන්නේ දේශීය නීති-පාදක reasoning/planning පද්ධතියකි."
        )

    def handle(self, user_text: str) -> str:
        decision = check_request("think")
        if not decision.allowed:
            return decision.reason
        cleaned = user_text.strip()
        if not cleaned:
            return "කරුණාකර පණිවිඩයක් ලියන්න."

        lowered = cleaned.lower().strip(" .!?。")
        if lowered in {"exit", "quit"}:
            return "පිටවීමට exit විධානය භාවිත කරන්න."

        greetings = {"ආයුබෝවන්", "හෙලෝ", "හායි", "hello", "hi", "hey"}
        if lowered in greetings or lowered.startswith(("ආයුබෝවන් ", "හෙලෝ ")):
            return (
                "ආයුබෝවන්! 🙏 මම SL Sinhala AI. "
                "දැනට මම දේශීය මතකය, ඉලක්ක කළමනාකරණය සහ සරල සැලසුම් සෑදීම "
                "සඳහා වූ ආරම්භක පද්ධතියක්. ඔබට මගෙන් දෙයක් අහන්න හෝ ඉලක්කයක් දෙන්න පුළුවන්."
            )

        if any(phrase in lowered for phrase in (
            "ඔයා කවුද", "ඔබ කවුද", "ඔයා මොකක්ද", "ඔබ මොකක්ද",
            "who are you", "what are you",
        )):
            return (
                "මම SL Sinhala AI — ඔබගේ ව්‍යාපෘතියේ දේශීය AI මූලික පද්ධතිය. "
                "මම දැනට SQLite මතකය, ඉලක්ක සහ කාර්යයන් කළමනාකරණය, "
                "සහ නීති-පාදක සැලසුම් භාවිත කරනවා. "
                "මම තවම පුළුල් භාෂා අවබෝධයක් ඇති විශාල භාෂා ආකෘතියක් නොවෙයි."
            )

        if any(phrase in lowered for phrase in (
            "මොනවද පුළුවන්", "මොනවාද පුළුවන්", "කරන්න පුළුවන්",
            "හැකියාවන්", "ඔයාට පුළුවන්", "what can you do", "your capabilities",
        )):
            return (
                "දැනට මට කළ හැක්කේ:\\n"
                "• ඔබගේ පණිවිඩ දේශීය මතකයේ සුරැකීම (හිස් පණිවිඩ සුරකන්නේ නැහැ).\\n"
                "• ඔබගේ ඉලක්ක කාර්යයන් 5ක සැලැස්මකට බෙදීම.\\n"
                "• ඉලක්ක, කාර්යයන් සහ බලාපොරොත්තු වන අනුමැති පිළිබඳ තත්ත්වය පෙන්වීම.\\n"
                "• ව්‍යාපෘතියේ නීති අනුව සීමිත තීරණ ගැනීම.\\n"
                "තවම මට සාමාන්‍ය ප්‍රශ්නවලට පුළුල් දැනුමෙන් පිළිතුරු දීමට හෝ "
                "ස්වාධීනව නව කරුණු තේරුම් ගැනීමට හැකියාව නැහැ."
            )

        if any(word in lowered for word in ("තත්ත්වය", "ප්‍රගතිය", "progress", "status")):
            return self._status_reply()

        if lowered in {"උදව්", "help", "commands", "විධාන"}:
            return (
                "ඔබට මගෙන් මෙහෙම ඉල්ලන්න පුළුවන්:\\n"
                "• 'ඔයා කවුද?' — මගේ හැඳින්වීම.\\n"
                "• 'ඔයාට මොනවද පුළුවන්?' — හැකියාවන්.\\n"
                "• 'මගේ ව්‍යාපෘතියේ ප්‍රගතිය කියන්න' — දේශීය කාර්ය තත්ත්වය.\\n"
                "• 'සැලසුම්: [ඔබගේ ඉලක්කය]' — ඉලක්ක සැලැස්මක්.\\n"
                "• 'exit' — සංවාදයෙන් පිටවීම."
            )

        if cleaned.startswith("plan:") or cleaned.startswith("සැලසුම්:"):
            goal = cleaned.split(":", 1)[1].strip()
            if not goal:
                return "සැලැස්මක් සෑදීමට 'සැලසුම්: [ඔබගේ ඉලක්කය]' ලෙස ලියන්න."
            return self.plan_goal(goal)

        self.memory.remember("observation", cleaned)
        return (
            "ඔබගේ පණිවිඩය දේශීය මතකයට සුරැකුවා.\\n"
            "මට තවම මේ ප්‍රශ්නයේ අර්ථය පුළුල් භාෂා අවබෝධයකින් විශ්ලේෂණය කළ නොහැක. "
            "දැනට 'උදව්' ලෙස ලියන්න, නැත්නම් 'සැලසුම්: [ඉලක්කය]' භාවිත කරන්න."
        )
