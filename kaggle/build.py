"""Assemble the single-file Kaggle kernel: python kaggle/build.py USER OUTPUT_DIR [--resume]."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# "-v2" is the bigger model; the first model's notebook and checkpoint are left as they are.
KERNEL, DATASET = "sl-sinhala-ai-train-v2", "sl-sinhala-ai-checkpoint-v2"


def build(user, output, resume=False):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    tokenizer = "\n\n".join(
        (ROOT / path).read_text(encoding="utf-8") for path in ("app/tokenizer.py", "app/sinhala_exam.py", "app/qa_data.py", "app/reasoning.py"))
    script = (ROOT / "kaggle/train.py").read_text(encoding="utf-8")
    script = "".join(line for line in script.splitlines(True) if not line.startswith("from app."))
    champion = json.loads((ROOT / "kaggle/champion.json").read_text(encoding="utf-8"))
    script = script.replace("TUNED = {}", f"TUNED = {champion['settings']!r}", 1)
    lines = (ROOT / "data/owner_qa.jsonl").read_text(encoding="utf-8").splitlines()
    pairs = [(row["question"], row["answer"]) for row in map(json.loads, filter(None, lines))]
    script = script.replace("OWNER_PAIRS = []", f"OWNER_PAIRS = {pairs!r}", 1)
    if resume:
        script = script.replace("EXPECT_CHECKPOINT = False", "EXPECT_CHECKPOINT = True", 1)
    marker = 'if __name__ == "__main__":'
    body, entry = script.rsplit(marker, 1)
    (output / "train.py").write_text(f"{tokenizer}\n\n{body}{marker}{entry}", encoding="utf-8")
    metadata = {
        "id": f"{user}/{KERNEL}", "title": KERNEL, "code_file": "train.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [f"{user}/{DATASET}"] if resume else [],
    }
    (output / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], "--resume" in sys.argv[3:])
