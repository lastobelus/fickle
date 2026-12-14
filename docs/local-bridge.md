# Local bridge proposal

A requester supplies a comparison, launches one or more preview surfaces, and opens the matching review in the side panel. Godot and Unreal use the same local protocol. The browser mockup exercises the review UI with two simulated previews and saves sample answers in local storage. A local bridge would own registration, focus, private media, and durable answers.

## Create and bind a comparison

The requester gives a local bnb command a versioned JSON request. bnb returns a stable `reviewId`, a link to that review, and a short-lived registration token to pass to the launched preview. The bridge returns the existing review on a retry with the same requester and request key. Choice labels and dimension definitions are fixed for that review. A materially changed comparison gets a fresh key.

```json
{
  "version": 1,
  "requestKey": "beacon-lighting-v1",
  "requester": { "environmentId": "env-example", "threadId": "thread-example" },
  "title": "Signal House",
  "choices": {
    "A": { "label": "Fog lantern" },
    "B": { "label": "Clear signal" }
  },
  "dimensions": [
    {
      "id": "readability",
      "label": "Easy to spot",
      "description": "Which light is easier to pick out from shore?",
      "stills": { "A": "media_example_a", "B": "media_example_b" }
    },
    {
      "id": "place",
      "label": "Sense of place",
      "description": "Which scene makes you want to explore it more?"
    }
  ]
}
```

A dimension label accepts up to 80 characters and a description up to 500. `stills` optionally maps either choice to a private image uploaded to the bridge at intake. The bridge copies the images into its own storage before accepting the request, so they remain available after the source worktree disappears. The panel receives an authorized image URL scoped to its review.

A preview launches with the review ID and token. It registers its windows or other review surfaces, receives a `sessionId`, and tags each surface with its stable ID and one or both choice IDs. One surface can toggle A and B or show both. Two coordinated surfaces in the same session can also present A and B concurrently. A restarted preview gets a new session ID for the same comparison. A session treats the token as a credential and keeps it out of logs and repository files.

## Share focus and visibility

| Event | Flow |
| --- | --- |
| `register` | Preview → bridge. Binds the launched session and its surfaces to the review ID. |
| `presentation.changed` | Adapter → bridge. Reports session ID, increasing sequence, the foreground surface (or none), and the currently visible choice IDs. |
| `focus.requested` | Panel → bridge. Names the review and current session it wants to bring forward. The bridge asks that session to activate and other registered previews to show a dimming overlay. |
| `state.changed` | Bridge → all open panels and registered previews. Carries the current foreground review, session, visible choice IDs, and overlay target, with an increasing state revision. |

The bridge marks a request pending until the adapter or desktop observer reports actual foreground. Confirming a focus request never implies that both choices are visible. The adapter reports visibility as `["A"]`, `["B"]`, `["A","B"]`, or `[]` and updates it when the presentation changes. On a preview switch that happens outside the panel, the bridge broadcasts the new foreground and clears the old overlay target so the newly activated preview can be used. If a session closes, loses its heartbeat, or falls behind a newer session, its focus can no longer authorize editing. The review remains readable. Windows outside registered preview sessions stay under the desktop's normal focus behavior.

Both engines need the same three adapter operations. They report which choices are visible, acknowledge when their preview gains or loses foreground, and show or hide an overlay. A shared desktop observer can confirm native window focus where the platform requires it. Each engine needs its own adapter and native focus verification. A local browser connection receives the resulting snapshots and uses them to pause editing if the foreground session and review differ. Engine live controls are a separate future operation.

## Save and retrieve answers

The bridge owns a per-user SQLite database and private media directory, for example `~/Library/Application Support/bnb/` on macOS or `${XDG_DATA_HOME:-$HOME/.local/share}/bnb/` on Linux. These directories are outside repositories and browser profiles. Use a per-user local socket for the CLI and engine adapters. The side panel can use a loopback HTTP endpoint with review-scoped authorization and origin validation.

On each edit, the panel sends an update with the explicit review ID, the presentation state revision it was answering against, and the answer revision. The bridge checks the current binding and writes the dimension answer, ordered dimension IDs, added dimensions, or notes in a transaction. If revisions diverge, the panel keeps the unsaved edit visible and fetches current state before another write. The engine receives focus and visibility traffic. Evaluation updates go to storage.

Each dimension answer carries two independent fields. `preference` is 1–7 or unset, from A through even to B. `signal` is an integer from −2 to +2, from hard to distinguish and worth refining to settled. A missing signal reads as 0, which gives no guidance on further work. Preserve both raw fields when saving, retrieving, or exporting answers. Preference gives direction across the whole signal scale.

| Preference | Signal | What the reviewer is communicating |
| --- | --- | --- |
| 1 | −2 | Favor A when refining this quality. I can barely distinguish the treatments on this dimension. |
| 1 | +2 | Favor A. This quality feels finished. |
| 7 | −2 / +2 | The same refinement guidance, with B as the direction. |
| 4 | −2 | Even because the treatments are hard to tell apart. |
| 4 | +2 | Even because both treatments work for me. |

The initial command, the review link, and lookups by requester environment and thread ID all resolve the same review ID. A requester can retrieve answers with a proposed `bnb answers show REVIEW_ID --json`. The owner can browse reviews even when the original thread and preview are gone. A private export or a backup of the bnb data directory covers migration to another machine. Public commits contain demo fixtures only.
