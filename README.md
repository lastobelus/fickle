# bnb

Compare two creative directions on one screen while you play the preview on another. Rate each quality from 1 to 7, bring your most important sliders to the top, and leave notes about what you would keep from either version.

## Standalone mockup

Open [bnb.html](bnb.html) in the LastCode side panel or a browser. Everything for the demo is in that file.

1. In **Signal House**, switch between **A**, **B**, and **A + B**. The labels stay fixed, and the visible choices are shown above the sliders.
2. Bring **Glasshouse** forward in the **Preview simulator**. Both review tabs update and the Signal House form pauses. Choose **Answer for Glasshouse**, or bring Signal House back to the front. Focusing a review dims the unrelated simulated preview.
3. Give an A/B rating and try the mini slider beside the question title. The A/B rating gives direction. The mini slider goes left for a difference that needs more work and right when that quality feels settled. At 4, the left end can mean the choices are hard to tell apart and the right end can mean you like both.
4. Drag a question by its six-dot grip to reorder it, holding near a panel edge to scroll. With the grip focused, use Up or Down. Insert a question with the position menu, then reload and switch reviews to check that both answers, question order, and notes were saved.

All artwork and preview state are simulated. Preferences record observations. The mockup saves drafts separately for each comparison in the current browser's local storage. Use the same address and browser profile to reopen a draft. For a LastCode handoff, serve the file on an environment port and open that port in the Browser panel.

## Local bridge proposal

[The bridge proposal](docs/local-bridge.md) describes how Godot and Unreal previews would register, share focus and visible choices, and keep private answers available after a preview or checkout closes.
