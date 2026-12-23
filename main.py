import argparse
import json
from pathlib import Path

from config.settings import DATA_DIR, DATABASE_PATH, LOG_DIR
from app.agent import SeedAgent
from app.dataset import load_jsonl, prepare_corpus, validate_records
from app.memory import Memory


def run_chat():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    agent = SeedAgent(Memory(DATABASE_PATH))
    print("\nSL Sinhala AI — Independent Core v0.3")
    print("පිටවීමට exit ලියන්න. මෙය දේශීය සැලසුම් සහ මතක පද්ධතියකි.")
    while True:
        user_text = input("\nඔබ: ").strip()
        if user_text.lower() == "exit":
            print("SL Sinhala AI: නැවත හමුවෙමු.")
            break
        print("\nSL Sinhala AI:", agent.handle(user_text))


def validate_command(path: str):
    records, parse_errors = load_jsonl(Path(path))
    result = validate_records(records)
    result["errors"] = parse_errors + result["errors"]
    result["status"] = "passed" if not result["errors"] else "rejected"
    result.pop("valid_records", None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "passed" else 1


def prepare_command(path: str, output_dir: str):
    result = prepare_corpus(Path(path), Path(output_dir))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "passed" else 1


def main():
    parser = argparse.ArgumentParser(description="SL Sinhala AI independent core")
    subparsers = parser.add_subparsers(dest="command")

    validate_parser = subparsers.add_parser("validate-corpus", help="Validate Sinhala JSONL records")
    validate_parser.add_argument("input", help="Input JSONL file")

    prepare_parser = subparsers.add_parser("prepare-corpus", help="Validate, deduplicate and split a corpus")
    prepare_parser.add_argument("input", help="Input JSONL file")
    prepare_parser.add_argument("--output-dir", default="data/prepared")

    args = parser.parse_args()
    if args.command == "validate-corpus":
        raise SystemExit(validate_command(args.input))
    if args.command == "prepare-corpus":
        raise SystemExit(prepare_command(args.input, args.output_dir))
    run_chat()


if __name__ == "__main__":
    main()
