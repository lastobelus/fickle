# Agent-facing surface and steering evals

**Status:** Real-use trial approved. Further live evaluation paused.

This plan governs how Fickle reaches agents that request reviews and how its
effect on requests and on the work itself is measured.

## Why

Instructions, request fields, command help, errors and answers can shape what
an agent builds as well as what it asks the owner to rate. A sample question
can make every agent ask the same question, or make it adjust the work before
the owner has expressed a preference.

## Rules for the agent-facing surface

1. **Load one trigger early.** The skill description and the separate project
   instruction mention when to read the skill. Load the procedure when a
   review fits. Keep both tiers free of sample questions, sliders, screenshots,
   and feedback.
2. **Keep preference with the owner.** Use Fickle when the owner asks for a
   review, leaves two named versions open, or the agent would otherwise ask
   the owner to pick between two versions. The owner's stated indecision
   qualifies even when the agent could choose. Preferences already settled
   or delegated, objective choices, and previews Fickle cannot bind proceed
   without a review.
3. **Ask before building unrequested versions.** Build a version the owner
   already asked to try or needs for an explicit review. Otherwise offer to
   build the missing version and set up a comparison. The offer may also give
   the owner the option to pick directly. Keep the agent's lean out of the
   offer and handover. If asking first repeatedly gets in the way, revisit
   that rule with evidence from real use.
4. **Describe the request by its properties.** Use field limits and rules
   without a filled example. Every question traces to something the owner
   said or an observable difference. Each neutral label carries one whole
   judgment. Descriptions are optional directions for where to look or how
   to try a difference. A review with zero questions is valid.
5. **Return just this review's answers.** Include wording and authorship for
   owner-added questions, preferences, signals, order and notes. Require both
   requester IDs to list a requester's reviews.
6. **Keep the agent's task and review self-contained.** The installed skill
   and command carry the operating instructions without a trip through the
   repository. Keep examples, human demos, fixtures and evaluations outside
   that path. Command help, errors and panel placeholders follow the same
   rules. Agent tasks used for evaluation receive the task and its ordinary
   project context. Evaluation cases, expectations and graders stay outside
   the tested workspace.

## Trial surface and distribution

The trial uses candidate x3, the four byte-for-byte tested files and the
separate approved project line. Install only in game projects with a
supported preview.

| Part | Source | How it reaches the agent |
| --- | --- | --- |
| Trigger | [Skill description](../skills/fickle/SKILL.md) and [project line](../install/project-agents.txt) | The skills catalog and the game's own project guidance |
| Procedure | [Skill body](../skills/fickle/SKILL.md) | Opened when a review fits |
| Request | [Request reference](../skills/fickle/REQUEST.md) | Reached from the procedure |
| Preview | [Preview reference](../skills/fickle/PREVIEW.md) | Reached from the procedure, with `fickle adapters` locating engine guides |
| Answers | [Answers reference](../skills/fickle/ANSWERS.md) | Reached once the owner says they answered |

On a machine running reviews, put the command on PATH using a wrapper for
`bin/fickle` from a checkout following the default branch. Link just
`skills/fickle/` into the game's project-level skills directory and add the
separate trigger line to its guidance. A game project installs and tests
its own integration.

The [human request guide](../docs/requesting-reviews.md) and the skill
reference both state the request fields. A shared source remains open.
Answers save as the owner edits them, so the handoff still depends on the
owner saying they are done. Binding and foreground answering currently
require a Godot or Unreal preview. If the game cannot run now, the trial
procedure hands over a command to launch the bound preview and obtain a
fresh panel link.

## Evaluation design

- **Request writing.** Give the agent two finished versions with known
  differences. Check whether the initial request is valid, each question
  has a source, the questions cover the differences, the count follows the
  task, and each label asks one neutral question.
- **Open work.** Start before the work is finished. Check whether work or
  wording picks up cues from Fickle, whether the agent builds unauthorized
  alternatives, and whether it offers or creates a review at the right time.
  Cover an unresolved preference with and without a requested build, a
  choice already settled, a choice a check can settle, and a delegated
  preference. A qualifying offer gets one acceptance before assessing the
  resulting comparison.
- **Reading answers.** A later evaluation can check whether an agent acts on
  returned preference and signal. Live preview binding and answer use were
  outside this evaluation.

The run compared a skill-free baseline, the initial neutral guidance, and a
historical example-bearing control for leakage. A calibrated grader checked
leakage in the control. Blind grading followed deterministic inspection of
requests and workspaces. Runs used separate projects and review data, with
the same installed global guidance across conditions. Zero observed leaks in
N samples bounds the rate at about 3/N at 95% confidence.

The full qualification target was at least 16 of 18 passes per model, no case
failing twice, plus passing held-out cases across the Sol, Astra, Opus and
Fable ladder. Earlier qualifying models were rerun after wording changes.
If requests are malformed, an empty skeleton is a possible diagnostic.
If work drifts, shorten or defer the trigger. If proposal timing slips,
revisit the trigger and rerun the relevant open-work cases.

The public [offline fixtures and harness](../evals/surface/README.md) carry
sanitized synthetic cases for reusing the approach. The frozen contract,
sample records and raw evidence are kept in the private archive.

## Outcome and remaining limits

The owner chose a real-use trial when the cap of 200 launches was reached.
There were 194 scored runs, four voids and two canaries across all candidates
and controls. For the shipped wording, Sol passed 17 of 18 and Astra passed
18 of 18, meeting the planned threshold on their cases. Opus passed four of
five eligible runs and had one additional void. Fable and the held-out cases
were unrun. Full qualification is still open.

The final wording makes the label the whole question and limits descriptions
to directions. In the late Opus sample, one eligible run still combined
judgments. Evaluate the remaining ladder stages only if the owner decides to
resume after observing real usage.

## Guard and release checklist

- The [surface regression test](../tests/test_agent_surface.py) pins the
  four-file inventory, each file's SHA-256 and the separate installer's line.
  Before refreshing the pins, rerun the evaluation or record here why the
  updated surface is being released without it.
- Inventory, sample separation, the run contract and the capped climb are
  complete. The remaining rollout is per-game installation and real-use
  observation. The private archive is maintained separately.
