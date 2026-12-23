"""Deterministic Unicode-codepoint tokenizer baseline for Sinhala text.

This is a baseline tokenizer, not a trained language model. NFC normalization
is applied; code points (including combining marks) are preserved as tokens.
"""
import json
import unicodedata
from collections import Counter
from pathlib import Path

SPECIAL_TOKENS = ["<pad>", "<unk>", "<bos>", "<eos>"]
FORMAT_VERSION = 1

def normalize_text(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return unicodedata.normalize("NFC", text)

class SinhalaTokenizer:
    def __init__(self, tokens):
        if tokens[:len(SPECIAL_TOKENS)] != SPECIAL_TOKENS:
            raise ValueError("vocabulary must begin with the reserved special tokens")
        if len(tokens) != len(set(tokens)):
            raise ValueError("vocabulary contains duplicate tokens")
        self.tokens = list(tokens)
        self.token_to_id = {token: index for index, token in enumerate(self.tokens)}
        self.pad_id, self.unk_id, self.bos_id, self.eos_id = range(4)

    @classmethod
    def train(cls, texts, min_frequency=1):
        if min_frequency < 1:
            raise ValueError("min_frequency must be at least 1")
        counts = Counter()
        for text in texts:
            counts.update(normalize_text(text))
        learned = [char for char, count in counts.items()
                   if count >= min_frequency and char not in SPECIAL_TOKENS]
        learned.sort(key=lambda char: (-counts[char], char))
        return cls(SPECIAL_TOKENS + learned)

    @classmethod
    def from_jsonl(cls, path, min_frequency=1):
        texts = []
        with Path(path).open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"line {line_number}: invalid JSON") from exc
                if not isinstance(row, dict) or not isinstance(row.get("text"), str):
                    raise ValueError(f"line {line_number}: expected an object with string 'text'")
                texts.append(row["text"])
        if not texts:
            raise ValueError("corpus contains no text records")
        return cls.train(texts, min_frequency=min_frequency)

    def encode(self, text, add_special_tokens=True):
        ids = [self.token_to_id.get(char, self.unk_id) for char in normalize_text(text)]
        return [self.bos_id, *ids, self.eos_id] if add_special_tokens else ids

    def decode(self, ids, skip_special_tokens=True):
        output = []
        for token_id in ids:
            if isinstance(token_id, bool) or not isinstance(token_id, int) or not 0 <= token_id < len(self.tokens):
                raise ValueError(f"invalid token id: {token_id!r}")
            token = self.tokens[token_id]
            if skip_special_tokens and token in SPECIAL_TOKENS:
                continue
            output.append(token)
        return "".join(output)

    def save(self, path):
        payload = {"format_version": FORMAT_VERSION, "tokenizer_type": "unicode_codepoint",
                   "normalization": "NFC", "special_tokens": SPECIAL_TOKENS,
                   "tokens": self.tokens}
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("format_version") != FORMAT_VERSION or payload.get("tokenizer_type") != "unicode_codepoint":
            raise ValueError("unsupported tokenizer format")
        if payload.get("normalization") != "NFC" or payload.get("special_tokens") != SPECIAL_TOKENS:
            raise ValueError("incompatible tokenizer metadata")
        return cls(payload["tokens"])
