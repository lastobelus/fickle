# bnb

Compare two creative directions on one screen while you play the preview on another. Rate each quality from 1 to 7, bring your most important sliders to the top, and leave notes about what you would keep from either version.

## Standalone mockup

Open [bnb.html](bnb.html) in the LastCode side panel or a browser. Everything for the demo is in that file.

1. In **Signal House**, switch between **A**, **B**, and **A + B**. The labels stay fixed, and the visible choices are shown above the sliders.
2. Bring **Glasshouse** forward in the **Preview simulator**. Both review tabs update and the Signal House form pauses. Choose **Answer for Glasshouse**, or bring Signal House back to the front. Focusing a review dims the unrelated simulated preview.
3. Rate a slider, open a pair of reference stills, move a slider with the arrows or its drag handle, and insert one using the position menu. Add a note, then reload and switch reviews to check your drafts.

All artwork and preview state are simulated. Preferences record observations. The mockup saves drafts separately for each comparison in the current browser's local storage. Use the same address and browser profile to reopen a draft. For a LastCode handoff, serve the file on an environment port and open that port in the Browser panel.

## Local bridge proposal

[The bridge proposal](docs/local-bridge.md) describes how Godot and Unreal previews would register, share focus and visible choices, and keep private answers available after a preview or checkout closes.
