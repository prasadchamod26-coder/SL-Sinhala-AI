"""Deterministic Unicode tokenizer with Sinhala grapheme-cluster support.

The segmenter keeps combining marks, virama conjuncts and joiner sequences
together. It is a practical Sinhala grapheme baseline, not a full UAX #29
implementation. Legacy codepoint vocabularies remain loadable.
"""
import json
import unicodedata
from collections import Counter
from pathlib import Path

SPECIAL_TOKENS = ["<pad>", "<unk>", "<bos>", "<eos>"]
FORMAT_VERSION = 2
TOKENIZER_TYPES = {"unicode_codepoint", "unicode_grapheme"}


def normalize_text(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return unicodedata.normalize("NFC", text)


def split_graphemes(text):
    """Group base characters with marks, Sinhala virama conjuncts and joiners."""
    text = normalize_text(text)
    clusters = []
    current = ""
    join_next = False
    for char in text:
        category = unicodedata.category(char)
        is_mark = category.startswith("M")
        is_joiner = char in {"\u200c", "\u200d"}
        follows_virama = bool(current) and current[-1] == "\u0dca"
        if not current:
            current = char
        elif is_mark or is_joiner or join_next or follows_virama:
            current += char
        else:
            clusters.append(current)
            current = char
        join_next = is_joiner
    if current:
        clusters.append(current)
    return clusters


def _tokens(text, tokenizer_type):
    normalized = normalize_text(text)
    if tokenizer_type == "unicode_codepoint":
        return list(normalized)
    if tokenizer_type == "unicode_grapheme":
        return split_graphemes(normalized)
    raise ValueError("unsupported tokenizer type")


class SinhalaTokenizer:
    def __init__(self, tokens, tokenizer_type="unicode_grapheme"):
        if tokenizer_type not in TOKENIZER_TYPES:
            raise ValueError("unsupported tokenizer type")
        if tokens[:len(SPECIAL_TOKENS)] != SPECIAL_TOKENS:
            raise ValueError("vocabulary must begin with the reserved special tokens")
        if len(tokens) != len(set(tokens)):
            raise ValueError("vocabulary contains duplicate tokens")
        self.tokens = list(tokens)
        self.tokenizer_type = tokenizer_type
        self.token_to_id = {token: index for index, token in enumerate(self.tokens)}
        self.pad_id, self.unk_id, self.bos_id, self.eos_id = range(4)

    @classmethod
    def train(cls, texts, min_frequency=1, tokenizer_type="unicode_grapheme"):
        if min_frequency < 1:
            raise ValueError("min_frequency must be at least 1")
        if tokenizer_type not in TOKENIZER_TYPES:
            raise ValueError("unsupported tokenizer type")
        counts = Counter()
        for text in texts:
            counts.update(_tokens(text, tokenizer_type))
        learned = [token for token, count in counts.items()
                   if count >= min_frequency and token not in SPECIAL_TOKENS]
        learned.sort(key=lambda token: (-counts[token], token))
        return cls(SPECIAL_TOKENS + learned, tokenizer_type=tokenizer_type)

    @classmethod
    def from_jsonl(cls, path, min_frequency=1, tokenizer_type="unicode_grapheme"):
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
        return cls.train(texts, min_frequency=min_frequency, tokenizer_type=tokenizer_type)

    def encode(self, text, add_special_tokens=True):
        ids = [self.token_to_id.get(token, self.unk_id)
               for token in _tokens(text, self.tokenizer_type)]
        return [self.bos_id, *ids, self.eos_id] if add_special_tokens else ids

    def count_unknown_tokens(self, text):
        """Count input graphemes/codepoints absent from this vocabulary."""
        return sum(token not in self.token_to_id
                   for token in _tokens(text, self.tokenizer_type))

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
        payload = {"format_version": FORMAT_VERSION, "tokenizer_type": self.tokenizer_type,
                   "normalization": "NFC", "special_tokens": SPECIAL_TOKENS,
                   "tokens": self.tokens}
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path):
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("normalization") != "NFC" or payload.get("special_tokens") != SPECIAL_TOKENS:
            raise ValueError("incompatible tokenizer metadata")
        version = payload.get("format_version")
        if version == 1 and payload.get("tokenizer_type") == "unicode_codepoint":
            tokenizer_type = "unicode_codepoint"
        elif version == FORMAT_VERSION and payload.get("tokenizer_type") in TOKENIZER_TYPES:
            tokenizer_type = payload["tokenizer_type"]
        else:
            raise ValueError("unsupported tokenizer format")
        return cls(payload["tokens"], tokenizer_type=tokenizer_type)
