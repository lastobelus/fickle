"""Exercise Godot HTTP and scene behavior against a synthetic localhost service."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
from time import monotonic
import traceback


class Bridge(BaseHTTPRequestHandler):
    registrations = []
    presentations = []
    polls = []
    focus_polls = 0

    def send_json(self, status, payload=None):
        self.send_response(status)
        body = b"" if payload is None else json.dumps(payload).encode()
        if body:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def json_body(self):
        assert self.headers["Content-Type"] == "application/json"
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def do_POST(self):
        assert self.path == "/v1/previews"
        assert self.headers["Authorization"] == "Bearer fixture-preview-token"
        body = self.json_body()
        assert set(body) == {"reviewId", "previewId", "pid"}
        assert body["reviewId"] == "fixture-review" and body["previewId"] == "godot-test"
        assert type(body["pid"]) is int and body["pid"] > 0
        self.registrations.append(body)
        index = len(self.registrations)
        self.send_json(200, {"sessionId": f"session-{index}", "sessionToken": f"token-{index}"})

    def assert_session(self, endpoint):
        session = len(self.registrations)
        assert self.path == f"/v1/previews/session-{session}/{endpoint}"
        assert self.headers["Authorization"] == f"Bearer token-{session}"
        return session

    def do_PUT(self):
        session = self.assert_session("presentation")
        body = self.json_body()
        assert set(body) == {"seq", "foreground", "visible"}
        assert type(body["seq"]) is int and type(body["foreground"]) is bool
        self.presentations.append((session, monotonic(), body))
        self.send_json(204)

    def do_GET(self):
        session = self.assert_session("state")
        self.polls.append((session, monotonic()))
        reports = [body for s, _, body in self.presentations if s == session]
        revision, dimmed, request = 0, False, None
        if session == 1 and reports:
            type(self).focus_polls += 1
            revision = self.focus_polls
            if any(body["visible"] == [] for body in reports) and reports[-1]["visible"] == ["B"]:
                self.send_json(401, {})
                return
            if not reports[-1]["visible"]:
                dimmed = True
            elif revision <= 4:
                dimmed, request = True, "focus-1"
            elif revision == 6:
                request = "focus-1"
            elif revision >= 7 and any(body["visible"] == ["A", "B"] for body in reports):
                request = "focus-2"
        self.send_json(200, {"revision": revision, "dimmed": dimmed, "focusRequestId": request})

    def log_message(self, *_):
        pass


class FixtureServer(HTTPServer):
    errors = []

    def handle_error(self, _request, _address):
        self.errors.append(traceback.format_exc())


def check_requests():
    assert len(Bridge.registrations) == 2, Bridge.registrations
    assert len({registration["pid"] for registration in Bridge.registrations}) == 1
    first = [(timestamp, body) for session, timestamp, body in Bridge.presentations if session == 1]
    second = [body for session, _, body in Bridge.presentations if session == 2]
    assert [body["seq"] for _, body in first] == list(range(1, len(first) + 1))
    assert second[0] == {"seq": 1, "visible": ["B"], "foreground": False}, second

    observed = [(body["visible"], body["foreground"]) for _, body in first]
    changes = [pair for index, pair in enumerate(observed) if index == 0 or pair != observed[index - 1]]
    assert changes == [
        (["A"], False), (["B"], False), (["A", "B"], False), (["A", "B"], True),
        ([], False), (["B"], False),
    ], observed
    assert observed[:2] == [(["A"], False)] * 2, "A refused raise must still produce a report"
    assert first[1][0] - first[0][0] < 0.8, "The focus report must precede the heartbeat"
    focused_times = [timestamp for timestamp, body in first if body["foreground"]]
    assert len(focused_times) >= 2 and 0.9 < focused_times[1] - focused_times[0] < 1.2
    poll_times = [timestamp for session, timestamp in Bridge.polls if session == 1]
    assert len(poll_times) >= 8
    assert all(0.15 < end - start < 0.35 for start, end in zip(poll_times, poll_times[1:]))


def main():
    project = Path(__file__).resolve().parents[1]
    godot = os.environ.get("GODOT", "godot")
    with TemporaryDirectory() as scratch, FixtureServer(("127.0.0.1", 0), Bridge) as server:
        sandbox = Path(scratch)
        checkout = sandbox / "project"
        shutil.copytree(project, checkout, ignore=shutil.ignore_patterns(".godot", "__pycache__"))
        env = {key: value for key, value in os.environ.items() if not key.startswith("FICKLE_")}
        for variable in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
            folder = sandbox / variable.lower()
            folder.mkdir()
            env[variable] = str(folder)

        def run(args, expected=""):
            result = subprocess.run(
                [godot, "--headless", "--path", str(checkout), *args],
                env=env, capture_output=True, text=True, timeout=15,
            )
            output = result.stdout + result.stderr
            assert result.returncode == 0 and "ERROR:" not in output and expected in output, output

        run(["--import"])
        run(["--check-only", "--script", "res://fickle_preview.gd"])
        run(["--quit-after", "12"])
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            env.update(
                FICKLE_URL=f"http://127.0.0.1:{server.server_port}",
                FICKLE_REVIEW_ID="fixture-review",
                FICKLE_PREVIEW_ID="godot-test",
                FICKLE_PREVIEW_TOKEN="fixture-preview-token",
            )
            run(["--script", "res://tests/probe.gd"], "Fickle loopback probe passed")
        finally:
            server.shutdown()
            thread.join()
        assert not server.errors, "".join(server.errors)
        check_requests()
    print("Godot import, parser, demo startup and loopback checks passed")


if __name__ == "__main__":
    main()
