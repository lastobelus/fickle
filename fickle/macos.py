"""Request native preview activation outside the engine's own app process."""

import subprocess
import sys


ACTIVATE = """
ObjC.import("AppKit");
function run(args) {
    const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier(Number(args[0]));
    if (app.isNil()) return "missing";
    if (app.hidden) app.unhide();
    return app.activateWithOptions(0) ? "requested" : "refused";
}
"""


def activate_preview(pid):
    if sys.platform != "darwin":
        return False
    try:
        result = subprocess.run(
            ["/usr/bin/osascript", "-l", "JavaScript", "-e", ACTIVATE, str(pid)],
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and result.stdout.strip() == "requested"
