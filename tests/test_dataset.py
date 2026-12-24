import json, tempfile, unittest
from pathlib import Path
from app.dataset import prepare_corpus, split_records, validate_records

def sample(rid="si-1",text="මෙය පරීක්ෂණය සඳහා භාවිත කරන සිංහල වාක්‍යයකි."):
    return {"id":rid,"text":text,"source":"Author-written sample","license":"owned","language":"si-LK","quality_score":.95,"privacy_review":True,"rights_verified":True,"rights_evidence":"Author-created original text","privacy_notes":"No personal data; authored for testing."}

class DatasetTests(unittest.TestCase):
    def test_valid_sinhala_record(self):
        result=validate_records([sample()]); self.assertEqual(len(result["valid_records"]),1); self.assertEqual(result["errors"],[])
    def test_rejects_unapproved_license(self):
        row=sample(); row["license"]="unknown"; self.assertTrue(any("allowlist" in e for e in validate_records([row])["errors"]))
    def test_rejects_unreviewed_privacy(self):
        row=sample(); row["privacy_review"]=False; self.assertTrue(any("privacy_review" in e for e in validate_records([row])["errors"]))
    def test_deduplicates_normalized_text(self):
        result=validate_records([sample("one"),sample("two","  මෙය පරීක්ෂණය සඳහා භාවිත කරන සිංහල වාක්‍යයකි.  ")])
        self.assertEqual(len(result["valid_records"]),1); self.assertEqual(result["duplicate_texts_removed"],1)
    def test_duplicate_id_is_reported_even_when_text_is_duplicate(self):
        result = validate_records([sample("same"), sample("same")])
        self.assertTrue(any("duplicate id" in error for error in result["errors"]))

    def test_splits_are_stable_and_complete(self):
        rows=validate_records([sample(str(i),f"සිංහල පරීක්ෂණ වාක්‍ය අංකය {i} සඳහා දත්ත මෙහි ඇත.") for i in range(30)])["valid_records"]
        a=split_records(rows); self.assertEqual(a,split_records(rows)); self.assertEqual(sum(map(len,a.values())),30)
        self.assertEqual([len(a[name]) for name in ("train","validation","test")],[24,3,3])

    def test_small_valid_corpora_never_leave_a_split_empty(self):
        for count in (3,4,5,9):
            rows=validate_records([sample(str(i),f"සිංහල දත්ත වාක්‍ය අංකය {i} සඳහා පුහුණු පරීක්ෂණ අන්තර්ගතය.") for i in range(count)])["valid_records"]
            splits=split_records(rows)
            self.assertEqual(sum(len(items) for items in splits.values()),count)
            self.assertTrue(all(splits[name] for name in ("train","validation","test")),count)

    def test_split_ratios_are_validated(self):
        with self.assertRaises(ValueError): split_records([],train=.9,validation=.2)

    def test_existing_dataset_split_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/"input.jsonl"; output=root/"prepared"
            source.write_text(json.dumps(sample(),ensure_ascii=False)+"\n",encoding="utf-8")
            output.mkdir()
            existing=output/"train.jsonl"
            existing.write_text("preserve existing training data\n",encoding="utf-8")
            report=prepare_corpus(source,output)
            self.assertEqual(report["status"],"blocked")
            self.assertEqual(existing.read_text(encoding="utf-8"),"preserve existing training data\n")
            self.assertFalse((output/"validation.jsonl").exists())
            self.assertFalse((output/"test.jsonl").exists())
            self.assertFalse((output/"validation_report.json").exists())

    def test_existing_validation_report_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/"input.jsonl"; output=root/"prepared"
            source.write_text(json.dumps(sample(),ensure_ascii=False)+"\n",encoding="utf-8")
            output.mkdir()
            existing=output/"validation_report.json"
            existing.write_text("preserve prior report\n",encoding="utf-8")
            report=prepare_corpus(source,output)
            self.assertEqual(report["status"],"blocked")
            self.assertEqual(existing.read_text(encoding="utf-8"),"preserve prior report\n")
            self.assertFalse((output/"train.jsonl").exists())
            self.assertFalse((output/"validation.jsonl").exists())
            self.assertFalse((output/"test.jsonl").exists())

    def test_invalid_input_writes_no_splits(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); source=root/"input.jsonl"
            source.write_text(json.dumps(sample(),ensure_ascii=False)+"\n"+json.dumps({**sample("bad"),"license":"unknown"},ensure_ascii=False)+"\n",encoding="utf-8")
            output=root/"prepared"; report=prepare_corpus(source,output)
            self.assertEqual(report["status"],"rejected"); self.assertFalse((output/"train.jsonl").exists())

if __name__=="__main__": unittest.main()
