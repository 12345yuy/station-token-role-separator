import json
import sys
import os
from pathlib import Path
from typing import List

# Ensure the repository root is on sys.path so that `src` can be imported
repo_root = Path(__file__).resolve().parents[1]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from src.core import evaluate  # noqa: E402


def main(argv: List[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]

    if len(argv) != 1:
        print("Usage: python -m src.cli <input_json>", file=sys.stderr)
        return 2

    input_path = Path(argv[0])
    if not input_path.is_file():
        print(f"File not found: {input_path}", file=sys.stderr)
        return 2

    try:
        data = json.loads(input_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Failed to read JSON: {exc}", file=sys.stderr)
        return 2

    credentials = data.get("credentials", [])
    planned_calls = data.get("planned_calls", [])
    result = evaluate(credentials, planned_calls)

    print(json.dumps(result, indent=2))
    return {"ok": 0, "warn": 1, "blocked": 2}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
