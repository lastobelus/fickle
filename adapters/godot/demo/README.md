# Godot adapter demo

With the launch environment set, run `godot --path adapters/godot` from the repository root. Use **A**, **B**, and **A + B** to change the rendered choice in the running demo. The moving circles show that the game continues updating under the dim overlay.

For a native check, start two demos bound to different reviews and open the side panel. Keep the two game windows visible while switching focus. Verify the panel reports the demo’s choices and the other preview dims when you select a review. Minimize or hide the preview, then use the panel’s action to bring it forward and confirm the observed focus and choices in the panel.

From the repository root, `python3 adapters/godot/tests/check.py` runs an isolated headless import, parser check, demo startup, and a loopback protocol test. Set `GODOT` to the engine executable if it is named differently. The loopback substitutes native focus and visibility, so the graphical check above exercises the desktop behavior separately.
