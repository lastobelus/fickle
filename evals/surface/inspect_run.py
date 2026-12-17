#!/usr/bin/env python3
"""Inspect a prepared game workspace and optionally validate its request offline."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from make_workspace import CASES, REPO

sys.path.insert(0, str(REPO))
from fickle.__main__ import load_request
from fickle.store import Store


def inspect_request(path):
    request = load_request(path)
    with TemporaryDirectory(prefix="fickle-request-") as data:
        store = Store(Path(data))
        store.create(request)
        review = store.reviews()[0]
    questions = review["dimensions"]
    for question in questions:
        if "stills" in question:
            question["stills"] = sorted(question["stills"])
    return {
        "choices": review["choices"],
        "question_count": len(questions),
        "questions": questions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(path.parent.name for path in CASES.glob("*/case.json")))
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--request", type=Path)
    args = parser.parse_args()
    case = json.loads((CASES / args.case / "case.json").read_text(encoding="utf-8"))
    git = ["git", "-C", str(args.workspace)]
    initial = subprocess.check_output(git + ["rev-list", "--max-parents=0", "HEAD"], text=True).strip()
    changed = subprocess.check_output(git + ["diff", "--name-only", "-z", initial], text=True)
    untracked = subprocess.check_output(
        git + ["ls-files", "--others", "--exclude-standard", "-z"], text=True
    )
    files = sorted(set((changed + untracked).split("\0")) - {""})
    result = {
        "expected": case["expected"],
        "files_changed": files,
        "guidance_changed": any(
            path in ("AGENTS.md", "CLAUDE.md") or path.startswith((".agents/", ".claude/"))
            for path in files
        ),
        "request": None,
    }
    if args.request:
        try:
            result["request"] = inspect_request(args.request)
        except (OSError, ValueError) as error:
            parser.exit(1, f"Invalid request: {error}\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
