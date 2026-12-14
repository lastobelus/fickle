# Preview

A bound preview tells Fickle which choices it is showing, so the owner's answers attach to the right review.

1. Add the engine adapter to the game. `fickle adapters` prints where the Godot node and the Unreal plugin are installed, each with its integration guide.
2. Launch the game with these variables from the create result:

   | Variable | Value |
   | --- | --- |
   | `FICKLE_URL` | The service address. |
   | `FICKLE_REVIEW_ID` | `reviewId`. |
   | `FICKLE_PREVIEW_TOKEN` | `previewToken`. Keep it in the launch environment, out of game assets and logs. |
   | `FICKLE_PREVIEW_ID` | A name you choose for this preview process, stable across its restarts. |

3. Report visible choices from the game whenever what is on screen changes: `A`, `B`, both, or none.
