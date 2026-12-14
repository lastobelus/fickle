import argparse
import base64
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
IMAGE_LIMIT = 4 * 1024 * 1024


def default_data_dir():
    if override := os.environ.get("FICKLE_HOME"):
        return Path(override).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "fickle"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "fickle"


def load_request(path):
    with path.open(encoding="utf-8") as source:
        intake = json.load(source)
    if not isinstance(intake, dict):
        raise ValueError("The request must be a JSON object.")
    dimensions = intake.setdefault("dimensions", [])
    if not isinstance(dimensions, list):
        raise ValueError("Dimensions must be a JSON array.")
    for dimension in dimensions:
        if not isinstance(dimension, dict):
            raise ValueError("Each dimension must be a JSON object.")
        stills = dimension.get("stills", {})
        if not isinstance(stills, dict):
            raise ValueError("Stills must map A or B to an image path.")
        for side, filename in stills.items():
            if side not in ("A", "B") or not isinstance(filename, str):
                raise ValueError("Stills must map A or B to an image path.")
            image = path.parent / filename
            mime = IMAGE_TYPES.get(image.suffix.lower())
            if not mime:
                raise ValueError("Reference stills must be PNG, JPEG or WebP.")
            with image.open("rb") as source:
                data = source.read(IMAGE_LIMIT + 1)
            if not data or len(data) > IMAGE_LIMIT:
                raise ValueError(f"Reference still must be between 1 byte and 4 MiB: {image}")
            stills[side] = {"mime": mime, "data": base64.b64encode(data).decode("ascii")}
    return intake


def request(args, route, payload=None):
    from .service import admin_token

    headers = {"Authorization": f"Bearer {admin_token(args.data_dir)}"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode("utf-8")
    url = f"http://127.0.0.1:{args.port}{route}"
    try:
        with urlopen(Request(url, data=body, headers=headers), timeout=10) as response:
            return json.load(response)
    except HTTPError as error:
        try:
            detail = json.load(error).get("error")
        except (ValueError, AttributeError):
            detail = None
        raise ValueError(detail or f"Fickle returned HTTP {error.code}.") from None
    except URLError as error:
        raise ValueError(f"Could not reach Fickle on port {args.port}. Start fickle serve first.") from error


def named_answers(args):
    result = request(args, f"/v1/reviews/{quote(args.review_id, safe='')}/answers")
    rows = request(args, "/v1/state")["reviews"]
    review = next(item for item in rows if item["reviewId"] == args.review_id)
    definitions = {dimension["id"]: dimension for dimension in review["dimensions"]}
    for dimension in result["dimensions"]:
        definition = definitions.get(dimension["id"])
        if definition:
            dimension.update(label=definition["label"], description=definition["description"], author="requester")
        else:
            dimension["author"] = "owner"
    return result


def commands():
    parser = argparse.ArgumentParser(prog="fickle")
    parser.add_argument("--port", type=int, default=os.environ.get("FICKLE_PORT", "49363"))
    parser.add_argument("--data-dir", type=Path, default=default_data_dir())
    groups = parser.add_subparsers(dest="group", required=True)
    groups.add_parser("serve", help="Run the local Fickle service")
    groups.add_parser("adapters", help="Locate the installed preview adapters and their guides")

    review = groups.add_parser("review").add_subparsers(dest="command", required=True)
    create = review.add_parser("create", help="Create a review from a JSON request")
    create.add_argument("path", type=Path)
    legacy = review.add_parser("import", help="Import a legacy browser draft export")
    legacy.add_argument("path", type=Path)
    listing = review.add_parser("list", help="List reviews for a requesting thread")
    listing.add_argument("--environment-id", required=True)
    listing.add_argument("--thread-id", required=True)

    panel = groups.add_parser("panel").add_subparsers(dest="command", required=True)
    link = panel.add_parser("link", help="Issue a fresh private browser link")
    link.add_argument("review_id")

    answers = groups.add_parser("answers").add_subparsers(dest="command", required=True)
    show = answers.add_parser("show", help="Read the saved answers for a review")
    show.add_argument("review_id")
    show.add_argument("--json", action="store_true", help="Display JSON (the default)")
    return parser


def main():
    parser = commands()
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        if args.group == "serve":
            from .service import serve

            serve(args.data_dir, args.port)
            return
        if args.group == "adapters":
            folder = Path(__file__).resolve().parent.parent / "adapters"
            result = {engine: {"path": str(folder / engine), "guide": str(folder / engine / "README.md")}
                      for engine in ("godot", "unreal")}
        elif args.group == "answers":
            result = named_answers(args)
        elif args.group == "panel":
            result = request(args, "/v1/panel/ticket", {"reviewId": args.review_id})
        elif args.command == "create":
            result = request(args, "/v1/reviews", load_request(args.path))
        elif args.command == "import":
            with args.path.open(encoding="utf-8") as source:
                result = request(args, "/v1/import/legacy", json.load(source))
        else:
            reviews = request(args, "/v1/state")["reviews"]
            result = [
                {"reviewId": review["reviewId"], "title": review["title"], "requester": review.get("requester")}
                for review in reviews
                if (not args.environment_id or (review.get("requester") or {}).get("environmentId") == args.environment_id)
                and (not args.thread_id or (review.get("requester") or {}).get("threadId") == args.thread_id)
            ]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, TypeError) as error:
        print(f"fickle: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    except KeyboardInterrupt:
        return


if __name__ == "__main__":
    main()
