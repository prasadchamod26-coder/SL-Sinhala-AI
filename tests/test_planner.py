import tempfile
import unittest
from pathlib import Path

from app.agent import SeedAgent
from app.memory import Memory
from app.planner import GoalPlanner


class PlannerTests(unittest.TestCase):
    def test_decomposes_goal_into_five_stages(self):
        tasks = GoalPlanner().decompose("Build a Sinhala learning dataset")
        self.assertEqual(len(tasks), 5)
        self.assertEqual(tasks[0].phase, "අර්ථ දැක්වීම")
        self.assertIn("Build a Sinhala learning dataset", tasks[0].description)

    def test_rejects_empty_goal(self):
        with self.assertRaises(ValueError):
            GoalPlanner().decompose("  ")

    def test_agent_persists_goals_and_observations(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            agent = SeedAgent(memory)
            goals = memory.goals()
            self.assertGreaterEqual(len(goals), 4)
            income_goal = next(g for g in goals if g["title"] == "මාස 12 තුළ AI ස්වයං ආදායම")
            self.assertIn("මාස 12ක් ඇතුළත", income_goal["description"])
            self.assertIn("මිනිස් අනුමැතිය", income_goal["description"])
            reply = agent.handle("මේක මතක තබාගන්න")
            self.assertIn("සුරැකුවා", reply)
            self.assertEqual(memory.recent(1)[0]["content"], "මේක මතක තබාගන්න")

    def test_agent_adds_new_mission_goal_to_existing_database_without_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            memory.create_goal("පැරණි පරිශීලක ඉලක්කය", "පැරණි විස්තර")
            SeedAgent(memory)
            first_titles = [goal["title"] for goal in memory.goals()]
            self.assertIn("පැරණි පරිශීලක ඉලක්කය", first_titles)
            self.assertIn("මාස 12 තුළ AI ස්වයං ආදායම", first_titles)
            self.assertEqual(len(first_titles), 5)
            SeedAgent(memory)
            second_titles = [goal["title"] for goal in memory.goals()]
            self.assertEqual(len(second_titles), 5)
            self.assertEqual(len(second_titles), len(set(second_titles)))

    def test_plan_is_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            agent = SeedAgent(memory)
            reply = agent.plan_goal("Create a verified Sinhala corpus")
            self.assertIn("යෝජිත පියවර", reply)
            self.assertEqual(len(memory.tasks()), 25)

    def test_greeting_and_identity_have_direct_sinhala_replies(self):
        with tempfile.TemporaryDirectory() as folder:
            agent = SeedAgent(Memory(Path(folder) / "core.db"))
            self.assertIn("ආයුබෝවන්", agent.handle("ආයුබෝවන්"))
            self.assertIn("SL Sinhala AI", agent.handle("ඔයා කවුද?"))

    def test_capabilities_and_help_are_explained(self):
        with tempfile.TemporaryDirectory() as folder:
            agent = SeedAgent(Memory(Path(folder) / "core.db"))
            self.assertIn("මතකයේ", agent.handle("ඔයාට මොනවද පුළුවන්?"))
            self.assertIn("සැලසුම්:", agent.handle("උදව්"))

    def test_blank_message_is_not_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            agent = SeedAgent(memory)
            before = len(memory.recent(100))
            self.assertIn("පණිවිඩයක්", agent.handle("   "))
            self.assertEqual(len(memory.recent(100)), before)

    def test_self_learning_question_is_explained_without_claiming_training(self):
        with tempfile.TemporaryDirectory() as folder:
            agent = SeedAgent(Memory(Path(folder) / "core.db"))
            reply = agent.handle("ඔයාට self learning හැකියාව තියේද")
            self.assertIn("හැකියාව තවම නැහැ", reply)
            self.assertIn("model training", reply)

    def test_progress_reports_fixed_twelve_stage_roadmap(self):
        with tempfile.TemporaryDirectory() as folder:
            agent = SeedAgent(Memory(Path(folder) / "core.db"))
            reply = agent.handle("මගේ ව්‍යාපෘතියේ ප්‍රගතිය කියන්න.")
            self.assertIn("15%", reply)
            self.assertIn("85%", reply)
            self.assertIn("අදියර 3", reply)

    def test_progress_question_with_sentence_is_recognized(self):
        with tempfile.TemporaryDirectory() as folder:
            agent = SeedAgent(Memory(Path(folder) / "core.db"))
            self.assertIn("Core තත්ත්වය", agent.handle("මගේ ව්‍යාපෘතියේ ප්‍රගතිය කියන්න."))


if __name__ == "__main__":
    unittest.main()
