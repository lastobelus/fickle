import base64
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from urllib.parse import parse_qs, urlsplit

from fickle.service import HEARTBEAT_TIMEOUT, PANEL_TICKET_TIMEOUT, admin_token, make_server


PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jB9sAAAAASUVORK5CYII="
)


def comparison(key="sample", *, thread="thread", still=False):
    dimension = {"id": "contrast", "label": "Contrast", "description": "Compare the outlines."}
    if still:
        dimension["stills"] = {"A": {"mime": "image/png", "data": base64.b64encode(PNG).decode()}}
    return {
        "version": 1, "requestKey": key, "requester": {"environmentId": "test", "threadId": thread},
        "title": key, "choices": {"A": {"label": "Amber"}, "B": {"label": "Blue"}},
        "dimensions": [dimension],
    }


class ServiceTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.now = 100.0
        self.activations = []
        self.server, self.thread = self.start_server()
        self.admin = admin_token(self.directory)

    def start_server(self):
        server = make_server(self.directory, 0, clock=lambda: self.now, activate=self.activations.append)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        self.addCleanup(self.stop_server, server, thread)
        return server, thread

    @staticmethod
    def stop_server(server, thread):
        server.shutdown()
        thread.join()
        server.server_close()

    def call(self, method, path, token=None, body=None, *, headers=None, expected=200):
        outgoing = dict(headers or {})
        if token is not None:
            outgoing["Authorization"] = f"Bearer {token}"
        if body is not None:
            outgoing["Content-Type"] = "application/json"
            body = json.dumps(body).encode("utf-8")
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request(method, path, body, outgoing)
            response = connection.getresponse()
            data = response.read()
            mime = response.getheader("Content-Type") or ""
            if data and mime.startswith("application/json"):
                data = json.loads(data)
            self.assertEqual(response.status, expected, data)
            return data
        finally:
            connection.close()

    def create(self, request=None):
        return self.call("POST", "/v1/reviews", self.admin, request or comparison())

    def ticket(self, link):
        return {"ticket": parse_qs(urlsplit(link).fragment)["ticket"][0]}

    def pair(self, review):
        return self.call("POST", "/v1/panel/session", body=self.ticket(review["panelUrl"]))["token"]

    def register(self, review, preview_id="main", pid=42):
        return self.call("POST", "/v1/previews", review["previewToken"],
                         {"reviewId": review["reviewId"], "previewId": preview_id, "pid": pid})

    def report(self, preview, seq, foreground, visible, *, expected=204):
        return self.call("PUT", f'/v1/previews/{preview["sessionId"]}/presentation', preview["sessionToken"],
                         {"seq": seq, "foreground": foreground, "visible": visible}, expected=expected)

    def preview_state(self, preview, expected=200):
        return self.call("GET", f'/v1/previews/{preview["sessionId"]}/state', preview["sessionToken"],
                         expected=expected)

    def state(self, token=None):
        return self.call("GET", "/v1/state", token or self.admin)

    def test_owner_pairing_is_single_use_and_loopback_only(self):
        review = self.create()
        port = self.server.server_port
        review_id = review["reviewId"]
        self.assertEqual(urlsplit(review["panelUrl"]).query, f"reviewId={review_id}")
        self.assertNotIn(self.ticket(review["panelUrl"])["ticket"], urlsplit(review["panelUrl"]).query)
        self.call("POST", "/v1/panel/session", body=self.ticket(review["panelUrl"]),
                  headers={"Origin": f"http://elsewhere.invalid:{port}"}, expected=403)
        self.call("GET", "/v1/state", self.admin, headers={"Host": f"elsewhere.invalid:{port}"}, expected=403)
        panel = self.pair(review)
        self.call("POST", "/v1/panel/session", body=self.ticket(review["panelUrl"]), expected=401)
        for token in (None, review["previewToken"], self.register(review)["sessionToken"]):
            self.call("GET", "/v1/state", token, expected=401)
        self.call("POST", "/v1/reviews", panel, comparison("new"), expected=401)
        self.call("POST", "/v1/panel/ticket", panel, {"reviewId": review_id}, expected=401)
        state = self.call("GET", "/v1/state", panel,
                          headers={"Host": f"localhost:{port}", "Origin": f"http://localhost:{port}"})
        self.assertNotIn("requester", state["reviews"][0])
        self.assertEqual(self.state()["reviews"][0]["requester"], comparison()["requester"])

        second = self.call("POST", "/v1/panel/ticket", self.admin, {"reviewId": review_id})
        self.now += PANEL_TICKET_TIMEOUT
        self.call("POST", "/v1/panel/session", body=self.ticket(second["panelUrl"]), expected=401)

    def test_request_retries_stills_and_answers_survive_restart(self):
        first = self.create(comparison(still=True))
        retry = self.create(comparison())
        self.assertEqual(first["reviewId"], retry["reviewId"])
        self.assertEqual(first["previewToken"], retry["previewToken"])
        self.assertNotEqual(first["panelUrl"], retry["panelUrl"])
        other = self.create(comparison(thread="other"))
        self.assertNotEqual(first["reviewId"], other["reviewId"])
        panel = self.pair(first)
        review = self.state(panel)["reviews"][0]
        still = review["dimensions"][0]["stills"]["A"]
        self.assertEqual(self.call("GET", still, panel), PNG)
        self.call("GET", still, first["previewToken"], expected=401)
        self.call("GET", still.replace(first["reviewId"], other["reviewId"]), panel, expected=404)
        for path in [self.directory / "owner-token", self.directory / "reviews.sqlite3",
                     *list((self.directory / "stills").iterdir())]:
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

        preview = self.register(first)
        self.report(preview, 1, True, ["A"])
        body = {"revision": 0, "stateRevision": self.state(panel)["stateRevision"],
                "dimensions": [{"id": "contrast", "preference": 7, "signal": -2}], "notes": "Keep this."}
        review_path = f'/v1/reviews/{review["reviewId"]}'
        saved = self.call("PATCH", review_path + "/answer", panel, body)

        self.stop_server(self.server, self.thread)
        self.server, self.thread = self.start_server()
        self.assertEqual(admin_token(self.directory), self.admin)
        self.assertEqual(self.call("GET", review_path + "/answers", self.admin), saved)
        self.assertEqual(self.call("GET", still, self.admin), PNG)
        self.call("GET", "/v1/state", panel, expected=401)
        self.preview_state(preview, expected=401)
        self.assertIsNone(self.state()["foreground"])

    def test_visibility_focus_and_stale_bindings(self):
        first, second = self.create(), self.create(comparison("second"))
        first_id, second_id = first["reviewId"], second["reviewId"]
        panel = self.pair(first)
        first_a = self.register(first, "a")
        first_b = self.register(first, "b")
        second_preview = self.register(second, pid=98)
        self.report(first_a, 1, True, ["A"])
        self.report(first_b, 1, False, ["B"])
        self.report(second_preview, 1, False, ["B"])
        state = self.state(panel)
        self.assertEqual(state["foreground"], {"reviewId": first_id, "visible": ["A", "B"]})
        self.report(first_a, 2, False, ["A"])
        self.assertEqual(self.state(panel), state)
        self.call("POST", f"/v1/reviews/{second_id}/focus", panel, {"raise": True}, expected=204)
        self.assertEqual(self.activations, [98])
        pending = self.state(panel)
        self.assertEqual(pending["foreground"], state["foreground"])
        self.assertTrue(self.preview_state(first_b)["dimmed"])
        self.assertFalse(self.preview_state(second_preview)["dimmed"])
        self.assertIsNotNone(self.preview_state(second_preview)["focusRequestId"])
        self.assertIsNone(self.preview_state(first_a)["focusRequestId"])
        edit = {"revision": 0, "stateRevision": pending["stateRevision"],
                "dimensions": [{"id": "contrast", "preference": 1, "signal": 2}], "notes": "Feedback"}
        self.call("PATCH", f"/v1/reviews/{second_id}/answer", panel, edit, expected=409)

        self.report(second_preview, 2, True, ["B"])
        confirmed = self.state(panel)
        self.assertEqual(confirmed["foreground"], {"reviewId": second_id, "visible": ["B"]})
        self.call("PATCH", f"/v1/reviews/{second_id}/answer", panel, edit, expected=409)
        edit["stateRevision"] = confirmed["stateRevision"]
        self.call("PATCH", f"/v1/reviews/{second_id}/answer", panel, edit)
        self.call("PATCH", f"/v1/reviews/{second_id}/answer", panel, edit, expected=409)

        self.report(first_a, 3, True, ["A"])
        self.report(second_preview, 3, True, ["B"])
        self.assertEqual(self.state(panel)["foreground"], state["foreground"])
        self.assertFalse(self.preview_state(second_preview)["dimmed"])
        self.assertIsNone(self.preview_state(second_preview)["focusRequestId"])
        self.report(first_a, 4, False, [])
        self.assertIsNone(self.state(panel)["foreground"])
        self.report(first_a, 5, False, ["A"])
        self.assertIsNone(self.state(panel)["foreground"])

    def test_heartbeat_expiry_restart_and_detach(self):
        review = self.create()
        preview = self.register(review)
        self.report(preview, 1, True, ["A", "B"])
        self.now += HEARTBEAT_TIMEOUT - 1
        self.report(preview, 1, False, [], expected=409)
        self.assertIsNotNone(self.state()["foreground"])
        self.now += 1
        self.preview_state(preview, expected=401)
        self.assertIsNone(self.state()["foreground"])

        preview = self.register(review)
        self.report(preview, 1, True, ["B"])
        replacement = self.register(review)
        self.preview_state(preview, expected=401)
        self.assertIsNone(self.state()["foreground"])
        self.report(replacement, 1, True, ["A"])
        self.call("DELETE", f'/v1/previews/{replacement["sessionId"]}', replacement["sessionToken"], expected=204)
        self.assertIsNone(self.state()["foreground"])

    def test_answer_binding_ignores_panel_spotlight_but_tracks_visibility_and_focus(self):
        first, second = self.create(), self.create(comparison("second"))
        first_path, second_path = (f'/v1/reviews/{review["reviewId"]}' for review in (first, second))
        panel = self.pair(first)
        first_preview, second_preview = self.register(first), self.register(second)
        self.report(first_preview, 1, True, ["A"])
        initial = self.state(panel)
        self.call("POST", second_path + "/focus", panel, {"raise": False}, expected=204)
        self.assertEqual(self.activations, [])
        spotlight = self.state(panel)
        self.assertNotEqual(spotlight["stateRevision"], initial["stateRevision"])
        self.assertEqual(spotlight["bindingRevision"], initial["bindingRevision"])
        self.assertIsNone(self.preview_state(second_preview)["focusRequestId"])
        edit = {"revision": 0, "stateRevision": initial["stateRevision"],
                "dimensions": [{"id": "contrast", "preference": 3, "signal": 1}], "notes": "Quick edit"}
        self.call("PATCH", first_path + "/answer", panel, edit, expected=409)
        edit["bindingRevision"] = initial["bindingRevision"]
        self.call("PATCH", second_path + "/answer", panel, edit, expected=409)
        self.call("PATCH", first_path + "/answer", panel, edit)

        self.report(first_preview, 2, False, ["A", "B"])
        after_visibility = self.state(panel)
        self.assertNotEqual(after_visibility["bindingRevision"], spotlight["bindingRevision"])
        edit["revision"] = 1
        self.call("PATCH", first_path + "/answer", panel, edit, expected=409)
        self.report(second_preview, 1, True, ["B"])
        edit["bindingRevision"] = self.state(panel)["bindingRevision"]
        self.call("PATCH", first_path + "/answer", panel, edit, expected=409)
        self.now += HEARTBEAT_TIMEOUT
        expired = self.state(panel)
        self.assertIsNone(expired["foreground"])
        self.assertNotEqual(expired["bindingRevision"], edit["bindingRevision"])

    def test_parallel_answer_saves_keep_one_revision(self):
        review = self.create()
        preview = self.register(review)
        self.report(preview, 1, True, ["A"])
        path = f'/v1/reviews/{review["reviewId"]}'
        body = {"revision": 0, "stateRevision": self.state()["stateRevision"],
                "dimensions": [{"id": "contrast", "preference": None}], "notes": ""}

        def save(notes):
            connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
            try:
                connection.request("PATCH", path + "/answer", json.dumps({**body, "notes": notes}),
                                   {"Authorization": f"Bearer {self.admin}", "Content-Type": "application/json"})
                response = connection.getresponse()
                return response.status, json.load(response)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as workers:
            results = dict(workers.map(save, ("first", "second")))
        self.assertEqual(sorted(results), [200, 409])
        self.assertEqual(self.call("GET", path + "/answers", self.admin), results[200])
        self.assertEqual(results[200]["revision"], 1)
        self.assertEqual(results[200]["dimensions"][0]["signal"], 0)

    def test_legacy_import_is_atomic_and_preserves_drafts(self):
        panel = self.pair(self.create())
        answer = {"revision": 4, "notes": " Keep exactly.\n", "dimensions": [
            {"id": "custom", "label": "Texture", "description": "A new question.", "preference": 4, "signal": 2},
            {"id": "contrast", "preference": 1, "signal": -2},
        ]}
        valid = {"request": comparison("legacy", still=True), "answer": answer}
        invalid = {"request": comparison("invalid"), "answer": {**answer, "dimensions": []}}
        path = "/v1/import/legacy"
        self.call("POST", path, panel, {"version": 1, "reviews": [valid, invalid]}, expected=400)
        self.assertEqual([item["title"] for item in self.state(panel)["reviews"]], ["sample"])
        self.assertEqual(list((self.directory / "stills").iterdir()), [])

        self.assertEqual(self.call("POST", path, panel, {"version": 1, "reviews": [valid]}),
                         {"imported": 1, "skipped": 0})
        changed = {**valid, "answer": {**answer, "notes": "Changed."}}
        self.assertEqual(self.call("POST", path, self.admin, {"version": 1, "reviews": [changed]}),
                         {"imported": 0, "skipped": 1})
        self.assertEqual(self.state(panel)["reviews"][1]["answer"], answer)


if __name__ == "__main__":
    unittest.main()
