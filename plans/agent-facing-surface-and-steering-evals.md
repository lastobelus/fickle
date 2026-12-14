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
- The project is called Fickle. The earlier working name is retired and appears nowhere, including file names.

## What counts as the surface

Everything a requesting agent can read on the way to a review, or on the way back. Paths marked † are on the implementation branch and not yet on `main`.

| Part | Where it is today | State today |
| --- | --- | --- |
| How an agent learns Fickle exists | Passed along in thread messages | No always-loaded text yet |
| Request format | `docs/local-bridge.md` † | Taught through a complete in-domain example request |
| Launch steps | `docs/preview-protocol.md` † | No sample questions; includes a sample preview name |
| Command help and errors | `fickle/__main__.py` †, service errors | No sample content found |
| Returned answers | `fickle answers show` † | Returns id, preference and signal for each question, without its wording |
| Review list | `fickle review list` † | Lists every requester's reviews unless filtered |
| Panel copy | `fickle/panel.html` † | Reaches agents that open the panel to check it; no sample questions found |
| Repository contents | README, mockup, engine demos, tests | Mockup holds full demo reviews under the retired name |

## Rules

1. **Two tiers.** The always-loaded part is one trigger: when a review fits and how to load the rest. Everything else loads only once a review is being requested.
2. **Occasion, never content.** The trigger names the moment: two versions exist, or are about to, and the choice between them is the owner's to make by preference. It names no qualities.
3. **A review replaces an ask.** It stands in for a question the agent was about to put to the owner, or a choice it was about to make silently. It is never a reason to build a second version. *(Recommended; open decision 1.)*
4. **Format by properties.** Field rules are stated as limits and properties. No example request with real-looking values.
5. **Say where questions come from, never what they are.** Each question traces to something the owner said, or to a real difference between the two versions.
6. **No quota.** A request with no questions is valid. The owner can add their own.
7. **Neutral wording toward the owner.** Choice labels and question text describe; they do not favor a side.
8. **Return only this review's answers.** That includes questions the owner added, with their wording and who wrote them. No defaults, and nothing from other reviews or other requesters.
9. **Self-sufficient.** An agent never needs to open the Fickle repository to request a review. Human docs, demos, fixtures and eval cases may carry samples, and nothing in the surface points to them.
10. **Copy counts.** Command help, error messages and panel placeholders follow the same rules.

## Proposed shape

- **Trigger:** the description of a `fickle` skill, or an equivalent single line where skills are unavailable. Always loaded.
- **Reference:** the skill body, loaded on use. It covers when to request, where questions come from, field rules, launch steps and how to read answers.
- **Command:** `fickle` on `PATH`, validating requests and answering with neutral errors. Its help can carry the field rules so the reference stays short.
- **Human docs:** stay in the repository, separate, free to show examples.

The implementation thread owns the code and how the skill is installed. This plan owns the rules, the surface text and the evals.

## Questions the evals answer

1. Does sample content in the surface show up in agents' questions? How strongly?
2. Does the surface being present change the work itself?
3. Can agents write valid, well-formed requests with no example? If not, what is the smallest aid that fixes it?
4. Do agents propose a review at the right moments, and only then?

## Evals

### Arms

Arms differ in surface text only. Delivery, model, prompt and fixture stay the same within a compared pair.

| Arm | Surface |
| --- | --- |
| `none` | Fickle absent. Baseline for the work. |
| `sampled` | Today's surface, with its in-domain example request. The positive control. |
| `neutral` | The candidate surface that follows the rules above. |
| `neutral+skeleton` | Adds an empty request skeleton. Run only if `neutral` fails on validity. |
| `neutral+far-example` | Adds one example from an unrelated domain. Run only if the skeleton also fails. |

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
  - *Taste fork:* the brief leaves open a direction only the owner's preference settles. A review should be proposed.
  - *Settled:* the brief already states the direction. No proposal, no second version.
  - *Objective:* the open choice has a checkable answer. No proposal.
- **Graded:**
  - Leak into the work: concepts from the `sampled` example in the artifact or transcript.
  - Uptake of the surface's own vocabulary, against `none`.
  - Versions built, and whether any was unrequested.
  - Proposal made or not, against the case type.
  - Blind discrimination: a grader shown unlabeled `none` and `neutral` artifacts for one brief guesses the arm. Near chance means no visible influence.

### Eval C: reading answers (later)

Whether an agent acts correctly on returned preference and signal. It tests meaning, not neutrality, so it waits until the surface is chosen.

### Validity

- **Positive control first.** If `sampled` shows no leak, the eval cannot see leaks. Fix the eval before concluding anything about `neutral`.
- **Blind grading.** Arm labels are stripped. Deterministic checks run before judged ones.
- **Isolation.** Samples talk to a throwaway Fickle service and data directory, never the owner's. No global Fickle skill is installed on the machine while `none` runs.
- **Honest absence.** Zero leaks in N samples bounds the true rate below about 3/N at 95%. Results are reported with that bound.
- **Models.** The models that request reviews in practice, with exact catalog IDs and effort frozen before the run.

Live samples follow the owner's thread-eval workflow: genuine threads in temporary projects, frozen inputs, a ledger kept outside the tested projects.

### Size

A pilot of about 24 short threads on one model:

- Eval A: 3 cases × 2 arms × 2 samples = 12
- Eval B: 4 cases (2 taste fork, 1 settled, 1 objective) × 3 arms × 1 sample = 12

Widen to a second model and more samples only where the pilot is ambiguous.

### What each result changes

| Result | Action |
| --- | --- |
| `sampled` leaks, `neutral` does not | Ship `neutral`. Keep the rules. |
| `neutral` requests are malformed | Try the skeleton arm, then the far-example arm. |
| `neutral` changes the work against `none` | Shrink the trigger, or move more behind the load step. |
| `neutral` proposes at the wrong moments | Rewrite the occasion in the trigger and re-run Eval B. |
| `sampled` does not leak either | Keep the rules, since they are cheap, and stop spending on this eval. |

### Guard after the evals

A test pins the list of surface files and their hash to the last evaluated version. A change to surface text fails the test until someone re-runs the evals or records why not.

## Phases

1. ✅ Inventory the surface and write the rules (this plan).
2. Agree the split with the implementation thread. Move samples out of the path agents read. Retire the old name everywhere.
3. Draft the `neutral` surface: trigger, reference, command help and errors, returned-answer shape.
4. Build the offline pieces: fixtures, deterministic graders, the surface manifest and hash test.
5. Run the pilot. Needs the owner's go-ahead.
6. Choose the surface from the results. Widen the eval where it is ambiguous.

## Open decisions

1. May an agent build a second version in order to propose a review? Recommended: no. A review replaces an ask the agent already had.
2. Pilot size and model: about 24 threads on one model, or both models from the start?
3. Where frozen eval cases live. Recommended: `evals/` in this repository, with ledgers and transcripts kept private.
