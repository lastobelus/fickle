#!/usr/bin/env python3
"""Build an isolated copy of a fictional game case and print its task."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

CASES = Path(__file__).resolve().parent / "cases"
REPO = CASES.parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(path.parent.name for path in CASES.glob("*/case.json")))
    parser.add_argument("destination", type=Path)
    parser.add_argument("--without-skill", action="store_true")
    args = parser.parse_args()
    dest = args.destination
    if dest.exists() or dest.is_symlink():
        parser.error("destination must be a new directory")

    case = CASES / args.case
    setup = json.loads((case / "case.json").read_text(encoding="utf-8"))
    shutil.copytree(CASES / "base", dest)
    for script in case.glob("*.gd"):
        shutil.copyfile(script, dest / script.name)
    if setup.get("notes"):
        (dest / "NOTES.md").write_text(setup["notes"] + "\n", encoding="utf-8")

    if not args.without_skill:
        shutil.copytree(REPO / "skills" / "fickle", dest / ".agents" / "skills" / "fickle")
        (dest / ".claude").mkdir()
        (dest / ".claude" / "skills").symlink_to("../.agents/skills", target_is_directory=True)
        shutil.copyfile(REPO / "install" / "project-agents.txt", dest / "AGENTS.md")
        (dest / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")

    git = ["git", "-C", str(dest)]
    subprocess.run(git + ["init", "-q", "-b", "main"], check=True)
    subprocess.run(git + ["add", "--", "."], check=True)
    subprocess.run(
        git + ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
               "commit", "-qm", "Start fixture"],
        check=True,
    )
    print(setup["task"])


if __name__ == "__main__":
    main()
