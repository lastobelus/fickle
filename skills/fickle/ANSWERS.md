# Answers

Each question carries two independent answers. Act on both.

| Field | Values | Meaning |
| --- | --- | --- |
| `preference` | 1 to 7, or unset | Direction. 1 favors A, 4 is even, 7 favors B. Unset gives no direction. |
| `signal` | −2 to +2 | Whether this quality needs more work. Negative: keep refining it. Positive: it is settled. 0: no guidance either way. |

Preference gives direction at every signal, and signal applies at every preference, including an unset one.

| Preference | Signal | Read it as |
| --- | --- | --- |
| Toward A or B | Negative | Keep working on this quality, and lean toward the favored version as you do. |
| Toward A or B | Positive | The favored version has this quality right. Leave it. |
| 4 | Negative | The two are hard to tell apart on this quality. |
| 4 | Positive | Both work. |

- **Order** is the owner's priority, most important first.
- **Questions the owner wrote** have `author` set to `owner`. Each one names something the owner cares about that the request left out.
- **Notes** are the owner's own words. Where notes and a rating disagree, ask.
