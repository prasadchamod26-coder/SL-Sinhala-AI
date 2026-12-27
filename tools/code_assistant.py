"""Ask a local open code model for one new module and its tests. Nothing is executed here.

The model is Qwen2.5-Coder-7B-Instruct (Apache 2.0). Output is limited to
app/generated/<name>.py and tests/test_generated_<name>.py.
"""
import ast
import json
import os
import re
import sys
from pathlib import Path

MODEL = "Qwen/Qwen2.5-Coder-7B-Instruct-GGUF"
FILE = "qwen2.5-coder-7b-instruct-q4_k_m.gguf"


def paths(name):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,30}", name):
        raise ValueError("Name must use lower-case letters, digits and underscores.")
    return f"app/generated/{name}.py", f"tests/test_generated_{name}.py"


def choice_prompt(existing):
    return (
        "You are improving a Sinhala language AI project written in Python. "
        "Existing modules: " + ", ".join(existing) + ".\n"
        "Choose ONE small, new, useful standard-library utility that is missing, "
        "for example for Sinhala text processing or training data cleaning. "
        "Reply with exactly two lines:\nNAME: lower_case_module_name\nTASK: one sentence"
    )


def parse_choice(reply, existing):
    name = re.search(r"^NAME:\s*`?([a-z][a-z0-9_]{0,30})`?\s*$", reply, flags=re.M)
    task = re.search(r"^TASK:\s*(.{10,300})$", reply, flags=re.M)
    if not name or not task:
        raise ValueError("The model did not reply with NAME and TASK.")
    if name[1] in existing:
        raise ValueError(f"A module called {name[1]} already exists.")
    return name[1], task[1].strip()


def prompt(task, name):
    return (
        "Write Python 3.12 using only the standard library.\n"
        f"Task: {task}\n"
        "Reply with exactly two fenced python code blocks and nothing else. "
        f"First: the module app/generated/{name}.py. "
        f"Second: unittest tests that import from app.generated.{name}. "
        "Keep both short: at most 3 tests, each string under 30 characters, never repeat words."
    )


def parse(reply):
    """Return (module, tests); refuse anything that is not two valid Python files."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", reply, flags=re.S)
    if len(blocks) != 2:
        raise ValueError(f"Expected two code blocks, got {len(blocks)}.")
    for block in blocks:
        ast.parse(block)
    if "unittest" not in blocks[1] or "def test" not in blocks[1]:
        raise ValueError("The second block has no unittest tests.")
    return blocks[0], blocks[1]


def main():
    from llama_cpp import Llama

    name, task = os.environ.get("NAME", "").strip(), os.environ.get("TASK", "").strip()
    model = Llama.from_pretrained(repo_id=MODEL, filename=FILE, n_ctx=4096, n_threads=os.cpu_count(), verbose=False)

    def ask(text, temperature, max_tokens):
        return model.create_chat_completion(
            messages=[{"role": "user", "content": text}], temperature=temperature, max_tokens=max_tokens,
            repeat_penalty=1.15
        )["choices"][0]["message"]["content"]

    if not (name and task):  # nobody asked for anything: the model chooses
        existing = sorted({path.stem for path in Path("app").rglob("*.py")})
        chosen = ask(choice_prompt(existing), 0.8, 150)
        print(chosen, flush=True)
        name, task = parse_choice(chosen, existing)
    module_path, test_path = paths(name)
    if Path(module_path).exists() or Path(test_path).exists():
        raise SystemExit("A module with this name already exists. Choose another name.")
    for attempt in range(3):
        reply = ask(prompt(task, name), 0.2 + 0.3 * attempt, 1500)
        print(reply, flush=True)
        try:
            files = parse(reply)
            break
        except (ValueError, SyntaxError) as error:
            print(f"Attempt {attempt + 1} was not usable: {error}", flush=True)
    else:
        raise SystemExit("The model did not produce usable code in three attempts.")
    output = Path(sys.argv[1])
    for relative, content in zip((module_path, test_path), files):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")
    (output / "task.json").write_text(json.dumps({"name": name, "task": task}), encoding="utf-8")


if __name__ == "__main__":
    main()
