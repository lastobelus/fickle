# Fickle preview launch contract

Run Fickle on the Mac that runs the preview. The first implementation targets a single local service, by default at `http://127.0.0.1:49363`. If the preview launches from another worktree or thread, pass the same service URL and review credentials explicitly.

## Request and launch

1. Start the service with `fickle serve`. Submit a version 1 request with `fickle review create request.json` using the [request reference](requesting-reviews.md). For a shot supplied as a local file, put its request-relative path in `dimensions[].stills.A` or `.B`. The CLI reads it and the service stores a private copy.
2. The create command returns `reviewId`, `previewToken`, and `panelUrl`. Launch the game with `FICKLE_URL`, `FICKLE_REVIEW_ID`, `FICKLE_PREVIEW_TOKEN`, and a stable `FICKLE_PREVIEW_ID` for that preview process. Keep the token in the launch environment, outside game assets and logs.
3. Open the returned panel link in the LastCode environment Browser on the same Mac. It is a private, one-use ticket that expires after five minutes. In a receiving thread, Browser → environment port `49363` reaches the same service. Give it the review ID and issue a new ticket with `fickle panel link REVIEW_ID`. Preserve the path, query and fragment in the link. A review from another Mac uses that Mac's environment connection. Share launch tokens only with the thread that actually launches the preview.

## Preview calls

All bodies are UTF-8 JSON. Each preview process uses the same calls, and the review can have several processes.

| Call | Auth | Body or response fields |
| --- | --- | --- |
| `POST /v1/previews` | Preview token | Send `{"reviewId":"…","previewId":"<previewId>","pid":1234}`. Returns `sessionId`, `sessionToken`. Register again after process restart. |
| `PUT /v1/previews/{sessionId}/presentation` | Session token | Send `{"seq":1,"foreground":true,"visible":["A"]}`. Increase `seq`, send changes promptly, and send a heartbeat every second. |
| `GET /v1/previews/{sessionId}/state` | Session token | Poll around every 200 ms. Returns `revision`, `dimmed`, and `focusRequestId` (string or null). |
| `DELETE /v1/previews/{sessionId}` | Session token | Optional clean detach on exit. The service expires missed heartbeats. |

Send credentials in `Authorization: Bearer <token>`. Report the actual native foreground state and currently visible choices. A choice toggle sends `["A"]` or `["B"]`; side by side sends `["A","B"]`. Send `[]` for a hidden or minimized preview. The service combines visible choices from the active review's simultaneous preview processes. When the user types in the side panel, the most recently foregrounded live review stays the editing target while its preview remains visible.

Apply `dimmed` with a visual overlay that keeps the preview running. On a new non-null `focusRequestId`, try to raise the native preview window once and report its actual foreground state. An explicit bring-forward action also has the Mac service ask AppKit to activate the registered process. The panel waits for confirmation from the adapter before accepting answers. Preferences and refinement signals are stored independently and never sent to the game.

Retrieve private answers with `fickle answers show REVIEW_ID --json`. The launched process and originating worktree can be gone when it is called.
