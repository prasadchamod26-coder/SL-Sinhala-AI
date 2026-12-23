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
            self.assertGreaterEqual(len(memory.goals()), 3)
            reply = agent.handle("මේක මතක තබාගන්න")
            self.assertIn("සුරැකුවා", reply)
            self.assertEqual(memory.recent(1)[0]["content"], "මේක මතක තබාගන්න")

    def test_plan_is_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            memory = Memory(Path(folder) / "core.db")
            agent = SeedAgent(memory)
            reply = agent.plan_goal("Create a verified Sinhala corpus")
            self.assertIn("යෝජිත පියවර", reply)
            self.assertEqual(len(memory.tasks()), 20)


if __name__ == "__main__":
    unittest.main()
