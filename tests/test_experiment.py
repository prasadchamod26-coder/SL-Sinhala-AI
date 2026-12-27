import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "experiment", Path(__file__).resolve().parent.parent / "kaggle" / "experiment.py")
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)
SETTINGS = {"lr": 3e-4, "weight_decay": 0.1}


def result(name, loss):
    return {"name": name, "validation_loss": loss, **SETTINGS}


class ExperimentTests(unittest.TestCase):
    def test_proposals_include_champion_and_three_different_candidates(self):
        trials = experiment.propose(SETTINGS, 5)
        self.assertEqual("champion", trials[0]["name"])
        self.assertEqual(4, len({(t["lr"], t["weight_decay"]) for t in trials}))

    def test_only_a_clear_gain_replaces_the_champion(self):
        self.assertIsNone(experiment.decide([result("champion", 3.0), result("candidate-1", 2.99)]))
        best = experiment.decide([result("champion", 3.0), result("candidate-1", 2.9)])
        self.assertEqual("candidate-1", best["name"])

    def test_missing_champion_changes_nothing(self):
        self.assertIsNone(experiment.decide([result("candidate-1", 1.0)]))
