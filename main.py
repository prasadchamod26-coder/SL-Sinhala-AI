import argparse, json
from pathlib import Path
from config.settings import DATA_DIR, DATABASE_PATH, LOG_DIR
from app.agent import SeedAgent
from app.dataset import load_jsonl, prepare_corpus, validate_records
from app.memory import Memory

def run_chat():
    DATA_DIR.mkdir(parents=True,exist_ok=True); LOG_DIR.mkdir(parents=True,exist_ok=True)
    agent=SeedAgent(Memory(DATABASE_PATH))
    print("\nSL Sinhala AI — Independent Core v0.3")
    print("පිටවීමට exit ලියන්න. මෙය දේශීය සැලසුම් සහ මතක පද්ධතියකි.")
    while True:
        text=input("\nඔබ: ").strip()
        if text.lower()=="exit": print("SL Sinhala AI: නැවත හමුවෙමු."); break
        print("\nSL Sinhala AI:",agent.handle(text))

def main():
    parser=argparse.ArgumentParser(description="SL Sinhala AI independent core")
    sub=parser.add_subparsers(dest="command")
    check=sub.add_parser("validate-corpus"); check.add_argument("input")
    prep=sub.add_parser("prepare-corpus"); prep.add_argument("input"); prep.add_argument("--output-dir",default="data/prepared")
    args=parser.parse_args()
    if args.command=="validate-corpus":
        rows,parse_errors=load_jsonl(Path(args.input)); result=validate_records(rows)
        result["errors"]=parse_errors+result["errors"]; result["status"]="passed" if not result["errors"] else "rejected"
        result.pop("valid_records",None); print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="prepare-corpus":
        result=prepare_corpus(Path(args.input),Path(args.output_dir)); print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    run_chat()

if __name__=="__main__": main()
