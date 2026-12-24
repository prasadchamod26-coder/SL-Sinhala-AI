import argparse, json
from pathlib import Path
from config.settings import DATA_DIR, DATABASE_PATH, LOG_DIR
from app.agent import SeedAgent
from app.dataset import load_jsonl, prepare_corpus, validate_records
from app.memory import Memory
from app.tokenizer import SinhalaTokenizer
from app.language_model import BigramLanguageModel, train_and_evaluate
from app.code_inspector import inspect_project
from app.diagnostics import build_diagnostic_cases
from app.repair_planner import build_repair_plans, save_repair_plans
from app.self_improvement import build_improvement_proposals, save_improvement_proposals
from app.patch_review import validate_candidate_changes, save_candidate_for_approval
from app.patch_generator import build_candidate_bundle, save_candidate_bundle
from app.code_drafter import draft_mutable_default_repair
from app.repair_pipeline import build_repair_draft_report, queue_repair_draft_bundles
from app.web_research import research_sources
from app.research_corpus import import_reviewed_research, verify_import_manifest
from app.source_discovery import discover_sources
from app.sinhala_learning_agent import build_sinhala_learning_plan
from app.source_research import read_search_results, prepare_permission_drafts
from app.public_search import search_public_sinhala_sources
from app.autonomous_sinhala_learning import run_autonomous_learning_cycle
from app.autonomous_data_engine import run_autonomous_data_engine
from app.autonomous_learning_controller import run_autonomous_learning_controller
from app.source_verification import verify_catalog_file
from app.wikimedia_review import write_wikimedia_review_template
from app.wikimedia_review import validate_wikimedia_review_file
from app.safe_output import write_json_new
from app.licence_review import validate_licence_review, write_licence_review_template
from app.automated_licence_screening import write_licence_screening_report
from app.automated_privacy_legal_review import write_privacy_legal_report
from app.approval_workflow import run_approval_workflow
from app.stage3_agent import run_stage3_agent

def run_chat():
    DATA_DIR.mkdir(parents=True,exist_ok=True); LOG_DIR.mkdir(parents=True,exist_ok=True)
    agent=SeedAgent(Memory(DATABASE_PATH))
    print("\nSL Sinhala AI — Independent Core v0.3")
    print("පිටවීමට exit ලියන්න. මෙය දේශීය සැලසුම් සහ මතක පද්ධතියකි.")
    while True:
        text=input("\nඔබ: ").strip()
        if not text:
            continue
        if text.lower()=="exit": print("SL Sinhala AI: නැවත හමුවෙමු."); break
        print("\nSL Sinhala AI:",agent.handle(text))

def main():
    parser=argparse.ArgumentParser(description="SL Sinhala AI independent core")
    sub=parser.add_subparsers(dest="command")
    research=sub.add_parser("research-web",help="Fetch explicitly allowlisted public pages for provenance review only")
    research.add_argument("input",help="JSONL source manifest with rights and privacy declarations")
    research.add_argument("--output-dir",default="data/web-research")
    research.add_argument("--allow-host",action="append",required=True,help="Exact HTTPS hostname allowed; repeat for each host")
    discovery=sub.add_parser("discover-sources",help="List curated Sinhala data-source candidates; metadata only")
    discovery.add_argument("--commercial-only",action="store_true")
    discovery.add_argument("--modality",choices=["text","audio_and_transcripts","text_and_annotations"])
    discovery.add_argument("--output",default=None)
    learning_plan=sub.add_parser("plan-sinhala-learning",help="Build a safe autonomous research and Sinhala-learning work queue; no external actions")
    learning_plan.add_argument("--output",default=None)
    auto_cycle=sub.add_parser("run-sinhala-learning-agent",help="Autonomously discover sources, persist provenance, review public metadata and draft permission requests; no messages or downloads")
    auto_cycle.add_argument("--limit",type=int,default=5)
    auto_cycle.add_argument("--query",action="append",default=None)
    auto_cycle.add_argument("--registry",default="data/research/source-registry.jsonl")
    auto_cycle.add_argument("--report",default="reports/autonomous-sinhala-learning-latest.json")
    learning_controller=sub.add_parser("run-autonomous-sinhala-learning",help="Run the autonomous Sinhala discovery, decision, retry and audit controller")
    learning_controller.add_argument("--limit",type=int,default=5)
    learning_controller.add_argument("--registry",default="data/research/source-registry.jsonl")
    learning_controller.add_argument("--report",default="reports/autonomous-learning-controller-latest.json")
    data_engine=sub.add_parser("run-autonomous-sinhala-data-engine",help="Discover sources and process only explicitly human-approved Sinhala corpus records")
    data_engine.add_argument("--limit",type=int,default=5)
    data_engine.add_argument("--registry",default="data/research/source-registry.jsonl")
    data_engine.add_argument("--discovery-report",default="reports/autonomous-sinhala-learning-latest.json")
    data_engine.add_argument("--approval",default="data/approvals/stage-3-project-approval.json")
    data_engine.add_argument("--reviewed-records",default="data/approved/research-records.jsonl")
    data_engine.add_argument("--imported",default="data/corpus/approved-corpus.jsonl")
    data_engine.add_argument("--prepared-dir",default="data/training-ready")
    data_engine.add_argument("--report",default="reports/autonomous-data-engine-latest.json")
    live_search=sub.add_parser("search-sinhala-sources",help="Search free public sources (GitHub, Hugging Face and Sinhala Wikipedia); prints transient leads without saving them")
    live_search.add_argument("--query",action="append",default=None,help="Search query; repeat to add queries")
    live_search.add_argument("--limit",type=int,default=5,help="Maximum results per provider and query (1-10)")
    outreach=sub.add_parser("draft-source-permission-requests",help="Create permission-request drafts from search results with human-verified public contacts; sends nothing")
    outreach.add_argument("input",help="JSON search-result file with candidates")
    outreach.add_argument("--output",default="reports/source-permission-drafts.json")
    wiki_review=sub.add_parser("prepare-wikimedia-review",help="Create a blank human review worksheet; does not download or approve data")
    wiki_review.add_argument("--output",default="reports/wikimedia-sinhala-review.json")
    wiki_validate=sub.add_parser("validate-wikimedia-review",help="Check review worksheet completeness without granting rights or training approval")
    wiki_validate.add_argument("input",help="Completed human-review worksheet JSON")
    wiki_validate.add_argument("--output",default="reports/wikimedia-review-validation.json")
    auto_rights=sub.add_parser("screen-licence-rights",help="Automatically screen every curated Sinhala source for licence and rights blockers; never approves use")
    auto_rights.add_argument("--output",default="reports/automated-licence-screening-latest.json")
    privacy_legal=sub.add_parser("review-privacy-legal",help="Automatically triage privacy/legal risks and missing evidence; never grants approval")
    privacy_legal.add_argument("--registry",default="data/research/source-registry.jsonl")
    privacy_legal.add_argument("--output",default="reports/automated-privacy-legal-review-latest.json")
    approval_flow=sub.add_parser("run-approval-workflow",help="Validate human approval inbox and resume safe corpus processing when all gates and approved records are present")
    approval_flow.add_argument("--registry",default="data/research/source-registry.jsonl")
    approval_flow.add_argument("--project-approval",default="data/approvals/stage-3-project-approval.json")
    approval_flow.add_argument("--source-approval-dir",default="data/approvals/source-inbox")
    approval_flow.add_argument("--reviewed-records",default="data/approved/research-records.jsonl")
    approval_flow.add_argument("--report",default="reports/approval-resume-latest.json")
    stage3_agent=sub.add_parser("run-stage3-agent",help="Research public source contacts, prepare unsent permission requests, check approval evidence and resume safe processing")
    stage3_agent.add_argument("--registry",default="data/research/source-registry.jsonl")
    stage3_agent.add_argument("--output-dir",default="reports/stage3-agent")
    rights=sub.add_parser("prepare-licence-review",help="Create a blank source-specific rights review worksheet; does not approve use")
    rights.add_argument("source_id")
    rights.add_argument("--output",required=True)
    rights_validate=sub.add_parser("validate-licence-review",help="Check rights review worksheet completeness without granting approval")
    rights_validate.add_argument("input")
    rights_validate.add_argument("--output",default=None)
    verify=sub.add_parser("verify-sources",help="Check source metadata without granting legal or training approval")
    verify.add_argument("--input",default=None)
    verify.add_argument("--output",default=None)
    reviewed=sub.add_parser("import-reviewed-research",help="Import only human-approved web research records into a corpus JSONL file")
    reviewed.add_argument("input",help="Research records JSONL after manual review")
    reviewed.add_argument("output",help="Destination corpus JSONL path")
    verify_import=sub.add_parser("verify-import-manifest",help="Verify reviewed corpus import hashes and audit manifest")
    verify_import.add_argument("input",help="Imported corpus JSONL path")
    verify_import.add_argument("--manifest",default=None,help="Optional audit manifest path")
    check=sub.add_parser("validate-corpus"); check.add_argument("input")
    prep=sub.add_parser("prepare-corpus"); prep.add_argument("input"); prep.add_argument("--output-dir",default="data/prepared")
    build=sub.add_parser("build-tokenizer"); build.add_argument("input"); build.add_argument("--vocab-out",default="data/tokenizer/vocab.json"); build.add_argument("--min-frequency",type=int,default=1); build.add_argument("--tokenizer-type",choices=["unicode_grapheme","unicode_codepoint"],default="unicode_grapheme")
    encode=sub.add_parser("tokenize"); encode.add_argument("text"); encode.add_argument("--vocab",default="data/tokenizer/vocab.json")
    train=sub.add_parser("train-model"); train.add_argument("--data-dir",default="data/prepared"); train.add_argument("--output-dir",default="data/model"); train.add_argument("--alpha",type=float,default=0.1); train.add_argument("--tokenizer-type",choices=["unicode_grapheme","unicode_codepoint"],default="unicode_grapheme")
    neural=sub.add_parser("train-neural")
    neural.add_argument("--data-dir",default="data/prepared")
    neural.add_argument("--output-dir",default="data/neural-model")
    neural.add_argument("--epochs",type=int,default=3)
    neural.add_argument("--batch-size",type=int,default=16)
    neural.add_argument("--sequence-length",type=int,default=64)
    neural.add_argument("--embedding-dim",type=int,default=48)
    neural.add_argument("--hidden-size",type=int,default=64)
    neural.add_argument("--learning-rate",type=float,default=0.003)
    neural.add_argument("--seed",type=int,default=42)
    neural.add_argument("--tokenizer-type",choices=["unicode_grapheme","unicode_codepoint"],default="unicode_grapheme")
    word_train=sub.add_parser("train-word-embeddings",help="Train Sinhala word-level distributional vectors")
    word_train.add_argument("--data-dir",default="data/prepared")
    word_train.add_argument("--output-dir",default="data/word-embeddings")
    word_train.add_argument("--embedding-dim",type=int,default=64)
    word_train.add_argument("--window-size",type=int,default=2)
    word_train.add_argument("--min-frequency",type=int,default=1)
    word_train.add_argument("--negatives",type=int,default=5)
    word_train.add_argument("--epochs",type=int,default=5)
    word_train.add_argument("--batch-size",type=int,default=256)
    word_train.add_argument("--learning-rate",type=float,default=0.003)
    word_train.add_argument("--seed",type=int,default=42)
    word_neighbors=sub.add_parser("word-neighbors",help="Inspect nearest words in a trained distributional embedding")
    word_neighbors.add_argument("word")
    word_neighbors.add_argument("--model-dir",default="data/word-embeddings")
    word_neighbors.add_argument("--limit",type=int,default=10)
    generate=sub.add_parser("generate-neural")
    generate.add_argument("--model-dir",default="data/neural-model")
    generate.add_argument("--prompt",required=True)
    generate.add_argument("--max-new-tokens",type=int,default=80)
    generate.add_argument("--temperature",type=float,default=0.8)
    generate.add_argument("--top-k",type=int,default=20)
    generate.add_argument("--seed",type=int,default=42)
    inspect=sub.add_parser("inspect-code",help="Read-only static inventory of project Python code")
    inspect.add_argument("--root",default=".")
    inspect.add_argument("--output",default=None,help="Optional JSON report output path")
    diagnose=sub.add_parser("diagnose-code",help="Build prioritized evidence-backed cases from static code inspection")
    diagnose.add_argument("--root",default=".")
    diagnose.add_argument("--output",default=None,help="Optional JSON diagnostic report output path")
    plan=sub.add_parser("plan-repairs",help="Create evidence-linked repair plans without changing source code")
    plan.add_argument("--root",default=".")
    plan.add_argument("--output",default=None,help="Optional JSON repair plan output path")
    plan.add_argument("--queue",action="store_true",help="Store plans in the human approval queue")
    review=sub.add_parser("review-code",help="Inspect code and queue human-reviewed improvement proposals")
    review.add_argument("--root",default=".")
    review.add_argument("--output",default=None,help="Optional JSON proposal report output path")
    pipeline=sub.add_parser("build-repair-drafts",help="Turn supported static findings into human-review candidate bundles")
    pipeline.add_argument("--root",default=".")
    pipeline.add_argument("--output",default="reports/repair-draft-bundles.json")
    pipeline.add_argument("--queue",action="store_true",help="Queue bundles for explicit human approval")
    draft=sub.add_parser("draft-repair",help="Draft a narrow mutable-default candidate for human review only")
    draft.add_argument("path",help="Existing Python source path inside the project")
    draft.add_argument("--line",type=int,required=True,help="Function definition line reported by static inspection")
    draft.add_argument("--root",default=".")
    draft.add_argument("--output",default="reports/mutable-default-candidate.json")
    package=sub.add_parser("package-candidate",help="Package supplied candidate source into a reviewable diff bundle")
    package.add_argument("input",help="JSON file containing a files object with full candidate source")
    package.add_argument("--root",default=".")
    package.add_argument("--output",default="reports/candidate-bundle.json")
    package.add_argument("--queue",action="store_true",help="Store the bundle in the human approval queue")
    patch=sub.add_parser("validate-candidate",help="Statically validate candidate Python files and queue for human approval")
    patch.add_argument("input",help="JSON file containing a files object with path-to-source entries")
    args=parser.parse_args()
    if args.command=="research-web":
        result=research_sources(args.input,args.output_dir,args.allow_host)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" else 1)
    if args.command=="discover-sources":
        result=discover_sources(commercial_only=args.commercial_only,modality=args.modality,output_path=args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if args.command=="run-sinhala-learning-agent":
        result=run_autonomous_learning_cycle(args.registry,args.report,args.limit,args.query)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" else 1)
    if args.command=="run-autonomous-sinhala-learning":
        result=run_autonomous_learning_controller(registry_path=args.registry,report_path=args.report,limit=args.limit)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" else 1)
    if args.command=="run-autonomous-sinhala-data-engine":
        result=run_autonomous_data_engine(
            registry_path=args.registry,
            discovery_report_path=args.discovery_report,
            approval_path=args.approval,
            reviewed_records_path=args.reviewed_records,
            imported_path=args.imported,
            prepared_dir=args.prepared_dir,
            report_path=args.report,
            limit=args.limit,
        )
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"] in {
            "blocked_at_stage_3", "waiting_for_approved_records",
            "training_ready_corpus_created"
        } else 1)
    if args.command=="search-sinhala-sources":
        result=search_public_sinhala_sources(queries=args.query,limit=args.limit)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" else 1)
    if args.command=="draft-source-permission-requests":
        payload=read_search_results(args.input)
        result=prepare_permission_drafts(payload)
        result["output_write"]=write_json_new(args.output,result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" else 1)
    if args.command=="prepare-wikimedia-review":
        result=write_wikimedia_review_template(args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="created" else 1)
    if args.command=="validate-wikimedia-review":
        result=validate_wikimedia_review_file(args.input,args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["review_complete"] else 1)
    if args.command=="run-stage3-agent":
        result=run_stage3_agent(registry_path=args.registry,output_dir=args.output_dir)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" else 1)
    if args.command=="run-approval-workflow":
        result=run_approval_workflow(
            registry_path=args.registry,
            project_approval_path=args.project_approval,
            source_approval_dir=args.source_approval_dir,
            reviewed_records_path=args.reviewed_records,
            report_path=args.report,
        )
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"] in {
            "waiting_for_human_approval", "waiting_for_authorized_records",
            "waiting_for_source_registry", "training_ready_corpus_created",
            "blocked_at_stage_3", "blocked_at_stage_4_or_5",
            "blocked_at_stage_5", "blocked_at_stage_6_to_10", "blocked_at_stage_11"
        } else 1)
    if args.command=="review-privacy-legal":
        result=write_privacy_legal_report(args.output,registry_path=args.registry)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" and result["all_sources_blocked_pending_human_review"] else 1)
    if args.command=="screen-licence-rights":
        result=write_licence_screening_report(args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="completed" and result["screened_count"]==result["catalogue_count"] else 1)
    if args.command=="prepare-licence-review":
        result=write_licence_review_template(args.source_id,args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="created" else 1)
    if args.command=="validate-licence-review":
        payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
        result=validate_licence_review(payload)
        if args.output:
            result["output_write"]=write_json_new(args.output,result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["review_complete"] else 1)
    if args.command=="verify-sources":
        if args.input:
            result=verify_catalog_file(args.input,args.output)
        else:
            from app.source_verification import verify_source_catalog
            from app.source_discovery import SOURCE_CATALOG
            result=verify_source_catalog(SOURCE_CATALOG)
            if args.output:
                result["output_write"] = write_json_new(args.output, result)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if args.command=="import-reviewed-research":
        result=import_reviewed_research(args.input,args.output)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="verify-import-manifest":
        result=verify_import_manifest(args.input,args.manifest)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="validate-corpus":
        rows,parse_errors=load_jsonl(Path(args.input)); result=validate_records(rows)
        result["errors"]=parse_errors+result["errors"]; result["status"]="passed" if not result["errors"] else "rejected"
        result.pop("valid_records",None); print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="prepare-corpus":
        result=prepare_corpus(Path(args.input),Path(args.output_dir)); print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if result["status"]=="passed" else 1)
    if args.command=="build-tokenizer":
        tokenizer=SinhalaTokenizer.from_jsonl(args.input,args.min_frequency,args.tokenizer_type); tokenizer.save(args.vocab_out)
        print(json.dumps({"status":"passed","vocabulary_size":len(tokenizer.tokens),"vocab_path":args.vocab_out,"tokenizer_type":tokenizer.tokenizer_type},ensure_ascii=False,indent=2))
        return
    if args.command=="tokenize":
        tokenizer=SinhalaTokenizer.load(args.vocab); ids=tokenizer.encode(args.text)
        print(json.dumps({"text":args.text,"token_ids":ids,"decoded":tokenizer.decode(ids)},ensure_ascii=False,indent=2))
        return
    if args.command=="train-model":
        metrics=train_and_evaluate(args.data_dir,args.output_dir,args.alpha,args.tokenizer_type)
        print(json.dumps(metrics,ensure_ascii=False,indent=2))
        return
    if args.command=="train-neural":
        from app.neural_model import train_neural_model
        metrics=train_neural_model(args.data_dir,args.output_dir,args.epochs,args.batch_size,args.sequence_length,args.embedding_dim,args.hidden_size,args.learning_rate,args.seed,args.tokenizer_type)
        print(json.dumps(metrics,ensure_ascii=False,indent=2))
        return
    if args.command=="train-word-embeddings":
        from app.word_embeddings import train_word_embeddings
        metrics=train_word_embeddings(args.data_dir,args.output_dir,args.embedding_dim,args.window_size,args.min_frequency,args.negatives,args.epochs,args.batch_size,args.learning_rate,args.seed)
        print(json.dumps(metrics,ensure_ascii=False,indent=2))
        return
    if args.command=="word-neighbors":
        from app.word_embeddings import nearest_neighbors
        print(json.dumps(nearest_neighbors(args.model_dir,args.word,args.limit),ensure_ascii=False,indent=2))
        return
    if args.command=="generate-neural":
        from app.neural_model import generate_text
        print(generate_text(args.model_dir,args.prompt,args.max_new_tokens,args.temperature,args.top_k,args.seed))
        return
    if args.command=="inspect-code":
        report=inspect_project(args.root)
        rendered=json.dumps(report,ensure_ascii=False,indent=2)
        if args.output:
            output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
            output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        raise SystemExit(0 if report["status"]=="passed" else 1)
    if args.command=="diagnose-code":
        report=inspect_project(args.root)
        cases=build_diagnostic_cases(report)
        result={"status":"completed","diagnostic_count":len(cases),
                "diagnostic_cases":cases,"analysis_mode":"read_only_static_evidence",
                "root_causes_confirmed":False,"source_files_modified":False,
                "code_executed":False,"human_review_required":True,
                "inspection_status":report["status"]}
        rendered=json.dumps(result,ensure_ascii=False,indent=2)
        if args.output:
            output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
            output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        return
    if args.command=="plan-repairs":
        report=inspect_project(args.root)
        cases=build_diagnostic_cases(report)
        plans=build_repair_plans(cases)
        approval_ids=save_repair_plans(Memory(DATABASE_PATH),plans) if args.queue else []
        result={"status":"completed","inspection_status":report["status"],
                "diagnostic_count":len(cases),"repair_plan_count":len(plans),
                "repair_plans":plans,"approval_ids":approval_ids,
                "plans_queued":bool(args.queue),"automatic_repair":False,
                "source_files_modified":False,"generated_code_executed":False,
                "human_approval_required":True}
        rendered=json.dumps(result,ensure_ascii=False,indent=2)
        if args.output:
            output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
            output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        return
    if args.command=="build-repair-drafts":
        report=build_repair_draft_report(args.root)
        approval_ids=queue_repair_draft_bundles(Memory(DATABASE_PATH),report,args.root) if args.queue else []
        report["approval_ids"]=approval_ids
        report["bundles_queued"]=bool(args.queue)
        rendered=json.dumps(report,ensure_ascii=False,indent=2)
        output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
        output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        return
    if args.command=="draft-repair":
        root=Path(args.root).resolve()
        target=(root/args.path).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            raise SystemExit("Target must remain inside the project root.")
        if not target.is_file() or target.is_symlink():
            raise SystemExit("Target must be an existing regular source file.")
        source=target.read_text(encoding="utf-8")
        draft_result=draft_mutable_default_repair(source,args.line)
        bundle=build_candidate_bundle({args.path:draft_result["candidate_source"]},root)
        bundle["draft"]= {key:value for key,value in draft_result.items() if key!="candidate_source"}
        bundle["draft"]["candidate_source_included_in_bundle"]=True
        rendered=json.dumps(bundle,ensure_ascii=False,indent=2)
        output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
        output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        return
    if args.command=="package-candidate":
        payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
        changes=payload.get("files") if isinstance(payload,dict) else None
        bundle=build_candidate_bundle(changes,args.root)
        approval_id=save_candidate_bundle(Memory(DATABASE_PATH),bundle,args.root) if args.queue else None
        bundle["approval_id"]=approval_id
        rendered=json.dumps(bundle,ensure_ascii=False,indent=2)
        output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
        output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        return
    if args.command=="validate-candidate":
        payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
        changes=payload.get("files") if isinstance(payload,dict) else None
        report=validate_candidate_changes(changes, ".")
        approval_id=None
        if report["status"]=="passed":
            approval_id=save_candidate_for_approval(Memory(DATABASE_PATH),changes,report)
        result={**report,"approval_id":approval_id}
        print(json.dumps(result,ensure_ascii=False,indent=2))
        raise SystemExit(0 if report["status"]=="passed" else 1)
    if args.command=="review-code":
        report=inspect_project(args.root)
        cases=build_diagnostic_cases(report)
        report["diagnostic_cases"]=cases
        proposals=build_improvement_proposals(report)
        memory=Memory(DATABASE_PATH)
        approval_ids=save_improvement_proposals(memory,proposals)
        result={"status":"completed","inspection_status":report["status"],
                "files_scanned":report["files_scanned"],"diagnostic_count":len(cases),
                "proposal_count":len(proposals),"approval_ids":approval_ids,
                "diagnostic_cases":cases,"proposals":proposals,
                "source_files_modified":False,"generated_code_executed":False}
        rendered=json.dumps(result,ensure_ascii=False,indent=2)
        if args.output:
            output_path=Path(args.output); output_path.parent.mkdir(parents=True,exist_ok=True)
            output_path.write_text(rendered+"\n",encoding="utf-8")
        print(rendered)
        return
    run_chat()

if __name__=="__main__": main()
