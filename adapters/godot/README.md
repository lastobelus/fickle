# Fickle preview adapter for Godot 4

Copy [`fickle_preview.gd`](fickle_preview.gd) into your project and add it as an Autoload named `Fickle`. Alternatively, instantiate the script and add the node to a persistent scene. Use one instance per preview process. It tracks the root game window, so launch the preview in a standalone native window.

After changing what the player sees, report those choices to the adapter. You can set the initial choices before adding the node to the tree when you instantiate it yourself.

```gdscript
Fickle.set_visible_choices(["A"])       # A only
Fickle.set_visible_choices(["B"])       # B only
Fickle.set_visible_choices(["A", "B"])  # Side by side in the same window
Fickle.set_visible_choices([])          # Game is showing neither choice
```

Start Fickle and create a review using the [preview launch contract](../../docs/preview-protocol.md#request-and-launch). Give the Godot process these launch environment variables.

| Variable | Value |
| --- | --- |
| `FICKLE_URL` | The service URL on the Mac running Godot. Defaults to `http://127.0.0.1:49363`. |
| `FICKLE_REVIEW_ID` | The `reviewId` returned when you created the review. |
| `FICKLE_PREVIEW_TOKEN` | The returned `previewToken`. Keep it in the launch environment. |
| `FICKLE_PREVIEW_ID` | A stable name for this preview. Use a different name for each simultaneously running process in the same review. |

The adapter sends presence and choice changes and a one-second heartbeat. It reports an empty choice list when Godot says the window is hidden, minimized, or unable to draw. Each new focus request attempts to restore a minimized window and raise the preview once. The next report uses the observed native focus. The mouse-transparent dim overlay leaves game time and input alone. On exit, the service drops the session when its heartbeat expires.

If the game only renders on demand while paused, connect `dimmed_changed(dimmed: bool)` to its redraw function. The signal fires after the overlay changes, including when a lost connection clears it.

## Try the demo

With the launch environment set, run `godot --path adapters/godot` from the repository root. Use **A**, **B**, and **A + B** to change the rendered choice in the running demo. The moving circles show that the game continues updating under the dim overlay.

For a native check, start two demos bound to different reviews and open the side panel. Keep the two game windows visible while switching focus. Verify the panel reports the demo’s choices and the other preview dims when you select a review. Minimize or hide the preview, then use the panel’s action to bring it forward and confirm the observed focus and choices in the panel.

From the repository root, `python3 adapters/godot/tests/check.py` runs an isolated headless import, parser check, demo startup, and a loopback protocol test. Set `GODOT` to the engine executable if it is named differently. The loopback substitutes native focus and visibility, so the graphical check above exercises the desktop behavior separately.
