"""Safe JSON report output that never overwrites existing user files."""
import json
from pathlib import Path


def write_json_new(path, payload):
    """Create a JSON report exclusively; preserve existing files and symlinks."""
    target = Path(path)
    if target.exists() or target.is_symlink():
        return {"status": "blocked", "reason": "refusing to overwrite existing output",
                "output_written": False}
    target.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    try:
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(rendered)
    except FileExistsError:
        return {"status": "blocked", "reason": "output already exists",
                "output_written": False}
    return {"status": "created", "output_path": str(target), "output_written": True}
