# Request

A request is one JSON object in a file.

| Field | Rule |
| --- | --- |
| `version` | `1`. |
| `requestKey` | A name you choose for this comparison. Creating again with the same key returns the same review. A changed comparison takes a new key. |
| `requester.environmentId`, `requester.threadId` | Your own environment and thread IDs. |
| `title` | Names the thing being compared. |
| `choices.A.label`, `choices.B.label` | Names each version by what it is. |
| `dimensions` | The questions, most important to the owner first. May be empty. |
| `dimensions[].id` | A short identifier, unique in the request. |
| `dimensions[].label` | Names one quality and carries the whole question. 80 characters at most. |
| `dimensions[].description` | Optional; leave it out when the label stands alone. When the owner needs help finding that quality, it says only where to look or how to try it. 500 characters at most. |
| `dimensions[].stills.A`, `.B` | Optional. An image of that choice showing what the question is about: a path relative to the request file, PNG, JPEG or WebP, 4 MiB at most. |

Choice labels and questions are fixed once the review is created.

## Wording

The owner answers each question on a scale from 1 (A) through 4 (even) to 7 (B).

- A label names a quality either version could have more of.
- Name the quality in neutral words, the way a scale's axis is named rather than its ends. Praise for one end, or a fault the owner tied to one version, tells them which way to answer. Restate the owner's own phrasing the same way.
- Write labels and descriptions so they would read the same whichever version the owner ends up preferring.
- One quality per question.
