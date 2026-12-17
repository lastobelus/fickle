# Fickle

Compare two creative directions in a side panel while you try the preview on another screen. The A/B rating gives direction. A separate mini slider records whether a quality needs refining or feels settled, even when you already favor A or B.

## Run a local review

Fickle runs on Python 3.9 or newer. From this checkout, start the local service on the Mac running the preview.

```sh
./bin/fickle serve
```

[Create a review and wire a preview](docs/preview-protocol.md) using a JSON request. Open the returned panel link in the same Mac's LastCode Browser. The link issues a one-use owner session. To reopen a review in a different tab or profile, use `./bin/fickle panel link REVIEW_ID`.

- Add [the Godot node](adapters/godot/README.md) or [the Unreal plugin](adapters/unreal/README.md) to the preview. Each reports native focus and its actual visible choices, and dims when another review is emphasized.
- Drag a question by its six-dot grip and hold near a panel edge to scroll. With the grip focused, use Up or Down. Use the position menu to insert a question.
- Use `./bin/fickle review list --environment-id ENV --thread-id THREAD` to find a review by requester. Use `./bin/fickle answers show REVIEW_ID --json` to retrieve its answers.
- [Read how binding and storage work](docs/local-bridge.md). Reviews, ratings, notes and reference images live in local per-user storage outside the project checkout.

## Install the agent skill in a game project

Make `bin/fickle` available as `fickle` on the project's PATH. Link the
[skill directory](skills/fickle/) at `.agents/skills/fickle` for Codex
or `.claude/skills/fickle` for Claude Code in the game project. Add [the trigger line](install/project-agents.txt) to the game's
`AGENTS.md` alongside its existing guidance. For a client that reads
`CLAUDE.md`, ensure it also loads that project guidance.

The [release plan](plans/agent-facing-surface-and-steering-evals.md) records
the trial scope and the checks behind it.

## Keep a standalone draft

The original [standalone mockup](standalone.html) still runs on its own and uses the same browser storage keys. Open it at its original address and in its original browser profile to recover drafts.

Use **Export drafts for Fickle** in the original panel, then **Import drafts from the old standalone panel** in the live panel. The private export carries ratings, signals, custom questions, priority order and notes. Re-importing the same browser's drafts leaves its already imported reviews intact. The originals remain in the old panel. To import through the CLI, use `./bin/fickle review import /path/to/fickle-drafts.json`.

## Checks

Run `python3 -m unittest discover -s tests` for the service tests and `python3 adapters/godot/tests/check.py` for the Godot reference client's headless checks. The [Godot demo](adapters/godot/demo/README.md) and the [Unreal guide](adapters/unreal/README.md) describe their native integration checks.
