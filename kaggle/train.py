"""Train a small Sinhala GPT from scratch on Kaggle, resuming from a checkpoint.

Kaggle accepts a single script, so kaggle/build.py prepends app/tokenizer.py.
Text comes from Sinhala Wikipedia, plus Sinhala Wikibooks and Wiktionary
(all CC BY-SA 4.0, written by their contributors).
"""
import bz2
import hashlib
import json
import math
import os
import random
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from app.tokenizer import SinhalaTokenizer, SPECIAL_TOKENS  # removed by build.py
from app.sinhala_exam import practice_sentences, sit_exam  # removed by build.py
from app.qa_data import definition_pairs, prompt, review_set, training_text  # removed by build.py
from app.reasoning import sit_reasoning_exam, training_examples  # removed by build.py

DUMP_URL = "https://dumps.wikimedia.org/siwiki/latest/siwiki-latest-pages-articles.xml.bz2"
# Extra human-written text under the same licence. Used for training only.
EXTRA_DUMPS = {name: f"https://dumps.wikimedia.org/{name}/latest/{name}-latest-pages-articles.xml.bz2"
               for name in ("siwikibooks", "siwiktionary")}
EXPECT_CHECKPOINT = False  # set to True by the workflow when a checkpoint is attached
CONFIG = {"layers": 8, "heads": 8, "width": 512, "block": 256}  # about 29M parameters
MAX_VOCAB = 8000
TUNED = {}  # filled from kaggle/champion.json by build.py
OWNER_PAIRS = []  # filled from data/owner_qa.jsonl by build.py
DEFAULTS = {"lr": 3e-4, "weight_decay": 0.1}
EVAL_BATCH = 16  # fixed, so that validation losses are comparable


def clean_wikitext(text):
    """Rough removal of wiki markup. Returns paragraphs that are mostly Sinhala."""
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", " ", text, flags=re.S)
    for pattern in (r"\{\{[^{}]*\}\}", r"\{\|(?:(?!\{\|).)*?\|\}"):
        previous = None
        while previous != text:
            previous, text = text, re.sub(pattern, " ", text, flags=re.S)
    text = re.sub(r"\[\[(?:[^\[\]|]*:)[^\[\]]*\]\]", " ", text)
    text = re.sub(r"\[\[(?:[^\[\]|]*\|)?([^\[\]]*)\]\]", r"\1", text)
    text = re.sub(r"\[https?://\S+\s*([^\]]*)\]", r"\1", text)
    text = re.sub(r"<[^>]+>|'{2,}|^[=*#:;]+|=+\s*$", " ", text, flags=re.M)
    paragraphs = []
    for line in text.split("\n"):
        line = " ".join(line.split())
        letters = [c for c in line if c.isalpha()]
        if len(line) >= 40 and letters and sum("\u0d80" <= c <= "\u0dff" for c in letters) / len(letters) > 0.6:
            paragraphs.append(line)
    return paragraphs


def read_dump(path):
    """Yield (page_id, text) for article pages."""
    with bz2.open(path, "rb") as stream:
        for _, element in ET.iterparse(stream):
            if element.tag.rsplit("}", 1)[-1] != "page":
                continue
            fields = {child.tag.rsplit("}", 1)[-1]: child for child in element}
            if fields["ns"].text == "0" and "redirect" not in fields:
                body = next((c.text for c in fields["revision"] if c.tag.endswith("}text") or c.tag == "text"), None)
                paragraphs = clean_wikitext(body or "")
                if paragraphs:
                    yield fields["id"].text, "\n".join(paragraphs)
            element.clear()


def is_validation(page_id):
    """Stable split, so that a page never moves between runs."""
    return int(hashlib.sha256(page_id.encode()).hexdigest(), 16) % 50 == 0


def download(url, path):
    request = urllib.request.Request(url, headers={"User-Agent": "SL-Sinhala-AI training"})
    with urllib.request.urlopen(request, timeout=120) as response, open(path, "wb") as output:
        while chunk := response.read(1 << 20):
            output.write(chunk)


def read_extra(dumps):
    """Return (texts, characters per source). A source that fails is skipped and reported as None."""
    texts, characters = [], {}
    for name, location in dumps.items():
        try:
            path = location
            if location.startswith("https://"):
                path = f"/tmp/{name}.xml.bz2"
                download(location, path)
            found = [text for _, text in read_dump(path)]
        except (OSError, EOFError, ET.ParseError) as error:
            print(f"warning: {name} skipped: {error}", flush=True)
            characters[name] = None
            continue
        texts += found
        characters[name] = sum(map(len, found))
    return texts, characters


def find_checkpoint(input_dir):
    found = sorted(Path(input_dir).rglob("checkpoint.pt")) if Path(input_dir).is_dir() else []
    return found[0] if found else None


def main():
    import torch
    from torch import nn
    from torch.nn import functional as F

    started = time.time()
    work = Path(os.environ.get("WORK_DIR", "/kaggle/working"))
    work.mkdir(parents=True, exist_ok=True)
    max_seconds = float(os.environ.get("MAX_HOURS", "5")) * 3600
    max_steps = int(os.environ.get("MAX_STEPS", "0"))
    batch = int(os.environ.get("BATCH", "64"))
    settings = {**DEFAULTS, **TUNED}
    lr = float(os.environ.get("LR", settings["lr"]))
    weight_decay = float(os.environ.get("WEIGHT_DECAY", settings["weight_decay"]))
    torch.manual_seed(int(os.environ.get("SEED", "0")))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu" and not os.environ.get("ALLOW_CPU"):
        raise SystemExit("No GPU. Verify your phone number on Kaggle and check the GPU quota.")

    checkpoint_path = find_checkpoint(os.environ.get("INPUT_DIR", "/kaggle/input"))
    if EXPECT_CHECKPOINT and checkpoint_path is None:
        raise SystemExit("A checkpoint was expected but not found; refusing to restart from zero.")
    saved = torch.load(checkpoint_path, map_location=device, weights_only=True) if checkpoint_path else None

    dump = os.environ.get("CORPUS_FILE")
    if not dump:
        dump = "/tmp/siwiki.xml.bz2"
        download(DUMP_URL, dump)
        extra_dumps = EXTRA_DUMPS
    else:  # local test runs stay offline
        extra_dumps = {}

    train_texts, validation_texts = [], []
    for page_id, text in read_dump(dump):
        (validation_texts if is_validation(page_id) else train_texts).append(text)
    if not train_texts or not validation_texts:
        raise SystemExit("Not enough text in the corpus.")
    extra_texts, extra_characters = read_extra(extra_dumps)

    if saved:
        tokenizer = SinhalaTokenizer(saved["vocabulary"])
        config = saved["config"]
    else:
        full = SinhalaTokenizer.train(train_texts, min_frequency=2)
        tokenizer = SinhalaTokenizer(full.tokens[:MAX_VOCAB])
        config = CONFIG

    def encode(texts):
        ids = []
        for text in texts:
            ids.extend(tokenizer.encode(text))
        return torch.tensor(ids, dtype=torch.long)

    data = {"train": encode(train_texts), "validation": encode(validation_texts)}
    if extra_texts:
        data["train"] = torch.cat([data["train"], encode(extra_texts)])
    # About 2% of training is grammar practice; validation stays pure Wikipedia.
    practice = encode(["\n".join(practice_sentences())])
    repeats = len(data["train"]) // (50 * len(practice))
    data["train"] = torch.cat([data["train"], practice.repeat(repeats)])
    # Question-answer form of the learned articles: at most about 5%, never more than 5 copies.
    learned_pairs, unseen_pairs = definition_pairs(train_texts), definition_pairs(validation_texts)
    if learned_pairs:
        answers = encode([training_text(learned_pairs)])
        data["train"] = torch.cat([data["train"], answers.repeat(min(5, len(data["train"]) // (20 * len(answers))))])
    # Step-by-step arithmetic and comparison: at most about 5% of training.
    reasoning = encode(["".join(training_examples())])
    data["train"] = torch.cat([data["train"], reasoning[:len(data["train"]) // 20]])
    # The owner's own questions are few, so they are repeated: at most about 1% of training.
    if OWNER_PAIRS:
        owner = encode([training_text(OWNER_PAIRS)])
        data["train"] = torch.cat([data["train"], owner.repeat(min(20, len(data["train"]) // (100 * len(owner))))])
    block, width = config["block"], config["width"]

    class Block(nn.Module):
        def __init__(self):
            super().__init__()
            self.norm1, self.norm2 = nn.LayerNorm(width), nn.LayerNorm(width)
            self.attention = nn.Linear(width, 3 * width)
            self.project = nn.Linear(width, width)
            self.mlp = nn.Sequential(nn.Linear(width, 4 * width), nn.GELU(), nn.Linear(4 * width, width))

        def forward(self, x):
            b, t, _ = x.shape
            q, k, v = (part.view(b, t, config["heads"], -1).transpose(1, 2)
                       for part in self.attention(self.norm1(x)).chunk(3, dim=-1))
            y = F.scaled_dot_product_attention(q, k, v, is_causal=True)
            x = x + self.project(y.transpose(1, 2).reshape(b, t, width))
            return x + self.mlp(self.norm2(x))

    class GPT(nn.Module):
        def __init__(self):
            super().__init__()
            self.tokens = nn.Embedding(len(tokenizer.tokens), width)
            self.positions = nn.Embedding(block, width)
            self.blocks = nn.ModuleList(Block() for _ in range(config["layers"]))
            self.norm = nn.LayerNorm(width)
            self.apply(self.initialise)

        @staticmethod
        def initialise(module):
            if isinstance(module, (nn.Linear, nn.Embedding)):
                nn.init.normal_(module.weight, std=0.02)

        def forward(self, ids):
            x = self.tokens(ids) + self.positions(torch.arange(ids.shape[1], device=ids.device))
            for layer in self.blocks:
                x = layer(x)
            return self.norm(x) @ self.tokens.weight.T

    model = GPT().to(device)
    optimiser = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    scaler = torch.amp.GradScaler(device, enabled=device == "cuda")
    step = 0
    if saved:
        model.load_state_dict(saved["model"])
        optimiser.load_state_dict(saved["optimiser"])
        step = saved["step"]
        for group in optimiser.param_groups:  # the saved state holds the old values
            group.update(lr=lr, weight_decay=weight_decay)
    print(f"device={device} parameters={sum(p.numel() for p in model.parameters()):,} "
          f"train_tokens={len(data['train']):,} start_step={step}", flush=True)

    def sample_batch(split, generator=None, batch=batch):
        source = data[split]
        if len(source) <= block + 1:
            raise SystemExit(f"{split} text is too short")
        starts = torch.randint(len(source) - block - 1, (batch,), generator=generator)
        x = torch.stack([source[i:i + block] for i in starts])
        y = torch.stack([source[i + 1:i + block + 1] for i in starts])
        return x.to(device), y.to(device)

    def loss_of(x, y):
        with torch.autocast(device, enabled=device == "cuda"):
            logits = model(x)
            return F.cross_entropy(logits.reshape(-1, logits.shape[-1]), y.reshape(-1))

    def save():
        temporary = work / "checkpoint.tmp"
        torch.save({"model": model.state_dict(), "optimiser": optimiser.state_dict(), "step": step,
                    "vocabulary": tokenizer.tokens, "config": config}, temporary)
        temporary.replace(work / "checkpoint.pt")

    last_save = time.time()
    while time.time() - started < max_seconds and not (max_steps and step >= max_steps):
        loss = loss_of(*sample_batch("train"))
        optimiser.zero_grad(set_to_none=True)
        scaler.scale(loss).backward()
        scaler.unscale_(optimiser)
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimiser)
        scaler.update()
        step += 1
        if step % 200 == 0:
            print(f"step={step} train_loss={loss.item():.3f}", flush=True)
        if time.time() - last_save > 900:
            save()
            last_save = time.time()
    save()

    model.eval()
    with torch.no_grad():
        generator = torch.Generator().manual_seed(0)
        validation_loss = sum(loss_of(*sample_batch("validation", generator, EVAL_BATCH)).item() for _ in range(50)) / 50
        ids = tokenizer.encode("ශ්‍රී ලංකාව", add_special_tokens=False) or [tokenizer.bos_id]
        ids = torch.tensor([ids], device=device)
        for _ in range(200):
            probabilities = F.softmax(model(ids[:, -block:])[0, -1].float() / 0.8, dim=-1)
            probabilities[:len(SPECIAL_TOKENS)] = 0
            ids = torch.cat([ids, torch.multinomial(probabilities, 1)[None]], dim=1)
    sample = tokenizer.decode(ids[0].tolist())

    def loss_of_sentence(text):
        encoded = torch.tensor([[tokenizer.bos_id] + tokenizer.encode(text, add_special_tokens=False)[:block]],
                               device=device)
        with torch.no_grad():
            return F.cross_entropy(model(encoded[:, :-1])[0].float(), encoded[0, 1:]).item()

    exam = sit_exam(loss_of_sentence, validation_texts)

    def generate(text, lines=1):
        """Greedy continuation of text, ending after this many lines."""
        asked = tokenizer.encode(text, add_special_tokens=False)[-block:]
        reply = []
        with torch.no_grad():
            while len(reply) < 120 and lines:
                logits = model(torch.tensor([(asked + reply)[-block:]], device=device))[0, -1]
                logits[:len(SPECIAL_TOKENS)] = float("-inf")
                reply.append(int(logits.argmax()))
                lines -= tokenizer.tokens[reply[-1]] == "\n"
        return tokenizer.decode(reply).rstrip()

    reasoning_exam = sit_reasoning_exam(lambda text: generate(text, lines=2))
    answers = [{"source": source, "question": question, "answer": generate(prompt(question)).strip(), "article": article}
               for source, question, article in review_set(learned_pairs, unseen_pairs)]
    metrics = {"step": step, "validation_loss": validation_loss, "perplexity": math.exp(min(validation_loss, 20)),
               "exam": exam, "reasoning": reasoning_exam,
               "reasoning_unknown": tokenizer.count_unknown_tokens("".join(training_examples(count=200))), "qa_pairs": len(learned_pairs), "extra_characters": extra_characters, "answers": answers}
    (work / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    (work / "sample.txt").write_text(sample, encoding="utf-8")
    (work / "ATTRIBUTION.txt").write_text(
        "Training text, CC BY-SA 4.0:\n"
        "Sinhala Wikipedia contributors, https://si.wikipedia.org\n"
        "Sinhala Wikibooks contributors, https://si.wikibooks.org\n"
        "Sinhala Wiktionary contributors, https://si.wiktionary.org\n", encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False), sample, sep="\n")


if __name__ == "__main__":
    main()
