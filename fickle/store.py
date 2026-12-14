"""Durable review definitions, private stills, and versioned answers."""

import base64
import binascii
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager


CHOICES = ("A", "B")
PREVIEW_TOKEN_LIFETIME = 60 * 60
IMAGE_TYPES = {
    "image/avif", "image/bmp", "image/gif", "image/jpeg", "image/png",
    "image/tiff", "image/vnd.microsoft.icon", "image/webp", "image/x-icon",
}


class Invalid(ValueError):
    pass


class Missing(LookupError):
    pass


class Conflict(Exception):
    pass


def object_value(value, field):
    if not isinstance(value, dict):
        raise Invalid(f"{field} must be an object")
    return value


def array_value(value, field):
    if not isinstance(value, list):
        raise Invalid(f"{field} must be an array")
    return value


def string_value(value, field, *, required=True, limit=None):
    if not isinstance(value, str) or (required and not value.strip()):
        raise Invalid(f"{field} must be {'a nonempty string' if required else 'a string'}")
    if limit is not None and len(value) > limit:
        raise Invalid(f"{field} must be at most {limit} characters")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise Invalid(f"{field} must be valid Unicode") from None
    return value


def integer_value(value, field, minimum, maximum=None):
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum):
        bounds = f"between {minimum} and {maximum}" if maximum is not None else f"at least {minimum}"
        raise Invalid(f"{field} must be an integer {bounds}")
    return value


def request_identity(request):
    object_value(request, "request")
    integer_value(request.get("version"), "version", 1, 1)
    requester = object_value(request.get("requester"), "requester")
    return (
        string_value(requester.get("environmentId"), "requester.environmentId"),
        string_value(requester.get("threadId"), "requester.threadId"),
        string_value(request.get("requestKey"), "requestKey"),
    )


def choice_keys(value, field):
    if value.keys() - set(CHOICES):
        raise Invalid(f"{field} supports choices A and B")


def dimension_text(dimension):
    description = dimension.get("description", "")
    return {
        "label": string_value(dimension.get("label"), "dimension label", limit=80),
        "description": string_value(description, "dimension description", required=False, limit=500),
    }


def answer_values(answer, dimensions):
    base_ids = {dimension["id"] for dimension in dimensions}
    answered_ids = set()
    rows = []
    for item in array_value(answer.get("dimensions"), "answer dimensions"):
        object_value(item, "answer dimension")
        dimension_id = string_value(item.get("id"), "dimension id")
        if dimension_id in answered_ids:
            raise Invalid("answer dimension ids must be unique")
        answered_ids.add(dimension_id)
        preference = item.get("preference")
        if preference is not None:
            integer_value(preference, "preference", 1, 7)
        signal = integer_value(item.get("signal", 0), "signal", -2, 2)
        row = {"id": dimension_id, "preference": preference, "signal": signal}
        if dimension_id not in base_ids:
            row.update(dimension_text(item))
        rows.append(row)
    if not base_ids.issubset(answered_ids):
        raise Invalid("answer must include every request dimension")
    notes = string_value(answer.get("notes"), "notes", required=False)
    return rows, notes


class Store:
    def __init__(self, data_dir: Path, clock=time.time):
        self.clock = clock
        data_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.media_dir = data_dir / "stills"
        self.media_dir.mkdir(mode=0o700, exist_ok=True)
        self.database = data_dir / "reviews.sqlite3"
        os.close(os.open(self.database, os.O_WRONLY | os.O_CREAT, 0o600))
        with closing(self.connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id TEXT PRIMARY KEY,
                    requester_environment TEXT NOT NULL,
                    requester_thread TEXT NOT NULL,
                    request_key TEXT NOT NULL,
                    title TEXT NOT NULL,
                    choices TEXT NOT NULL,
                    dimensions TEXT NOT NULL,
                    preview_token TEXT NOT NULL,
                    preview_expires REAL NOT NULL,
                    answer_revision INTEGER NOT NULL DEFAULT 0,
                    answer_dimensions TEXT NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    UNIQUE (requester_environment, requester_thread, request_key)
                );
                CREATE TABLE IF NOT EXISTS stills (
                    id TEXT PRIMARY KEY,
                    review_id TEXT NOT NULL REFERENCES reviews(id),
                    mime TEXT NOT NULL
                );
            """)

    def connect(self):
        db = sqlite3.connect(self.database)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @contextmanager
    def transaction(self):
        written = []
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db, written
                if written:
                    directory = os.open(self.media_dir, os.O_RDONLY)
                    try:
                        os.fsync(directory)
                    finally:
                        os.close(directory)
                db.commit()
            except BaseException:
                if db.in_transaction:
                    db.rollback()
                    for path in written:
                        path.unlink(missing_ok=True)
                raise

    def decode_still(self, item):
        object_value(item, "still")
        mime = string_value(item.get("mime"), "still mime")
        if mime not in IMAGE_TYPES:
            raise Invalid("still must use a supported raster image MIME type")
        data = string_value(item.get("data"), "still data")
        try:
            return mime, base64.b64decode(data, validate=True)
        except (ValueError, binascii.Error):
            raise Invalid("still data must be valid base64") from None

    def write_still(self, db, written, review_id, still_id, mime, data):
        path = self.media_dir / still_id
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        written.append(path)
        with os.fdopen(fd, "wb") as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        db.execute("INSERT INTO stills VALUES (?, ?, ?)", (still_id, review_id, mime))

    def new_review(self, db, written, identity, request, answer):
        review_id = secrets.token_hex(16)
        token = secrets.token_urlsafe(32)
        title = string_value(request.get("title"), "title")
        raw_choices = object_value(request.get("choices"), "choices")
        choice_keys(raw_choices, "choices")
        choices = {}
        for choice in CHOICES:
            item = object_value(raw_choices.get(choice), f"choice {choice}")
            choices[choice] = {"label": string_value(item.get("label"), f"choice {choice} label")}

        dimensions = []
        dimension_ids = set()
        images = []
        for item in array_value(request.get("dimensions", []), "dimensions"):
            object_value(item, "dimension")
            dimension_id = string_value(item.get("id"), "dimension id")
            if dimension_id in dimension_ids:
                raise Invalid("request dimension ids must be unique")
            dimension_ids.add(dimension_id)
            dimension = {"id": dimension_id, **dimension_text(item)}
            if "stills" in item:
                stills = object_value(item["stills"], "stills")
                choice_keys(stills, "stills")
                dimension["stills"] = {}
                for choice, image in stills.items():
                    still_id = secrets.token_hex(16)
                    mime, data = self.decode_still(image)
                    images.append((still_id, mime, data))
                    dimension["stills"][choice] = f"/v1/reviews/{review_id}/stills/{still_id}"
            dimensions.append(dimension)

        if answer is None:
            revision = 0
            rows = [{"id": row["id"], "preference": None, "signal": 0} for row in dimensions]
            notes = ""
        else:
            revision = integer_value(answer.get("revision", 0), "revision", 0, 2**53 - 2)
            rows, notes = answer_values(answer, dimensions)

        db.execute("""
            INSERT INTO reviews (
                id, requester_environment, requester_thread, request_key,
                title, choices, dimensions, preview_token, preview_expires,
                answer_revision, answer_dimensions, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            review_id, *identity, title, json.dumps(choices), json.dumps(dimensions),
            token, self.clock() + PREVIEW_TOKEN_LIFETIME, revision, json.dumps(rows), notes,
        ))
        for still_id, mime, data in images:
            self.write_still(db, written, review_id, still_id, mime, data)
        return review_id, token

    def by_identity(self, db, identity):
        return db.execute("""
            SELECT id, preview_token, preview_expires FROM reviews
            WHERE requester_environment = ? AND requester_thread = ? AND request_key = ?
        """, identity).fetchone()

    def create(self, request):
        identity = request_identity(request)
        with self.transaction() as (db, written):
            existing = self.by_identity(db, identity)
            if existing is None:
                return self.new_review(db, written, identity, request, None)
            token = existing["preview_token"]
            now = self.clock()
            if existing["preview_expires"] <= now:
                token = secrets.token_urlsafe(32)
                db.execute("UPDATE reviews SET preview_token = ?, preview_expires = ? WHERE id = ?",
                           (token, now + PREVIEW_TOKEN_LIFETIME, existing["id"]))
            return existing["id"], token

    def import_legacy(self, body):
        integer_value(body.get("version"), "version", 1, 1)
        entries = array_value(body.get("reviews"), "reviews")
        imported = 0
        with self.transaction() as (db, written):
            for entry in entries:
                request = object_value(entry, "legacy review").get("request")
                identity = request_identity(request)
                if self.by_identity(db, identity) is None:
                    answer = object_value(entry.get("answer"), "legacy answer")
                    self.new_review(db, written, identity, request, answer)
                    imported += 1
        return {"imported": imported, "skipped": len(entries) - imported}

    def read_review(self, db, review_id):
        row = db.execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
        if row is None:
            raise Missing("review not found")
        return row

    def require_review(self, review_id):
        with closing(self.connect()) as db:
            self.read_review(db, review_id)

    def preview_token(self, review_id):
        with closing(self.connect()) as db:
            row = self.read_review(db, review_id)
            if row["preview_expires"] <= self.clock():
                return None
            return row["preview_token"]

    def answer(self, row):
        return {"revision": row["answer_revision"], "dimensions": json.loads(row["answer_dimensions"]),
                "notes": row["notes"]}

    def reviews(self, *, include_requester=False):
        reviews = []
        with closing(self.connect()) as db:
            for row in db.execute("SELECT * FROM reviews ORDER BY rowid"):
                review = {"reviewId": row["id"], "title": row["title"], "choices": json.loads(row["choices"]),
                          "dimensions": json.loads(row["dimensions"]), "answer": self.answer(row)}
                if include_requester:
                    review["requester"] = {"environmentId": row["requester_environment"],
                                           "threadId": row["requester_thread"]}
                reviews.append(review)
        return reviews

    def read_answer(self, review_id):
        with closing(self.connect()) as db:
            return self.answer(self.read_review(db, review_id))

    def update_answer(self, review_id, body):
        revision = integer_value(body.get("revision"), "revision", 0, 2**53 - 2)
        with self.transaction() as (db, _):
            row = self.read_review(db, review_id)
            if row["answer_revision"] != revision:
                raise Conflict("answer revision changed")
            rows, notes = answer_values(body, json.loads(row["dimensions"]))
            db.execute("UPDATE reviews SET answer_revision = ?, answer_dimensions = ?, notes = ? WHERE id = ?",
                       (revision + 1, json.dumps(rows), notes, review_id))
        return {"revision": revision + 1, "dimensions": rows, "notes": notes}

    def read_still(self, review_id, still_id):
        with closing(self.connect()) as db:
            row = db.execute("SELECT mime FROM stills WHERE id = ? AND review_id = ?",
                             (still_id, review_id)).fetchone()
        if row is None:
            raise Missing("still not found")
        return row["mime"], (self.media_dir / still_id).read_bytes()
