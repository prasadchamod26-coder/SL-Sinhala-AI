"""Auditable Sinhala JSONL corpus validation; standard-library only."""
import hashlib, json, re, unicodedata
from collections import Counter
from pathlib import Path

ALLOWED_LICENSES={"public_domain","cc0","cc-by","cc-by-sa","owned","permission_granted"}
REQUIRED={"id","text","source","license","language","quality_score","privacy_review","rights_verified","rights_evidence","privacy_notes"}
SINHALA=re.compile(r"[\u0D80-\u0DFF]")
SPACE=re.compile(r"\s+")

def normalize_text(text):
    return SPACE.sub(" ",unicodedata.normalize("NFC",text)).strip()

def record_errors(row,n):
    p=f"line {n}"
    if not isinstance(row,dict): return [f"{p}: record must be a JSON object"]
    errors=[f"{p}: missing field '{k}'" for k in sorted(REQUIRED-row.keys())]
    if errors:return errors
    for k in ("id","text","source","license","language"):
        if not isinstance(row[k],str) or not row[k].strip(): errors.append(f"{p}: '{k}' must be a non-empty string")
    if isinstance(row["text"],str):
        txt=normalize_text(row["text"])
        if len(txt)<20: errors.append(f"{p}: text must contain at least 20 characters")
        if not SINHALA.search(txt): errors.append(f"{p}: text does not contain Sinhala characters")
    if row["language"]!="si-LK": errors.append(f"{p}: language must be 'si-LK'")
    if row["license"] not in ALLOWED_LICENSES: errors.append(f"{p}: license is not on the approved allowlist")
    score=row["quality_score"]
    if isinstance(score,bool) or not isinstance(score,(int,float)) or not 0.7<=score<=1: errors.append(f"{p}: quality_score must be a number from 0.7 to 1")
    if row["privacy_review"] is not True: errors.append(f"{p}: privacy_review must be true")
    if row["rights_verified"] is not True: errors.append(f"{p}: rights_verified must be true")
    if not isinstance(row["rights_evidence"],str) or not row["rights_evidence"].strip(): errors.append(f"{p}: rights_evidence must be a non-empty auditable reference")
    if not isinstance(row["privacy_notes"],str) or not row["privacy_notes"].strip(): errors.append(f"{p}: privacy_notes must be a non-empty review rationale")
    return errors

def load_jsonl(path):
    rows=[]; errors=[]
    with Path(path).open(encoding="utf-8") as stream:
        for n,line in enumerate(stream,1):
            if not line.strip():continue
            try: rows.append(json.loads(line))
            except json.JSONDecodeError as exc: errors.append(f"line {n}: invalid JSON ({exc.msg})")
    return rows,errors

def validate_records(rows):
    valid=[]; errors=[]; ids=set(); hashes=set(); duplicates=0
    for n,row in enumerate(rows,1):
        errs=record_errors(row,n); errors.extend(errs)
        if errs:continue
        rid=row["id"].strip(); text=normalize_text(row["text"])
        if rid in ids: errors.append(f"record {n}: duplicate id '{rid}'"); continue
        ids.add(rid)
        digest=hashlib.sha256(text.encode()).hexdigest()
        if digest in hashes: duplicates+=1; continue
        hashes.add(digest)
        clean=dict(row); clean.update(id=rid,text=text,text_sha256=digest); valid.append(clean)
    return {"valid_records":valid,"errors":errors,"duplicate_texts_removed":duplicates,"input_count":len(rows)}

def split_records(rows,train=.8,validation=.1):
    """Create deterministic, approximately proportional splits without empty partitions when n >= 3."""
    if not 0<train<1 or not 0<=validation<1 or train+validation>=1:
        raise ValueError("invalid split ratios")
    names=("train","validation","test")
    ratios=(train,validation,1-train-validation)
    count=len(rows)
    counts=[int(count*ratio) for ratio in ratios]
    remainder=count-sum(counts)
    order=sorted(range(3),key=lambda i:(-(count*ratios[i]-counts[i]),i))
    for index in order[:remainder]:
        counts[index]+=1
    if count>=3:
        for empty in (i for i,value in enumerate(counts) if value==0):
            donor=max((i for i,value in enumerate(counts) if value>1),
                      key=lambda i:(counts[i],-i))
            counts[donor]-=1
            counts[empty]+=1
    ordered=sorted(rows,key=lambda row:row["text_sha256"])
    result={name:[] for name in names}
    start=0
    for name,size in zip(names,counts):
        result[name]=ordered[start:start+size]
        start+=size
    return result


def _sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_prepared_dataset(output_dir):
    """Verify exported split hashes and record counts against the integrity manifest."""
    out = Path(output_dir)
    manifest_path = out / "dataset_manifest.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        return {"status": "invalid", "errors": ["dataset manifest is missing or is not a regular file"]}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {"status": "invalid", "errors": ["dataset manifest cannot be read as valid JSON"]}
    if not isinstance(manifest, dict) or manifest.get("format_version") != 1:
        return {"status": "invalid", "errors": ["unsupported dataset manifest format"]}
    splits = manifest.get("splits")
    if not isinstance(splits, dict) or set(splits) != {"train", "validation", "test"}:
        return {"status": "invalid", "errors": ["manifest must describe exactly train, validation and test"]}
    errors = []
    for name in ("train", "validation", "test"):
        item = splits.get(name)
        if not isinstance(item, dict) or item.get("filename") != f"{name}.jsonl":
            errors.append(f"{name}: invalid manifest entry")
            continue
        expected_hash = item.get("sha256")
        expected_count = item.get("records")
        if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
            errors.append(f"{name}: invalid SHA-256 value")
            continue
        if isinstance(expected_count, bool) or not isinstance(expected_count, int) or expected_count < 0:
            errors.append(f"{name}: invalid record count")
            continue
        split_path = out / f"{name}.jsonl"
        if split_path.is_symlink() or not split_path.is_file():
            errors.append(f"{name}: split file is missing or is not a regular file")
            continue
        if _sha256_file(split_path) != expected_hash:
            errors.append(f"{name}: SHA-256 mismatch")
            continue
        try:
            actual_count = sum(1 for line in split_path.open(encoding="utf-8") if line.strip())
        except (OSError, UnicodeError):
            errors.append(f"{name}: split file cannot be read")
            continue
        if actual_count != expected_count:
            errors.append(f"{name}: record count mismatch")
    return {"status": "passed" if not errors else "invalid", "errors": errors,
            "manifest": str(manifest_path)}


def prepare_corpus(input_path,output_dir):
    rows,parse_errors=load_jsonl(input_path); report=validate_records(rows)
    report["errors"]=parse_errors+report["errors"]
    report["parsed_records"]=len(rows); report["accepted_records"]=len(report["valid_records"])
    report["rejected_or_invalid_records"]=len(rows)-report["accepted_records"]
    report["license_counts"]=dict(Counter(x["license"] for x in report["valid_records"]))
    report["split_counts"]={}
    if report["errors"]:
        report["status"]="rejected"; report["note"]="No dataset splits written: validation errors found."
        report.pop("valid_records",None); return report
    splits=split_records(report["valid_records"]); out=Path(output_dir); out.mkdir(parents=True,exist_ok=True)
    output_paths={name:out/f"{name}.jsonl" for name in splits}
    report_path=out/"validation_report.json"
    manifest_path=out/"dataset_manifest.json"
    existing=[str(path) for path in (*output_paths.values(),report_path,manifest_path) if path.exists()]
    if existing:
        report["status"]="blocked"
        report["note"]="Existing dataset output files were found; refusing to overwrite any data."
        report["existing_outputs"]=existing
        report.pop("valid_records",None)
        return report

    created=[]
    try:
        for name,items in splits.items():
            path=output_paths[name]
            stream=path.open("x",encoding="utf-8",newline="\n")
            created.append(path)
            with stream:
                for item in items:
                    stream.write(json.dumps(item,ensure_ascii=False,sort_keys=True)+"\n")
            report["split_counts"][name]=len(items)
        manifest = {
            "format_version": 1,
            "language": "si-LK",
            "source_sha256": _sha256_file(input_path),
            "accepted_records": report["accepted_records"],
            "duplicate_texts_removed": report["duplicate_texts_removed"],
            "license_counts": report["license_counts"],
            "splits": {
                name: {
                    "filename": path.name,
                    "records": report["split_counts"][name],
                    "sha256": _sha256_file(path),
                }
                for name, path in output_paths.items()
            },
        }
        stream=manifest_path.open("x",encoding="utf-8")
        created.append(manifest_path)
        with stream:
            stream.write(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
        report["status"]="passed"; report["note"]="Validated, deduplicated records exported with SHA-256 integrity manifest."
        report["manifest"]="dataset_manifest.json"
        report.pop("valid_records",None)
        stream=report_path.open("x",encoding="utf-8")
        created.append(report_path)
        with stream:
            stream.write(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    except FileExistsError:
        for path in created:
            path.unlink(missing_ok=True)
        report["status"]="blocked"
        report["note"]="An output file appeared during export; created files were rolled back and no existing data was overwritten."
        report.pop("valid_records",None)
        return report
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return report
