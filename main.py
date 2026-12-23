import argparse, json
from pathlib import Path
from config.settings import DATA_DIR, DATABASE_PATH, LOG_DIR
from app.agent import SeedAgent
from app.dataset import load_jsonl, prepare_corpus, validate_records
from app.memory import Memory
from app.tokenizer import SinhalaTokenizer
from app.language_model import BigramLanguageModel, train_and_evaluate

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
    build=sub.add_parser("build-tokenizer"); build.add_argument("input"); build.add_argument("--vocab-out",default="data/tokenizer/vocab.json"); build.add_argument("--min-frequency",type=int,default=1)
    encode=sub.add_parser("tokenize"); encode.add_argument("text"); encode.add_argument("--vocab",default="data/tokenizer/vocab.json")
    train=sub.add_parser("train-model"); train.add_argument("--data-dir",default="data/prepared"); train.add_argument("--output-dir",default="data/model"); train.add_argument("--alpha",type=float,default=0.1)
    args=parser.parse_args()
    if args.command=="validate-corpus":
        rows,parse_errors=load_jsonl(Path(args.input)); result=validate_records(rows)
        result["errors"]=parse_errors+result["errors"]; result["status"]="passed" if not result["errors"] else "rejected"
        result.pop("valid_records",None); print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="prepare-corpus":
        result=prepare_corpus(Path(args.input),Path(args.output_dir)); print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="build-tokenizer":
        tokenizer=SinhalaTokenizer.from_jsonl(args.input,args.min_frequency); tokenizer.save(args.vocab_out)
        print(json.dumps({"status":"passed","vocabulary_size":len(tokenizer.tokens),"vocab_path":args.vocab_out,"tokenizer_type":"unicode_codepoint"},ensure_ascii=False,indent=2))
        return
    if args.command=="tokenize":
        tokenizer=SinhalaTokenizer.load(args.vocab); ids=tokenizer.encode(args.text)
        print(json.dumps({"text":args.text,"token_ids":ids,"decoded":tokenizer.decode(ids)},ensure_ascii=False,indent=2))
        return
    if args.command=="train-model":
        metrics=train_and_evaluate(args.data_dir,args.output_dir,args.alpha)
        print(json.dumps(metrics,ensure_ascii=False,indent=2))
        return
    run_chat()

if __name__=="__main__": main()
