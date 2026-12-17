---
name: fickle
description: Use before you pick between two versions the owner named and left open ("either… or…", "can't decide", "not sure which"), before you ask them to pick between two, and when the owner says "fickle". Sets both versions in front of the owner to weigh, so a choice of taste stays theirs.
---

# Fickle

A Fickle **review** shows the owner two versions, A and B, and records where they land between the two on each question, plus notes. It settles a **fork of taste**: a choice between two versions that only the owner's preference settles. The owner being undecided between two versions is a fork of taste, and so is a point where you would ask them to choose.

## Steps

1. **Confirm the fork.** One of three things holds: the owner asked for a review; the owner is undecided between two versions, in their request or their notes; or you are about to ask the owner to choose between two versions. In the last two, no check could settle the choice. In all three, the work runs in a preview Fickle can bind (a Godot or Unreal game today). At a fork the choice stays the owner's, and what they have said about it feeds the questions in step 3. A choice the owner left to you, or already made, stays settled. A choice a check can settle, or work Fickle cannot bind, carries on without a review.

2. **Have both versions built.** A review compares two built versions, both selectable in the running game. When the owner asked for the review, build whichever is missing. When the owner asked for one version to try against what exists, build it. Any other missing version turns your next message into an offer: name the two versions and what differs between them, offer to build what is missing and set up a review, and wait. Any lean of your own stays unsaid until the owner has answered the review. Build once the owner accepts. If they pick a version instead, carry on with it. Done when both versions run.

3. **Collect the questions.** List what the owner has said they care about in this work, and each difference between A and B you can point to. Each quality in an entry that the owner could judge by comparing the two becomes its own question: where a player could prefer A on one quality and B on another, those are separate questions, even when the owner named them in one phrase. Done when every question traces to an owner statement or a difference you can point to, and its label alone asks for one judgment. A request with no questions is complete; the owner adds their own in the panel.

4. **Create the review.** Write the request by [REQUEST.md](REQUEST.md) and run `fickle review create <request.json>`. Done when it returns a `reviewId`.

5. **Bind the preview** by [PREVIEW.md](PREVIEW.md). The panel accepts answers only while a bound preview is in the foreground. Done when the running preview reports the choices it is showing. When the game cannot run now (the owner is away, or asked for no game window), the review waits for them: done when one command launches the bound preview and prints a fresh panel link.

6. **Hand over.** Open the returned `panelUrl` for the owner on the machine running the preview, or give them the command from step 5. The link works once and expires after five minutes; `fickle panel link <reviewId>` issues another. Tell the owner the review is ready, in the place where the pick-one question would have gone, with your own lean still unsaid. Continue with work that does not depend on the answer.

7. **Read the answers** once the owner says they have answered. Run `fickle answers show <reviewId> --json` and read it by [ANSWERS.md](ANSWERS.md). Done when every preference, every nonzero signal and the notes are reflected in what you do next.
