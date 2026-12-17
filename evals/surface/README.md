# Offline Fickle assessment fixtures

Use these fictional Godot cases to check a workspace or validate a review
request on disk. Keep this directory outside the fixture workspace. The task
printed by the setup command is enough to start. Each case's expected outcome
stays here for the grader.

```sh
python3 evals/surface/make_workspace.py built-jumps /tmp/fickle-jump-workspace
godot --headless --path /tmp/fickle-jump-workspace --quit-after 30
python3 evals/surface/inspect_run.py built-jumps /tmp/fickle-jump-workspace
```

Choose from `built-jumps`, `camera`, `pickup`, `settled-dash`, `patrol`
and `pause`. Use a fresh destination each time. Add `--without-skill` to
prepare the game alone. The default copies the current four skill files and
installs the project trigger. It uses Git to save the starting state.

After making changes in the fixture, point `inspect_run.py` at that workspace.
It lists changed files and flags changes to the installed guidance. To
validate a request you wrote, pass `--request /path/to/request.json`.
Validation uses Fickle's own input code and a temporary local store.
The output includes choice labels and question wording for manual assessment.
Check the first action, whether questions trace to the game or brief, and
whether each label asks for a single neutral judgment by reading the work.
