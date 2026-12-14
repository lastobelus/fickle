"""The local HTTP bridge for Fickle's preview processes and owner panel."""

from contextlib import contextmanager
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import hmac
import json
import os
import secrets
import tempfile
import threading
import time
from urllib.parse import urlsplit

from .macos import activate_preview
from .store import (
    CHOICES, Conflict, Invalid, Missing, Store, array_value, integer_value,
    object_value, string_value,
)


HEARTBEAT_TIMEOUT = 5
PANEL_TICKET_TIMEOUT = 5 * 60
MAX_JSON_BYTES = 64 * 1024 * 1024
PANEL_ASSETS = {
    "/panel": ("panel.html", "text/html; charset=utf-8"),
    "/panel.js": ("panel.js", "text/javascript; charset=utf-8"),
    "/panel.css": ("panel.css", "text/css; charset=utf-8"),
}


def admin_token(data_dir: Path) -> str:
    data_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = data_dir / "owner-token"
    try:
        return path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        token = secrets.token_urlsafe(32)
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=data_dir) as file:
            file.write(token + "\n")
            file.flush()
            os.fsync(file.fileno())
            try:
                os.link(file.name, path)
            except FileExistsError:
                return path.read_text(encoding="ascii").strip()
        return token


class Unauthorized(Exception):
    pass


class HTTPError(Exception):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status


def same_token(expected, supplied):
    return expected is not None and hmac.compare_digest(expected, supplied)


@dataclass
class Preview:
    review_id: str
    preview_id: str
    pid: int
    token: str
    touched: float
    seq: int = 0
    foreground: bool = False
    visible: tuple = ()


class Bridge:
    def __init__(self, data_dir, clock, activate):
        self._admin = admin_token(data_dir)
        self.store = Store(data_dir)
        self.clock = clock
        self.activate = activate
        self.lock = threading.Lock()
        self.tickets = {}
        self.panel_tokens = set()
        self.previews = {}
        self.confirmed = None
        self.spotlight = None
        self.focus_session = None
        self.focus_id = None
        # A panel reconnecting after a restart must fetch a fresh presentation.
        self.revision = secrets.randbits(40)
        self.binding_revision = self.revision

    def owner(self, token, *, admin_only=False):
        if same_token(self._admin, token):
            return True
        with self.lock:
            if not admin_only and token in self.panel_tokens:
                return False
        raise Unauthorized("owner authorization required")

    def issue_ticket(self, review_id, origin):
        self.store.require_review(review_id)
        with self.lock:
            now = self.clock()
            self.tickets = {token: expiry for token, expiry in self.tickets.items() if expiry > now}
            ticket = secrets.token_urlsafe(32)
            self.tickets[ticket] = now + PANEL_TICKET_TIMEOUT
        return {"panelUrl": f"{origin}/panel?reviewId={review_id}#ticket={ticket}"}

    def exchange_ticket(self, ticket):
        with self.lock:
            expiry = self.tickets.pop(ticket, None)
            if expiry is None or expiry <= self.clock():
                raise Unauthorized("panel ticket is invalid, expired, or already used")
            token = secrets.token_urlsafe(32)
            self.panel_tokens.add(token)
        return {"token": token}

    def foreground(self):
        if self.confirmed is None:
            return None
        review_id = self.previews[self.confirmed].review_id
        visible = {choice for preview in self.previews.values() if preview.review_id == review_id
                   for choice in preview.visible}
        return {"reviewId": review_id, "visible": sorted(visible)}

    def presentation_key(self):
        binding = self.confirmed, self.foreground()
        return binding, self.spotlight, self.focus_session, self.focus_id

    def update_revisions(self, previous, current):
        if previous != current:
            self.revision += 1
        if previous[0] != current[0]:
            self.binding_revision += 1

    def clear_focus_request(self):
        self.focus_session = None
        self.focus_id = None

    def detach(self, session_id):
        del self.previews[session_id]
        if self.confirmed == session_id:
            self.confirmed = None
        if self.focus_session == session_id:
            self.clear_focus_request()

    @contextmanager
    def presentation(self):
        with self.lock:
            prior = self.presentation_key()
            now = self.clock()
            for session_id, preview in list(self.previews.items()):
                if now - preview.touched >= HEARTBEAT_TIMEOUT:
                    self.detach(session_id)
            current = self.presentation_key()
            self.update_revisions(prior, current)
            try:
                yield now
            finally:
                self.update_revisions(current, self.presentation_key())

    def register(self, body, token):
        review_id = string_value(body.get("reviewId"), "reviewId")
        try:
            expected = self.store.preview_token(review_id)
        except Missing:
            expected = None
        if not same_token(expected, token):
            raise Unauthorized("preview registration authorization required")
        preview_id = string_value(body.get("previewId"), "previewId")
        pid = integer_value(body.get("pid"), "pid", 1, 2**31 - 1)
        with self.presentation() as now:
            for session_id, preview in list(self.previews.items()):
                if preview.review_id == review_id and preview.preview_id == preview_id:
                    self.detach(session_id)
            session_id = secrets.token_hex(16)
            session_token = secrets.token_urlsafe(32)
            self.previews[session_id] = Preview(review_id, preview_id, pid, session_token, now)
        return {"sessionId": session_id, "sessionToken": session_token}

    def preview(self, session_id, token):
        preview = self.previews.get(session_id)
        if preview is None or not same_token(preview.token, token):
            raise Unauthorized("live preview session authorization required")
        return preview

    def report(self, session_id, token, body):
        seq = integer_value(body.get("seq"), "seq", 1)
        foreground = boolean_value(body.get("foreground"), "foreground")
        visible = array_value(body.get("visible"), "visible")
        if any(choice not in CHOICES for choice in visible) or len(visible) != len(set(visible)):
            raise Invalid("visible must contain distinct choices A or B")
        with self.presentation() as now:
            preview = self.preview(session_id, token)
            if seq <= preview.seq:
                raise Conflict("presentation sequence must increase")
            was_foreground = preview.foreground and bool(preview.visible)
            preview.seq = seq
            preview.foreground = foreground
            preview.visible = tuple(visible)
            preview.touched = now
            if not visible and self.confirmed == session_id:
                self.confirmed = None
            # A background report preserves a live, visible confirmation for panel edits.
            # Repeated true heartbeats must not take focus back from a newer activation.
            if foreground and visible and not was_foreground:
                self.confirmed = session_id
                if preview.review_id != self.spotlight:
                    self.spotlight = None
                    self.clear_focus_request()

    def dimmed(self, review_id):
        return self.spotlight is not None and self.spotlight != review_id

    def preview_state(self, session_id, token):
        with self.presentation():
            preview = self.preview(session_id, token)
            return {"revision": self.revision, "dimmed": self.dimmed(preview.review_id),
                    "focusRequestId": self.focus_id if self.focus_session == session_id else None}

    def close_preview(self, session_id, token):
        with self.presentation():
            self.preview(session_id, token)
            self.detach(session_id)

    def panel_state(self, *, include_requester):
        with self.presentation():
            reviews = self.store.reviews(include_requester=include_requester)
            for review in reviews:
                review["dimmed"] = self.dimmed(review["reviewId"])
            return {"stateRevision": self.revision, "bindingRevision": self.binding_revision,
                    "foreground": self.foreground(), "reviews": reviews}

    def save_answer(self, review_id, body):
        revision_field = "bindingRevision" if "bindingRevision" in body else "stateRevision"
        requested_revision = integer_value(body.get(revision_field), revision_field, 0)
        with self.presentation():
            foreground = self.foreground()
            current_revision = self.binding_revision if revision_field == "bindingRevision" else self.revision
            if requested_revision != current_revision:
                raise Conflict("presentation revision changed")
            if foreground is None or foreground["reviewId"] != review_id:
                raise Conflict("a visible preview of this review must confirm foreground before saving")
            return self.store.update_answer(review_id, body)

    def focus(self, review_id, raise_preview):
        self.store.require_review(review_id)
        target_pid = None
        with self.presentation():
            self.spotlight = review_id
            self.clear_focus_request()
            if raise_preview:
                candidates = [(session_id, preview) for session_id, preview in self.previews.items()
                              if preview.review_id == review_id]
                if candidates:
                    self.focus_session, target = max(
                        reversed(candidates),
                        key=lambda entry: (entry[0] == self.confirmed, bool(entry[1].visible)),
                    )
                    self.focus_id = secrets.token_hex(16)
                    target_pid = target.pid
        # The host requests app activation. Only the adapter can confirm foreground.
        if target_pid is not None:
            self.activate(target_pid)


def boolean_value(value, field):
    if type(value) is not bool:
        raise Invalid(f"{field} must be a boolean")
    return value


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        # Access logs must not expose local request paths or credentials.
        pass

    def origin(self):
        port = self.server.server_port
        hosts = {"localhost", "127.0.0.1"}
        allowed = {f"{host}:{port}" for host in hosts}
        if port == 80:
            allowed.update(hosts)
        headers = self.headers.get_all("Host", [])
        if len(headers) != 1 or headers[0].lower() not in allowed:
            raise HTTPError(403, "loopback Host header required")
        host = headers[0].lower()
        origin = f"http://{host if port != 80 else host.split(':')[0]}"
        supplied = self.headers.get_all("Origin", [])
        if supplied and supplied != [origin]:
            raise HTTPError(403, "same-origin requests required")
        if self.headers.get("Sec-Fetch-Site") == "cross-site" and self.path.startswith("/v1/"):
            raise HTTPError(403, "same-origin requests required")
        return origin

    def bearer(self):
        headers = self.headers.get_all("Authorization", [])
        if len(headers) == 1:
            scheme, _, token = headers[0].partition(" ")
            if scheme.lower() == "bearer" and token and token.isascii():
                return token
        raise Unauthorized("bearer token required")

    def json_body(self):
        if self.headers.get_content_type() != "application/json":
            raise HTTPError(415, "application/json required")
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            raise Invalid("a valid Content-Length is required")
        try:
            size = int(lengths[0])
            if size > MAX_JSON_BYTES:
                raise HTTPError(413, "request body is too large")
            value = json.loads(self.rfile.read(size).decode("utf-8"))
        except (ValueError, RecursionError):
            raise Invalid("invalid UTF-8 JSON body") from None
        return object_value(value, "request body")

    def respond(self, status, data=None, mime="application/json; charset=utf-8"):
        if isinstance(data, dict):
            data = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        if mime.startswith("text/html"):
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                             "style-src 'self'; img-src 'self' blob: data:; connect-src 'self'; "
                             "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if data is not None:
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if data is not None:
            self.wfile.write(data)

    def dispatch(self, method, path, origin):
        bridge = self.server.bridge
        if method == "GET" and path in PANEL_ASSETS:
            name, mime = PANEL_ASSETS[path]
            try:
                data = Path(__file__).with_name(name).read_bytes()
            except FileNotFoundError:
                raise Missing("panel asset not found") from None
            return self.respond(200, data, mime)
        if method == "POST" and path == "/v1/panel/session":
            ticket = string_value(self.json_body().get("ticket"), "ticket")
            return self.respond(200, bridge.exchange_ticket(ticket))
        if method == "POST" and path == "/v1/reviews":
            bridge.owner(self.bearer(), admin_only=True)
            review_id, token = bridge.store.create(self.json_body())
            return self.respond(200, {"reviewId": review_id, "previewToken": token,
                                      **bridge.issue_ticket(review_id, origin)})
        if method == "POST" and path == "/v1/panel/ticket":
            bridge.owner(self.bearer(), admin_only=True)
            review_id = string_value(self.json_body().get("reviewId"), "reviewId")
            return self.respond(200, bridge.issue_ticket(review_id, origin))
        if method == "GET" and path == "/v1/state":
            admin = bridge.owner(self.bearer())
            return self.respond(200, bridge.panel_state(include_requester=admin))
        if method == "POST" and path == "/v1/import/legacy":
            bridge.owner(self.bearer())
            return self.respond(200, bridge.store.import_legacy(self.json_body()))
        if method == "POST" and path == "/v1/previews":
            token = self.bearer()
            return self.respond(200, bridge.register(self.json_body(), token))
        parts = path.split("/")
        if parts[:3] == ["", "v1", "previews"]:
            return self.preview_route(method, parts[3:])
        if parts[:3] == ["", "v1", "reviews"]:
            return self.review_route(method, parts[3:])
        raise Missing("route not found")

    def preview_route(self, method, parts):
        bridge = self.server.bridge
        if method == "DELETE" and len(parts) == 1:
            bridge.close_preview(parts[0], self.bearer())
            return self.respond(204)
        if len(parts) == 2:
            session_id, action = parts
            if method == "PUT" and action == "presentation":
                token = self.bearer()
                bridge.report(session_id, token, self.json_body())
                return self.respond(204)
            if method == "GET" and action == "state":
                return self.respond(200, bridge.preview_state(session_id, self.bearer()))
        raise Missing("route not found")

    def review_route(self, method, parts):
        bridge = self.server.bridge
        bridge.owner(self.bearer())
        if len(parts) == 2:
            review_id, action = parts
            if method == "GET" and action == "answers":
                return self.respond(200, bridge.store.read_answer(review_id))
            if method == "PATCH" and action == "answer":
                return self.respond(200, bridge.save_answer(review_id, self.json_body()))
            if method == "POST" and action == "focus":
                raise_preview = boolean_value(self.json_body().get("raise"), "raise")
                bridge.focus(review_id, raise_preview)
                return self.respond(204)
        if method == "GET" and len(parts) == 3 and parts[1] == "stills":
            mime, data = bridge.store.read_still(parts[0], parts[2])
            return self.respond(200, data, mime)
        raise Missing("route not found")

    def handle_request(self):
        try:
            origin = self.origin()
            try:
                path = urlsplit(self.path).path
            except ValueError:
                raise Invalid("invalid request target") from None
            self.dispatch(self.command, path, origin)
        except HTTPError as error:
            self.respond(error.status, {"error": str(error)})
        except Unauthorized as error:
            self.respond(401, {"error": str(error)})
        except Invalid as error:
            self.respond(400, {"error": str(error)})
        except Conflict as error:
            self.respond(409, {"error": str(error)})
        except Missing as error:
            self.respond(404, {"error": str(error)})

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = handle_request


def make_server(data_dir: Path, port: int, *, clock=time.monotonic, activate=activate_preview):
    bridge = Bridge(data_dir, clock, activate)
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.bridge = bridge
    return server


def serve(data_dir: Path, port: int):
    with make_server(data_dir, port) as server:
        server.serve_forever()
