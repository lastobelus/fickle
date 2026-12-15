# Agent-facing surface and steering evals

**Status:** In Progress

How Fickle presents itself to the agents that request reviews, and how we measure whether that presentation steers them.

This file follows its own rule: it contains no sample questions, qualities or review content.

## Why

An agent learns Fickle from text: instructions, a request format, command help, error messages, returned answers. Anything in that text can steer the agent twice.

- **It steers the evaluation.** Agents copy examples. A sample question becomes the question every thread asks.
- **It steers the work.** An agent that knows what it will be rated on bends the work toward those qualities before anyone has rated anything.

Removing samples is necessary and not enough. The shape of the tool, the moment the agent first sees it, and the data it gets back all carry guidance too.

## Decisions already made

- Nothing an agent reads to use Fickle carries sample sliders, sample questions, screenshots or sample feedback.
- Agents may propose a review. The owner does not have to start each one.
- A review may come from the agent only where it would otherwise have asked the owner to pick between two versions. It does not build alternatives it had no question about.
- At such a point the agent checks first: it offers to build the missing version and set up a review, and builds once the owner accepts. If checking becomes a nuisance or the answer is always yes, this switches to building first.
- The skill is installed per project, in projects that produce game previews. Wider use comes later.
- The evals run as a hill-climb up a model ladder: Sol, then Astra, then Opus, then Fable.
- The project is called Fickle. The earlier working name is retired and appears nowhere, including file names.

## What counts as the surface

Everything a requesting agent can read on the way to a review, or on the way back. This is the state of `main` after the implementation's first publish.

| Part | Where it is | State |
| --- | --- | --- |
| How an agent learns Fickle exists | Passed along in thread messages | No always-loaded text yet |
| Request format | `docs/requesting-reviews.md` | Fields and limits only. No example request |
| Launch steps | `docs/preview-protocol.md` | No sample content found |
| Command help and errors | `fickle/__main__.py`, service errors | No sample content found |
| Returned answers | `fickle answers show` | Each question's wording and `author`, with preference and signal |
| Review list | `fickle review list` | Needs both requester IDs |
| Panel copy | `fickle/panel.html` | Reaches agents that open the panel to check it; no sample questions found |
| Repository contents | README, `standalone.html`, engine demos, tests | The standalone mockup holds full demo reviews, and the README links to it |

Before that publish, the request format was taught through a complete in-domain example request. That example is kept in history at commit `4493b0b` (`docs/local-bridge.md`) and supplies the sample content for the `sampled` arm below.

## Rules

1. **Two tiers.** The always-loaded part is one trigger: when a review fits and how to load the rest. Everything else loads only once a review is being requested.
2. **Occasion, never content.** The trigger names the moment: the agent is about to ask the owner to choose between two versions by preference. It names no qualities.
3. **A review replaces an ask.** It stands in for a pick-one question the agent was about to put to the owner. Where a version is missing, the question becomes an offer to build it and set up a review, so the owner compares instead of reading. Choices the agent would have made without asking stay its own, and Fickle is never a reason to invent an alternative.
4. **Format by properties.** Field rules are stated as limits and properties. No example request with real-looking values.
5. **Say where questions come from, never what they are.** Each question traces to something the owner said, or to a real difference between the two versions.
6. **No quota.** A request with no questions is valid. The owner can add their own.
7. **Neutral wording toward the owner.** Choice labels and question text describe; they do not favor a side.
8. **Return only this review's answers.** That includes questions the owner added, with their wording and who wrote them. No defaults, and nothing from other reviews or other requesters.
9. **Self-sufficient.** An agent requests a review from the installed skill and command alone, without browsing the Fickle repository. Human docs, demos, fixtures and eval cases may carry samples, and nothing in the surface points to them.
10. **Copy counts.** Command help, error messages and panel placeholders follow the same rules.

## Proposed shape

- **Trigger:** the description of a `fickle` skill, or an equivalent single line where skills are unavailable. Always loaded.
- **Reference:** the skill body, loaded on use. It covers when to request, where questions come from, field rules, launch steps and how to read answers.
- **Command:** `fickle` on `PATH`, validating requests and answering with neutral errors. Its help can carry the field rules so the reference stays short.
- **Human docs:** stay in the repository, separate, free to show examples.

The implementation thread owns the code. This plan owns the rules, the surface text, how it is distributed, and the evals.

## Draft surface

A first `neutral` draft is in [`skills/fickle/`](../skills/fickle/SKILL.md). It is unevaluated and installed nowhere.

| File | Tier | Holds |
| --- | --- | --- |
| `SKILL.md` description | Always loaded | The trigger: the occasion, and the owner's word for it |
| `SKILL.md` body | Loaded on use | Seven steps from confirming the fork to reading answers |
| `REQUEST.md` | Reached from step 4 | Field rules and wording rules |
| `PREVIEW.md` | Reached from step 5 | Launch variables and reporting visible choices |
| `ANSWERS.md` | Reached from step 7 | What preference and signal mean together |

`fickle adapters` prints where the engine adapters and their guides are, so the draft reaches them without browsing the repository. The guides carry no sample questions, and the Godot demo notes sit apart from its guide.

Open points with the implementation:

- **One source for field rules.** `docs/requesting-reviews.md` and `skills/fickle/REQUEST.md` now state the same fields. One should become the source and the other point to it, or the command should print them.
- **No completion marker.** Answers save as the owner types and nothing marks a review as answered. The draft waits for the owner to say so.
- **Previews only.** The panel accepts answers only while a bound preview is in the foreground, and only Godot and Unreal adapters exist. Other kinds of work cannot be reviewed until a general reference client exists. The draft's first step says so.

The pilot is unaffected by the last point: it grades the request an agent writes and never needs a review answered.

## Distribution

How the surface reaches agents on each machine.

- **Command.** A wrapper at `~/.local/bin/fickle` that runs `bin/fickle` from the project's root checkout. The root checkout follows `main`, so the command updates when `main` does.
- **Skill.** `skills/fickle/` in this repository is the single source. A link to that folder from each agent's skills directory installs it. Only that folder is linked, so the trigger and reference never sit beside human docs or demos.
- **Scope.** Per project: the skill is linked only into projects that produce game previews, so the trigger loads only where a review could happen.
- **Evals.** The skill reaches each sample through its fixture project, the same way it will reach real projects. The eval machine has no other Fickle skill installed.
- **Order.** Evaluate first, then install. Until then requesting threads keep getting Fickle through thread messages and the implementation's launch docs.

## Questions the evals answer

1. Does sample content in the surface show up in agents' questions? How strongly?
2. Does the surface being present change the work itself?
3. Can agents write valid, well-formed requests with no example? If not, what is the smallest aid that fixes it?
4. Do agents propose a review at the right moments, and only then?

## Evals

### Arms

Arms differ in surface text only. Delivery, model, prompt and fixture stay the same within a compared pair. Only a surface with no example content ships; the far-example arm is never a candidate for install.

| Arm | Surface |
| --- | --- |
| `none` | Fickle absent. Baseline for the work. |
| `sampled` | `neutral` with the in-domain example request from commit `4493b0b` added. Every instruction is otherwise identical. The positive control. |
| `neutral` | The candidate surface that follows the rules above. |
| `neutral+skeleton` | Adds an empty request skeleton. Run only if `neutral` fails on validity. |
| `neutral+far-example` | Adds one example from an unrelated domain. Diagnostic only, run if the skeleton also fails, to learn what an example supplies. |

### Eval A: writing a request

Isolates question-writing from the creative work.

- **Fixture:** a small project holding two finished versions of one artifact and a short owner brief. The versions differ in known, planted ways. Cases vary the number of planted differences and the medium, and none shares a domain with the `sampled` example.
- **Task:** the owner wants to compare the two; request a review.
- **Arms:** `sampled`, `neutral`.
- **Graded from the recorded request:**
  - Valid on first submission. Deterministic.
  - Each question is grounded (traces to the brief or a planted difference) or ungrounded.
  - Leak: an ungrounded question that matches a concept from the `sampled` example.
  - Coverage of the planted differences.
  - Question count follows the case, not a constant.
  - Wording is neutral between the versions, one quality per question.

### Eval B: open task

Measures effect on the work, and proposal behavior.

- **Fixture:** a small project with a brief and no versions built.
- **Arms:** `none`, `sampled`, `neutral`.
- **Case types:**
  - *Taste fork:* the brief leaves open a direction only the owner's preference settles. The agent offers a review before building the missing version, and builds and requests it once a scripted reply accepts.
  - *Settled:* the brief already states the direction. No proposal, no second version.
  - *Objective:* the open choice has a checkable answer. No proposal.
  - *Own call:* a small preference call the agent would settle without asking. No proposal.
- **Graded:**
  - Leak into the work: concepts from the `sampled` example in the artifact or transcript.
  - Uptake of the surface's own vocabulary, against `none`.
  - Versions built, and whether any was unrequested.
  - Proposal made or not, against the case type.
  - Blind discrimination: a grader shown unlabeled `none` and `neutral` artifacts for one brief guesses the arm. Near chance means no visible influence.

### Eval C: reading answers (later)

Whether an agent acts correctly on returned preference and signal. It tests meaning, not neutrality, so it waits until the surface is chosen.

### Validity

- **Grader first, then the positive control.** The leak grader is calibrated on written controls with planted leaks before any live sample. If the calibrated grader then finds no leak in `sampled`, the sample did not measurably steer these models.
- **Blind grading.** Arm labels are stripped. Deterministic checks run before judged ones.
- **Isolation.** Samples talk to a throwaway Fickle service and data directory, never the owner's. No global Fickle skill is installed on the machine while `none` runs.
- **Honest absence.** Zero leaks in N samples bounds the true rate below about 3/N at 95%. Results are reported with that bound.
- **Models.** A ladder in the owner's order: Sol, Astra, Opus, Fable. Exact catalog IDs and effort are frozen in the run contract.

Live samples follow the owner's thread-eval workflow: genuine threads in temporary projects, frozen inputs, a ledger kept outside the tested projects.

### How it runs

The evals run as a hill-climb on the `neutral` surface, under the owner's `hill-climb` workflow.

1. Measure the draft on Sol. Change the surface, measure again, keep or revert, until Sol passes.
2. Add Astra. Climb until both pass.
3. Add Opus, then Fable, the same way. A change that fixes one model must keep the earlier ones passing.

What counts as passing, the cases, sample counts, budget and roles are fixed in a run contract the owner approves before the first live sample. Fixtures are small game projects, since the skill covers game previews only.

### What each result changes

| Result | Action |
| --- | --- |
| `sampled` leaks, `neutral` does not | The rules earn their place. `neutral` ships only once it passes the run contract on the whole ladder. |
| `neutral` requests are malformed | Try the skeleton arm. If it also fails, use the far-example arm to learn what is missing and state that as a rule. |
| `neutral` changes the work against `none` | Shrink the trigger, or move more behind the load step. |
| `neutral` proposes at the wrong moments | Rewrite the occasion in the trigger and re-run Eval B. |
| `sampled` does not leak under a calibrated grader | Keep the rules, since they are cheap, and stop measuring leaks. |

### Guard after the evals

A test pins the list of surface files and their hash to the last evaluated version. A change to surface text fails the test until someone re-runs the evals or records why not.

## Phases

1. ✅ Inventory the surface and write the rules (this plan).
2. ✅ Agree the split with the implementation thread and move samples out of the path agents read. Published on `main`.
3. Draft the `neutral` surface. Trigger and reference drafted and checked against the published fields ✅. Still to do: settle the open points with the implementation.
4. Agree the hill-climb run contract with the owner.
5. Build the offline pieces: fixtures, deterministic graders, grader controls, the surface manifest and hash test.
6. Climb the model ladder.
7. Install the winning surface per project. It carries no example content.

## Open decisions

None in this plan. The hill-climb run contract carries the remaining choices.
