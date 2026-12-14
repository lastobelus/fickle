# Request a Fickle review

A requesting thread can propose a review once it has two choices to show the owner. Use the owner's stated criteria or a difference that is actually present between the choices. A review can start without questions.

Submit the request with `fickle review create REQUEST.json`. The file is a JSON object with these fields.

| Field | Value |
| --- | --- |
| `version` | The integer 1. |
| `requestKey` | A stable request identifier. Reuse it for retries. Use a fresh key when the comparison changes. |
| `requester.environmentId`, `requester.threadId` | The identifiers of the requesting thread. |
| `title` | The title of this comparison. |
| `choices.A.label`, `choices.B.label` | Short names identifying the two presented choices. |
| `dimensions` | An optional array of questions, in initial order. |
| `dimensions[].id` | A stable identifier unique within the request. |
| `dimensions[].label` | The question's label, up to 80 characters. |
| `dimensions[].description` | Optional context, up to 500 characters. |
| `dimensions[].stills.A`, `dimensions[].stills.B` | Optional paths to private static images of the choices for that dimension. Paths are relative to the request file. |

The command returns the review ID, a panel link and a preview registration token. [Connect the preview](preview-protocol.md#preview-calls) when it launches. Use `fickle adapters` to find the installed engine adapters and their guides. Protect the registration token and panel link.

Find reviews for the requesting thread with `fickle review list --environment-id ENV --thread-id THREAD`. Retrieve one review with `fickle answers show REVIEW_ID --json`. It returns the question order, wording, authorship, notes and the two independent answers. The owner can add questions during the review.
