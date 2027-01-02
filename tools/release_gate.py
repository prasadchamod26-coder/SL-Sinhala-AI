"""Exit 0 when a trained model is good enough to replace the one the app downloads.

python tools/release_gate.py metrics.json

The limits are the first (6 layer, width 384) model's results at step 695,573.
"""
import json
import sys

MAXIMUM_LOSS = 1.69
MINIMUM_EXAM = 80.0
MINIMUM_REASONING = 70.0


def passes(metrics):
    return (metrics["validation_loss"] <= MAXIMUM_LOSS
            and metrics["exam"]["marks_percent"] >= MINIMUM_EXAM
            and metrics["reasoning"]["marks_percent"] >= MINIMUM_REASONING)


if __name__ == "__main__":
    try:
        with open(sys.argv[1], encoding="utf-8") as stream:
            good = passes(json.load(stream))
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"release gate: cannot read the results ({error})")
        good = False
    print("release gate:", "passed" if good else "not passed, the app keeps its current model")
    sys.exit(0 if good else 1)
