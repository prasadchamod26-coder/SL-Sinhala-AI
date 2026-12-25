"""Ask a local open code model for one new module and its tests. Nothing is executed here.

The model is Qwen2.5-Coder-7B-Instruct (Apache 2.0). Output is limited to
app/generated/<name>.py and tests/test_generated_<name>.py.
"""
import ast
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


def prompt(task, name):
    return (
        "Write Python 3.12 using only the standard library.\n"
        f"Task: {task}\n"
        "Reply with exactly two fenced python code blocks and nothing else. "
        f"First: the module app/generated/{name}.py. "
        f"Second: unittest tests that import from app.generated.{name}."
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

    name, task = os.environ["NAME"], os.environ["TASK"]
    module_path, test_path = paths(name)
    if Path(module_path).exists() or Path(test_path).exists():
        raise SystemExit("A module with this name already exists. Choose another name.")
    model = Llama.from_pretrained(repo_id=MODEL, filename=FILE, n_ctx=4096, n_threads=os.cpu_count(), verbose=False)
    reply = model.create_chat_completion(
        messages=[{"role": "user", "content": prompt(task, name)}], temperature=0.2, max_tokens=2000
    )["choices"][0]["message"]["content"]
    print(reply, flush=True)
    output = Path(sys.argv[1])
    for relative, content in zip((module_path, test_path), parse(reply)):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    main()
