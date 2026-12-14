---
name: fickle
description: Puts two versions in front of the owner to weigh between, in place of a pick-one question. Use at a fork of taste, where two versions exist and you are about to ask the owner to choose or choose for them, or when the owner says "fickle".
---

# Fickle

A Fickle **review** shows the owner two versions, A and B, and records where they land between the two on each question, plus notes. It stands in for a pick-one question at a **fork of taste**: a point where two versions exist and only the owner's preference settles the way forward.

## Steps

1. **Confirm the fork.** Both versions exist already, each runs in a preview Fickle can bind (a Godot or Unreal game today), and no check could settle the choice. A fork you already face qualifies. With one version, a preview Fickle cannot bind, or a choice a check can settle, carry on without a review.

2. **Collect the questions.** List what the owner has said they care about in this work, and each difference between A and B you can point to. Each entry the owner could answer by comparing the two becomes one question. Done when every question traces to an owner statement or a difference you can point to. A request with no questions is complete; the owner adds their own in the panel.

3. **Create the review.** Write the request by [REQUEST.md](REQUEST.md) and run `fickle review create <request.json>`. Done when it returns a `reviewId`.

4. **Bind the preview** by [PREVIEW.md](PREVIEW.md). The panel accepts answers only while a bound preview is in the foreground. Done when the running preview reports the choices it is showing.

5. **Hand over.** Open the returned `panelUrl` for the owner on the machine running the preview. The link works once and expires after five minutes; `fickle panel link <reviewId>` issues another. Tell the owner the review is ready, in the place where the pick-one question would have gone, and continue with work that does not depend on the answer.

6. **Read the answers** once the owner says they have answered. Run `fickle answers show <reviewId> --json` and read it by [ANSWERS.md](ANSWERS.md). Done when every answered question and the notes are reflected in what you do next.
