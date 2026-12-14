# Local bridge

A requester supplies a comparison, launches one or more preview processes, and opens the matching review in the side panel. Godot and Unreal use the same local protocol. The browser mockup exercises the review UI with two simulated previews and saves sample answers in local storage. Fickle owns registration, focus, private media, and durable answers in the live panel. See the [launch contract](preview-protocol.md) for exact CLI commands and the preview API.

## Create and bind a comparison

The requester gives Fickle a versioned JSON request. The command returns a stable `reviewId`, a link to that review, and a short-lived registration token to pass to the launched preview. The bridge returns the existing review on a retry with the same requester and request key. Choice labels and dimension definitions are fixed for that review. A materially changed comparison gets a fresh key.

The request format and its limits are defined in the [request reference](requesting-reviews.md).

A dimension label accepts up to 80 characters and a description up to 500. `stills` optionally maps either choice to a private image uploaded to the bridge at intake. The bridge copies the images into its own storage before accepting the request, so they remain available after the source worktree disappears. The panel receives an authorized image URL scoped to its review.

A preview launches with the review ID and token. It registers a stable process ID, receives a `sessionId`, and reports one or both choice IDs as the presentation changes. One surface can toggle A and B or show both. Two coordinated surfaces in the same session can also present A and B concurrently. A restarted preview gets a new session ID for the same comparison. A session treats the token as a credential and keeps it out of logs and repository files.

## Share focus and visibility

| Operation | Flow |
| --- | --- |
| `register` | Preview → bridge. Binds the launched session and its surfaces to the review ID. |
| Report presentation | Adapter → bridge. Reports session ID, increasing sequence, the foreground surface (or none), and the currently visible choice IDs. |
| Change panel focus | Panel → bridge. Names the review and current session it wants to bring forward. The bridge asks that session to activate and other registered previews to show a dimming overlay. |
| Read state | Each panel polls foreground review and visible choice IDs. Each adapter polls its own overlay state and focus request. Changes to overlay emphasis keep the active edit binding valid. |

The bridge marks a request pending until the adapter or desktop observer reports actual foreground. Confirming a focus request never implies that both choices are visible. The adapter reports visibility as `["A"]`, `["B"]`, `["A","B"]`, or `[]` and updates it when the presentation changes. On a preview switch that happens outside the panel, the bridge publishes the new foreground and clears the old overlay target so the newly activated preview can be used. If a session closes, loses its heartbeat, or falls behind a newer session, its focus can no longer authorize editing. The review remains readable. Windows outside registered preview sessions stay under the desktop's normal focus behavior.

Both engines need the same three adapter operations. They report which choices are visible, acknowledge when their preview gains or loses foreground, and show or hide an overlay. The adapters report the engine window’s actual focus and visibility. The panel pauses editing if the foreground preview and review differ. The most recently foregrounded registered review stays active while its preview remains visible and the owner types on the second screen. Engine live controls are a separate future operation.

The service tests cover target selection, the Mac activation request, and the edit lock until the adapter confirms foreground. The external AppKit activation still needs a two-window macOS check with real engine windows, in both directions.

## Save and retrieve answers

The bridge owns a per-user SQLite database and private media directory, for example `~/Library/Application Support/fickle/` on macOS or `${XDG_DATA_HOME:-$HOME/.local/share}/fickle/` on Linux. These directories are outside repositories and browser profiles. The CLI, side panel and adapters use loopback HTTP. Owner sessions and preview credentials grant different access, and the bridge checks the browser origin.

On each edit, the panel sends an update with the explicit review ID, the presentation state revision it was answering against, and the answer revision. A switch between panel tabs keeps an in-flight edit bound to the same foreground preview. A true preview switch pauses it until the matching preview returns. The bridge checks the current binding and writes the dimension answer, ordered dimension IDs, added dimensions, or notes in a transaction. If revisions diverge, the panel keeps the unsaved edit visible and fetches current state before another write. The engine receives focus and visibility traffic. Evaluation updates go to storage.

Each dimension answer carries two independent fields. `preference` is 1–7 or unset, from A through even to B. `signal` is an integer from −2 to +2, from hard to distinguish and worth refining to settled. A missing signal reads as 0, which gives no guidance on further work. Preserve both raw fields when saving, retrieving, or exporting answers. Preference gives direction across the whole signal scale.

| Preference | Signal | What the reviewer is communicating |
| --- | --- | --- |
| 1 | −2 | Favor A when refining this quality. I can barely distinguish the treatments on this dimension. |
| 1 | +2 | Favor A. This quality feels finished. |
| 7 | −2 / +2 | The same refinement guidance, with B as the direction. |
| 4 | −2 | Even because the treatments are hard to tell apart. |
| 4 | +2 | Even because both treatments work for me. |

The initial command, the review link, and lookups by requester environment and thread ID all resolve the same review ID. A requester can retrieve answers with `fickle answers show REVIEW_ID --json`. The owner can browse reviews even when the original thread and preview are gone. A private export or a backup of the Fickle data directory covers migration to another machine. Public commits contain demo fixtures only.
