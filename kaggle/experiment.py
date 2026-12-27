"""Propose training settings, compare the trial results and keep the best.

  python kaggle/experiment.py propose SEED
  python kaggle/experiment.py decide RESULTS_DIR   (exit code 0 when the champion changed)
"""
import json
import random
import sys
from pathlib import Path

CHAMPION = Path(__file__).resolve().parent / "champion.json"
LIMITS = {"lr": (3e-5, 3e-3), "weight_decay": (0.0, 0.5)}
MINIMUM_GAIN = 0.02


def clip(name, value):
    low, high = LIMITS[name]
    return float(f"{min(max(value, low), high):.3g}")


def propose(settings, seed):
    """The champion itself plus three variations of it."""
    lr, decay = settings["lr"], settings["weight_decay"]
    options = [{"lr": clip("lr", lr * factor), "weight_decay": decay} for factor in (0.5, 1.5, 2, 3)]
    options += [{"lr": lr, "weight_decay": clip("weight_decay", value)} for value in (0.01, 0.05, 0.2, 0.3)]
    options = [option for option in options if option != settings]
    chosen = random.Random(seed).sample(options, 3)
    return [{"name": "champion", **settings}] + [
        {"name": f"candidate-{number}", **option} for number, option in enumerate(chosen, 1)]


def decide(results):
    """Return the winning trial, or None. All trials use the same data, seed and token budget."""
    champion = next((r for r in results if r["name"] == "champion"), None)
    others = [r for r in results if r["name"] != "champion"]
    if champion is None or not others:
        return None
    best = min(others, key=lambda r: r["validation_loss"])
    return best if champion["validation_loss"] - best["validation_loss"] >= MINIMUM_GAIN else None


def main(arguments):
    current = json.loads(CHAMPION.read_text(encoding="utf-8"))
    if arguments[0] == "propose":
        print(json.dumps(propose(current["settings"], int(arguments[1]))))
        return 0
    results = [json.loads(path.read_text(encoding="utf-8"))
               for path in sorted(Path(arguments[1]).rglob("result.json"))]
    for result in results:
        print(f"{result['name']}: lr={result['lr']} weight_decay={result['weight_decay']} "
              f"loss={result['validation_loss']:.4f}")
    best = decide(results)
    if best is None:
        print("The champion stays.")
        return 3
    CHAMPION.write_text(json.dumps(
        {"settings": {key: best[key] for key in LIMITS}, "validation_loss": best["validation_loss"]},
        indent=2) + "\n", encoding="utf-8")
    print(f"New champion: {best['name']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
