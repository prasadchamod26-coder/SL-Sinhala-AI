"""Independent local orchestration core for SL Sinhala AI."""
from app.goals import INITIAL_GOALS
from app.memory import Memory
from app.planner import GoalPlanner
from app.policy import check_request
from app.self_improvement import review_capabilities
from app.self_code_writer import write_self_code_drafts
from app.feature_drafter import FEATURE_TEMPLATES, review_feature_draft, write_feature_draft


class SeedAgent:
    def __init__(self, memory: Memory, project_root: str = "."):
        self.memory = memory
        self.project_root = project_root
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

    def _feature_reply(self, feature_name: str):
        if not feature_name:
            return (
                "දැනට සකස් කළ හැකි feature templates: "
                + ", ".join(sorted(FEATURE_TEMPLATES))
                + ". උදාහරණය: feature: slugify"
            )
        try:
            result = write_feature_draft(feature_name, self.project_root)
        except ValueError as exc:
            return f"Feature draft සකස් කළ නොහැක: {exc}"
        return (
            f"{result['feature_name']} සඳහා Python code draft එක syntax පරීක්ෂාව සමඟ සකස් කළා.\n"
            f"වාර්තාව: {result['report_path']}\n"
            "ආරක්ෂාව: Python source ගොනුවක් නිර්මාණය කළේවත් code ධාවනය/යෙදවීම කළේවත් නැහැ. "
            "මිනිස් සමාලෝචනය සහ අනුමැතිය අවශ්‍යයි."
        )

    def _feature_review_reply(self):
        try:
            result = review_feature_draft(self.project_root)
        except ValueError as exc:
            return f"Feature draft සමාලෝචනය කළ නොහැක: {exc}"
        return (
            f"{result['feature_name']} draft වාර්තාව නැවත පරීක්ෂා කළා.\n"
            f"වාර්තාව: {result['report_path']}\n"
            "Digest, allowlist සහ AST පරීක්ෂා සාර්ථකයි.\n"
            "ආරක්ෂාව: code ධාවනය කළේවත් යෙදුවේවත් නැහැ; මිනිස් අනුමැතිය තවම අවශ්‍යයි."
        )

    def _self_code_reply(self):
        result = write_self_code_drafts(self.project_root)
        if result["candidate_bundle_count"]:
            detail = (
                f"දැනට සහාය දක්වන දෝෂ සඳහා candidate code bundle "
                f"{result['candidate_bundle_count']}ක් සකස් කළා."
            )
        else:
            detail = (
                "දැනට ස්වයංක්‍රීයව code draft කළ හැකි සහාය දක්වන දෝෂයක් "
                "හමු වුණේ නැහැ."
            )
        return (
            "මම මගේ Python ව්‍යාපෘති කේතය ස්ථිතිකව පරීක්ෂා කර candidate code සකස් කළා.\n"
            f"{detail}\n"
            f"වාර්තාව: {result['report_path']}\n"
            "සීමාව: දෝෂ repair එක තවම mutable list/dict/set default සඳහා පමණයි. "
            "සීමිත feature templates සඳහා 'feature: [නම]' භාවිත කළ හැකියි; "
            "නිදහස් ආකාරයේ ඕනෑම feature එකක් තනිවම නිර්මාණය කිරීම තවම කළ නොහැකියි.\n"
            "ආරක්ෂාව: මුල් source files වෙනස් කළේ නැහැ; candidate code ධාවනය "
            "හෝ යෙදවීම කළේ නැහැ. මිනිස් සමාලෝචනය අවශ්‍යයි."
        )

    def _memory_search_reply(self, query: str):
        if not query.strip():
            return "මතකයෙන් සෙවීමට 'මතකයෙන් සොයන්න: [මාතෘකාව]' ලෙස ලියන්න."
        matches = self.memory.search_memories(query, limit=5)
        if not matches:
            return "මෙම මාතෘකාවට ගැළපෙන සුරැකි මතකයක් හමු වුණේ නැහැ."
        lines = ["අදාළ සුරැකි මතක:"]
        for index, item in enumerate(matches, 1):
            lines.append(
                f"{index}. [{item['category']}] {item['content']} "
                f"(ගැළපීම: {item['relevance']:.0%})"
            )
        lines.append("සටහන: මෙය වචන-ගැළපීම මත පදනම් වූ සෙවීමක් මිස අර්ථමය අවබෝධයක් නොවේ.")
        return "\n".join(lines)

    def _status_reply(self):
        return (
            "සිංහල දත්ත ස්වයංක්‍රීයකරණයේ ප්‍රගතිය: 15%\n"
            "සම්පූර්ණයි: අදියර 1 (මූලාශ්‍ර සොයාගැනීම — 5%), "
            "අදියර 2 (බලපත්‍ර/අයිතිවාසිකම් මූලික පරීක්ෂාව — 10%).\n"
            "දැනට: අදියර 3 (පෞද්ගලිකත්වය සහ නීතිමය අනුමැතිය) — ක්‍රියාත්මකයි; "
            "සම්පූර්ණ බව තහවුරු කර නැහැ.\n"
            "ඉතිරි: 85%. අනුමත නොකළ දත්ත බාගත කිරීම හෝ පුහුණුව සඳහා භාවිත කිරීම සිදු නොවේ."
        )

    def _self_learning_reply(self):
        return (
            "ඔව්, ස්වයං-ඉගෙනීම අපගේ අවසාන ඉලක්කයේ කොටසක්. නමුත් දැනට මට "
            "තනිවම නව දත්ත ඉගෙනගෙන මගේ ආකෘතිය යාවත්කාලීන කිරීමේ හැකියාව තවම නැහැ.\n"
            "දැනට ක්‍රියාත්මක වන්නේ මූලාශ්‍ර සොයාගැනීම, බලපත්‍ර පරීක්ෂාව සහ "
            "පෞද්ගලිකත්ව/නීතිමය අවදානම් පරීක්ෂාව සඳහා වූ සීමිත ස්වයංක්‍රීයකරණයයි.\n"
            "දත්ත හිමිකරුගේ අවසර සහ අවශ්‍ය මිනිස් අනුමැතිය තහවුරු වූ පසුව පමණක් "
            "දත්ත ලබාගෙන පිරිසිදු කර, පරීක්ෂා කර, පුහුණුවට සූදානම් කළ හැකියි. "
            "දැනට සැබෑ Sinhala model training එකක් සිදු වී නැහැ."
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
                "දැනට මට කළ හැක්කේ:\n"
                "• ඔබගේ පණිවිඩ දේශීය මතකයේ සුරැකීම (හිස් පණිවිඩ සුරකන්නේ නැහැ).\n"
                "• ඔබගේ ඉලක්ක කාර්යයන් 5ක සැලැස්මකට බෙදීම.\n"
                "• ඉලක්ක, කාර්යයන් සහ බලාපොරොත්තු වන අනුමැති පිළිබඳ තත්ත්වය පෙන්වීම.\n"
                "• ව්‍යාපෘතියේ නීති අනුව සීමිත තීරණ ගැනීම.\n"
                "තවම මට සාමාන්‍ය ප්‍රශ්නවලට පුළුල් දැනුමෙන් පිළිතුරු දීමට හෝ "
                "ස්වාධීනව නව කරුණු තේරුම් ගැනීමට හැකියාව නැහැ."
            )

        if lowered.startswith(("මතකයෙන් සොයන්න:", "search memory:", "memory search:")):
            return self._memory_search_reply(cleaned.split(":", 1)[1].strip())

        if lowered in {"review-feature-draft", "review feature draft", "draft-review", "draft සමාලෝචනය"}:
            return self._feature_review_reply()

        if lowered.startswith(("feature:", "විශේෂාංගය:")):
            return self._feature_reply(cleaned.split(":", 1)[1].strip())

        if any(term in lowered for term in (
            "මගේ code", "මගේ කේත", "code ලිය", "කේතය ලිය",
            "කේතය වැඩිදියුණු", "තමන්ගේ code", "write code",
            "write your own code", "self-write-code",
        )):
            return self._self_code_reply()

        if any(term in lowered for term in (
            "self learning", "self-learning", "ස්වයං ඉගෙන", "ස්වයං-ඉගෙන",
            "තමන්ම ඉගෙන", "ඔයාට ඉගෙනගන්න", "ඔබට ඉගෙනගන්න",
        )):
            return self._self_learning_reply()

        if any(word in lowered for word in ("තත්ත්වය", "ප්‍රගතිය", "progress", "status")):
            return self._status_reply()

        if lowered in {"උදව්", "help", "commands", "විධාන"}:
            return (
                "ඔබට මගෙන් මෙහෙම ඉල්ලන්න පුළුවන්:\n"
                "• 'ඔයා කවුද?' — මගේ හැඳින්වීම.\n"
                "• 'ඔයාට මොනවද පුළුවන්?' — හැකියාවන්.\n"
                "• 'මගේ ව්‍යාපෘතියේ ප්‍රගතිය කියන්න' — දේශීය කාර්ය තත්ත්වය.\n"
                "• 'සැලසුම්: [ඔබගේ ඉලක්කය]' — ඉලක්ක සැලැස්මක්.\n"
                "• 'exit' — සංවාදයෙන් පිටවීම."
            )

        if cleaned.startswith("plan:") or cleaned.startswith("සැලසුම්:"):
            goal = cleaned.split(":", 1)[1].strip()
            if not goal:
                return "සැලැස්මක් සෑදීමට 'සැලසුම්: [ඔබගේ ඉලක්කය]' ලෙස ලියන්න."
            return self.plan_goal(goal)

        matches = self.memory.search_memories(cleaned, limit=3)
        self.memory.remember("observation", cleaned)
        if matches:
            lines = ["මෙයට සම්බන්ධ පැරණි මතක කිහිපයක් හමු වුණා:"]
            lines.extend(
                f"- [{item['category']}] {item['content']}"
                for item in matches
            )
            lines.append(
                "මෙය වචන-ගැළපීම පමණයි; මට තවම පුළුල් භාෂා අවබෝධයෙන් "
                "ඔබගේ ප්‍රශ්නයට පිළිතුරු සැකසිය නොහැක."
            )
            return "\n".join(lines)
        return (
            "ඔබගේ පණිවිඩය දේශීය මතකයට සුරැකුවා.\n"
            "මට තවම මේ ප්‍රශ්නයේ අර්ථය පුළුල් භාෂා අවබෝධයකින් විශ්ලේෂණය කළ නොහැක. "
            "දැනට 'උදව්' ලෙස ලියන්න, නැත්නම් 'සැලසුම්: [ඉලක්කය]' භාවිත කරන්න."
        )
