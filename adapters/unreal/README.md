# Fickle Preview for Unreal Engine 5

`FicklePreview` is a Mac runtime plugin for the [Fickle preview protocol](../../docs/preview-protocol.md#preview-calls). It uses the standalone game's viewport and native macOS window. It supports a packaged game and a separate game process launched with the editor executable's `-game` flag.

## Install

Copy [`FicklePreview/`](FicklePreview/) into the Unreal project's `Plugins/` directory. Enable the plugin in the project's `.uproject` and rebuild the editor or package the game for Mac.

```json
{ "Name": "FicklePreview", "Enabled": true, "PlatformAllowList": ["Mac"] }
```

The adapter stays idle until the standalone game process receives the four Fickle launch variables. An editor session and its in-process Play In Editor windows do not register.

## Report what the game is showing

In Blueprint, get the **Fickle Preview Subsystem** from the game instance and call **Set Visible Choices** with an array of strings after the game applies a presentation. In C++, add `"FicklePreview"` to the calling module's dependencies and include `FicklePreviewSubsystem.h`. For a project built on several platforms, gate the dependency and the C++ integration on Mac.

```cpp
#include "Engine/GameInstance.h"
#include "FicklePreviewSubsystem.h"

// Call on the game thread after applying the new presentation.
if (UFicklePreviewSubsystem* Preview = GameInstance->GetSubsystem<UFicklePreviewSubsystem>())
{
    Preview->SetVisibleChoices({TEXT("A"), TEXT("B")});
}
```

Pass `{TEXT("A")}` for A, `{TEXT("B")}` for B, both for a side-by-side preview, or `{}` when neither treatment is showing. The labels are case-sensitive. The plugin starts with neither label and retains the game's last selection when its window is hidden or minimized. Reports contain an empty list during that time and restore the selected labels when the window returns.

## Launch

Start Fickle and create the review as described in the [launch protocol](../../docs/preview-protocol.md#request-and-launch). Set these variables in the environment of the game process.

| Variable | Value |
| --- | --- |
| `FICKLE_URL` | Local service URL, normally `http://127.0.0.1:49363` |
| `FICKLE_REVIEW_ID` | `reviewId` returned by review creation |
| `FICKLE_PREVIEW_TOKEN` | `previewToken` returned by review creation |
| `FICKLE_PREVIEW_ID` | Stable ID for this preview, for example `lighting-window` |

Keep the preview token in the launch environment and use a distinct preview ID for each simultaneous process. Keep raw HTTP tracing disabled during reviews because Unreal can log credentials at that level. From the configured environment, run the packaged bundle's executable directly, or launch the development project as a separate game.

```sh
/path/to/Game.app/Contents/MacOS/Game -windowed
"$UE_ROOT/Engine/Binaries/Mac/UnrealEditor" /path/to/Game.uproject -game -windowed
```

## Window behavior

A preview is foreground only while the visible game window is the key window of the active app. A covered window can still report which choices it is showing. The adapter draws the dim overlay in the game viewport with Slate hit testing disabled. It keeps the game running and leaves keyboard and pointer input available.

A panel focus request makes one attempt to show and activate the game window. Subsequent presentation reports use AppKit's observed foreground state, including when macOS declines activation. The adapter sends a heartbeat every second, polls for state about every 200 ms, and registers a new session if the service rejects an expired one. On exit the service expires the session after missed heartbeats.

## Build the plugin by itself

Use an installed Mac UE5 toolchain. Choose an output directory outside the plugin source.

```sh
"$UE_ROOT/Engine/Build/BatchFiles/RunUAT.sh" BuildPlugin \
  -Plugin="$PWD/adapters/unreal/FicklePreview/FicklePreview.uplugin" \
  -Package=/path/to/output/FicklePreview -TargetPlatforms=Mac
```
