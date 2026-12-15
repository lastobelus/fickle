---
name: fickle
description: Puts two versions in front of the owner to weigh between, in place of a pick-one question. Use at a fork of taste, where you are about to ask the owner to choose between two versions, or when the owner says "fickle".
---

# Fickle

A Fickle **review** shows the owner two versions, A and B, and records where they land between the two on each question, plus notes. It stands in for a pick-one question at a **fork of taste**: a point where you would ask the owner to choose between two versions and only their preference settles it.

## Steps

1. **Confirm the fork.** One of two things holds: the owner asked for a review, or you are about to ask the owner to choose between two versions and no check could settle the choice. Either way, the work runs in a preview Fickle can bind (a Godot or Unreal game today). A choice you would have made without asking stays yours. A choice a check can settle, or work Fickle cannot bind, carries on without a review.

2. **Have both versions built.** A review compares two built versions. When the owner asked for the review, build whichever is missing. When the fork is yours and a version is missing, the pick-one question becomes an offer: describe the two versions without a preference, offer to build what is missing and set up a review, and wait. Build once the owner accepts. If they pick a version instead, carry on with it. Done when both versions run.

3. **Collect the questions.** List what the owner has said they care about in this work, and each difference between A and B you can point to. Each entry the owner could answer by comparing the two becomes one question. Done when every question traces to an owner statement or a difference you can point to. A request with no questions is complete; the owner adds their own in the panel.

4. **Create the review.** Write the request by [REQUEST.md](REQUEST.md) and run `fickle review create <request.json>`. Done when it returns a `reviewId`.

5. **Bind the preview** by [PREVIEW.md](PREVIEW.md). The panel accepts answers only while a bound preview is in the foreground. Done when the running preview reports the choices it is showing.

6. **Hand over.** Open the returned `panelUrl` for the owner on the machine running the preview. The link works once and expires after five minutes; `fickle panel link <reviewId>` issues another. Tell the owner the review is ready, in the place where the pick-one question would have gone, and keep your own preference to yourself until they have answered. Continue with work that does not depend on the answer.

7. **Read the answers** once the owner says they have answered. Run `fickle answers show <reviewId> --json` and read it by [ANSWERS.md](ANSWERS.md). Done when every preference, every nonzero signal and the notes are reflected in what you do next.
