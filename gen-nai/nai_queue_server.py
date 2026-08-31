#!/usr/bin/env python3
"""Local, one-click-at-a-time UI for the Maple Myth NovelAI queue."""

from __future__ import annotations

import argparse
import html
import ipaddress
import secrets
import threading
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import nai_images


MAX_FORM_BYTES = 8 * 1024
PROMOTABLE_STATUSES = {"generated", "promotion_failed"}
PREVIEW_STATUSES = {"generated", "promoting", "promotion_failed", "promoted"}
ALLOWED_REQUEST_STATUSES = PREVIEW_STATUSES | {"requesting", "failed"}


class QueueApplication:
    """Process-local state shared by all HTTP request threads."""

    def __init__(self, root: Path, csrf_token: str | None = None) -> None:
        self.root = root.resolve()
        self.csrf_token = csrf_token or secrets.token_urlsafe(32)
        self.operation_lock = threading.Lock()

    def state(self) -> dict[str, Any]:
        plan = nai_images.load_plan(self.root)
        progress = nai_images.load_progress(self.root)
        entries = plan.get("entries")
        requests = progress.get("requests")
        if not isinstance(entries, list) or not isinstance(requests, dict):
            raise nai_images.NaiToolError("Queue data has an invalid shape")

        safe_entries: list[dict[str, Any]] = []
        for entry in entries:
            if not isinstance(entry, dict):
                raise nai_images.NaiToolError("Queue plan contains an invalid entry")
            identity = entry.get("id")
            asset = entry.get("asset")
            if (
                not isinstance(identity, str)
                or not identity
                or not isinstance(asset, str)
                or asset != f"{identity}.webp"
                or "/" in asset
                or "\\" in asset
            ):
                raise nai_images.NaiToolError("Queue plan contains an unsafe asset mapping")
            safe_entries.append(entry)

        entry_by_id = {entry["id"]: entry for entry in safe_entries}
        for identity, record in requests.items():
            if (
                not isinstance(identity, str)
                or identity not in entry_by_id
                or not isinstance(record, dict)
                or record.get("id") not in {None, identity}
                or record.get("status") not in ALLOWED_REQUEST_STATUSES
            ):
                raise nai_images.NaiToolError("Queue progress contains an invalid request record")

        pending = [entry for entry in safe_entries if entry["id"] not in requests]
        generated = [
            entry
            for entry in safe_entries
            if isinstance(requests.get(entry["id"]), dict)
            and requests[entry["id"]].get("status") in PREVIEW_STATUSES
        ]
        promotable = [
            entry
            for entry in safe_entries
            if isinstance(requests.get(entry["id"]), dict)
            and requests[entry["id"]].get("status") in PROMOTABLE_STATUSES
            and (self.root / "gen-nai" / "generated" / entry["asset"]).is_file()
        ]
        unresolved = [
            identity
            for identity, record in requests.items()
            if isinstance(record, dict) and record.get("status") != "promoted"
        ]
        statuses = {
            name: sum(
                1
                for record in requests.values()
                if isinstance(record, dict) and record.get("status") == name
            )
            for name in ("generated", "promoted", "failed", "requesting", "promotion_failed")
        }
        balances = [
            record.get("anlasAfter")
            for record in requests.values()
            if isinstance(record, dict) and isinstance(record.get("anlasAfter"), int)
        ]
        return {
            "entries": safe_entries,
            "entry_by_id": entry_by_id,
            "requests": requests,
            "pending": pending,
            "next": pending[0] if pending and not unresolved else None,
            "generated": generated,
            "promotable": promotable,
            "unresolved": unresolved,
            "statuses": statuses,
            "last_anlas": balances[-1] if balances else None,
        }


class NaiQueueHandler(BaseHTTPRequestHandler):
    server_version = "MapleMythQueue/1"

    @property
    def app(self) -> QueueApplication:
        return self.server.queue_app  # type: ignore[attr-defined,no-any-return]

    def log_message(self, _format: str, *_args: object) -> None:
        # Do not let request fields or exceptions reach the default access log.
        return

    def _common_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")

    def _send_html(self, status: HTTPStatus, body: str) -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self._common_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _send_plain(self, status: HTTPStatus, body: str) -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self._common_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _valid_host(self) -> bool:
        expected = f"127.0.0.1:{self.server.server_port}"
        received = self.headers.get("Host", "")
        return secrets.compare_digest(received, expected)

    def _redirect_home(self) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", "/")
        self.send_header("Content-Length", "0")
        self._common_headers()
        self.end_headers()

    def _error_page(self, status: HTTPStatus, message: str) -> None:
        self._send_html(status, self._render_page(error=message))

    def _render_page(self, error: str | None = None) -> str:
        try:
            state = self.app.state()
        except Exception:
            state = {
                "pending": [],
                "next": None,
                "generated": [],
                "promotable": [],
                "statuses": {},
                "last_anlas": None,
                "requests": {},
                "unresolved": [],
            }
            error = error or "Queue state could not be loaded."

        token = html.escape(self.app.csrf_token, quote=True)
        error_html = f'<p class="error">{html.escape(error)}</p>' if error else ""
        next_entry = state["next"]
        if next_entry:
            identity = html.escape(str(next_entry["id"]), quote=True)
            display_name = html.escape(
                f"{next_entry.get('nameKo', '')} / {next_entry.get('nameEn', '')}".strip(" /"),
                quote=True,
            )
            generation = f"""
              <section><h2>Next image</h2>
                <p><strong>{identity}</strong> · {display_name}</p>
                <form method="post" action="/generate">
                  <input type="hidden" name="csrf" value="{token}">
                  <input type="hidden" name="id" value="{identity}">
                  <button type="submit">Generate exactly one: {identity}</button>
                </form>
              </section>"""
        else:
            blocked = " Resolve or promote the current request first." if state["unresolved"] else ""
            generation = f"<section><h2>Next image</h2><p>No actionable image.{blocked}</p></section>"

        promote_forms = []
        for entry in state["promotable"]:
            identity = html.escape(str(entry["id"]), quote=True)
            promote_forms.append(
                f"""<li><img src="/image?id={urllib.parse.quote(str(entry['id']))}" alt="{identity} preview">
                <strong>{identity}</strong>
                <form method="post" action="/promote">
                  <input type="hidden" name="csrf" value="{token}">
                  <input type="hidden" name="id" value="{identity}">
                  <button type="submit">Promote {identity}</button>
                </form></li>"""
            )
        promote_html = "".join(promote_forms) or "<li>Nothing is awaiting promotion.</li>"

        preview_items = []
        requests = state["requests"]
        for entry in state["generated"][-12:]:
            raw_id = str(entry["id"])
            identity = html.escape(raw_id, quote=True)
            record = requests.get(raw_id, {})
            status = html.escape(str(record.get("status", "unknown")))
            preview_items.append(
                f'<li><img src="/image?id={urllib.parse.quote(raw_id)}" alt="{identity} preview">'
                f"<span>{identity} · {status}</span></li>"
            )
        preview_html = "".join(preview_items) or "<li>No generated previews yet.</li>"

        statuses = state["statuses"]
        balance = state["last_anlas"]
        balance_text = "unknown" if balance is None else str(balance)
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Maple Myth NAI queue</title>
<style>body{{font:16px system-ui;max-width:960px;margin:2rem auto;padding:0 1rem;color:#202124}}section{{border:1px solid #ddd;border-radius:12px;padding:1rem;margin:1rem 0}}ul{{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:1rem;list-style:none;padding:0}}img{{display:block;width:100%;aspect-ratio:1;object-fit:cover;border-radius:8px}}button{{padding:.65rem 1rem}}.error{{background:#fee;color:#900;padding:.75rem;border-radius:8px}}</style>
</head><body><h1>Maple Myth · NovelAI V5 queue</h1>{error_html}
<section><h2>Current report</h2><p>Pending: {len(state['pending'])} · Generated: {statuses.get('generated', 0)} · Promoted: {statuses.get('promoted', 0)} · Failed: {statuses.get('failed', 0)} · Anlas: {html.escape(balance_text)}</p></section>
{generation}
<section><h2>Awaiting promotion</h2><ul>{promote_html}</ul></section>
<section><h2>Generated previews</h2><ul>{preview_html}</ul></section>
</body></html>"""

    def _parse_form(self) -> dict[str, str] | None:
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            return None
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return None
        if length < 0 or length > MAX_FORM_BYTES:
            return None
        raw = self.rfile.read(length)
        try:
            values = urllib.parse.parse_qs(
                raw.decode("utf-8"),
                keep_blank_values=True,
                strict_parsing=True,
                max_num_fields=4,
            )
        except (UnicodeDecodeError, ValueError):
            return None
        if set(values) != {"csrf", "id"} or any(len(value) != 1 for value in values.values()):
            return None
        return {key: value[0] for key, value in values.items()}

    def do_GET(self) -> None:  # noqa: N802
        if not self._valid_host():
            self._send_plain(HTTPStatus.MISDIRECTED_REQUEST, "Misdirected request.")
            return
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path == "/" and not parsed.query:
            self._send_html(HTTPStatus.OK, self._render_page())
            return
        if parsed.path == "/image":
            self._serve_image(parsed.query)
            return
        self._error_page(HTTPStatus.NOT_FOUND, "Not found.")

    def _serve_image(self, query: str) -> None:
        try:
            values = urllib.parse.parse_qs(query, strict_parsing=True, max_num_fields=1)
        except ValueError:
            self._error_page(HTTPStatus.BAD_REQUEST, "Invalid image request.")
            return
        if set(values) != {"id"} or len(values["id"]) != 1:
            self._error_page(HTTPStatus.BAD_REQUEST, "Invalid image request.")
            return
        identity = values["id"][0]
        try:
            state = self.app.state()
            entry = state["entry_by_id"].get(identity)
        except Exception:
            self._error_page(HTTPStatus.INTERNAL_SERVER_ERROR, "Queue state could not be loaded.")
            return
        if entry is None:
            self._error_page(HTTPStatus.NOT_FOUND, "Unknown image ID.")
            return
        asset = entry["asset"]
        generated = self.app.root / "gen-nai" / "generated" / asset
        canonical = self.app.root / "shared" / "app-assets" / "images" / asset
        record = state["requests"].get(identity)
        use_generated = (
            isinstance(record, dict)
            and record.get("status") in PREVIEW_STATUSES
            and generated.is_file()
        )
        path = generated if use_generated else canonical
        if not path.is_file():
            self._error_page(HTTPStatus.NOT_FOUND, "Image is not available.")
            return
        try:
            payload = path.read_bytes()
        except OSError:
            self._error_page(HTTPStatus.INTERNAL_SERVER_ERROR, "Image could not be read.")
            return
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "image/webp")
        self.send_header("Content-Length", str(len(payload)))
        self._common_headers()
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self) -> None:  # noqa: N802
        if not self._valid_host():
            self._send_plain(HTTPStatus.MISDIRECTED_REQUEST, "Misdirected request.")
            return
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.query or parsed.path not in {"/generate", "/promote"}:
            self._error_page(HTTPStatus.NOT_FOUND, "Not found.")
            return
        form = self._parse_form()
        if form is None:
            self._error_page(HTTPStatus.BAD_REQUEST, "Invalid form submission.")
            return
        if not secrets.compare_digest(form["csrf"], self.app.csrf_token):
            self._error_page(HTTPStatus.FORBIDDEN, "Invalid CSRF token.")
            return
        if not self.app.operation_lock.acquire(blocking=False):
            self._error_page(HTTPStatus.CONFLICT, "Another queue operation is already running.")
            return
        try:
            state = self.app.state()
            identity = form["id"]
            if parsed.path == "/generate":
                next_entry = state["next"]
                if next_entry is None or identity != next_entry["id"]:
                    self._error_page(HTTPStatus.CONFLICT, "The submitted ID is not the current next pending ID.")
                    return
                nai_images.generate_one(
                    self.app.root,
                    identity,
                    "primary",
                    f"GENERATE {identity}",
                )
            else:
                promotable_ids = {entry["id"] for entry in state["promotable"]}
                if identity not in promotable_ids:
                    self._error_page(HTTPStatus.CONFLICT, "The submitted ID is not awaiting promotion.")
                    return
                nai_images.promote_one(self.app.root, identity, "generated")
        except nai_images.OperationBusyError:
            self._error_page(HTTPStatus.CONFLICT, "Another queue process is already running.")
            return
        except Exception:
            # API/auth/header data from a dependency error must never reach HTML or logs.
            action = "Generation" if parsed.path == "/generate" else "Promotion"
            self._error_page(HTTPStatus.BAD_GATEWAY, f"{action} failed. Inspect the local queue files before continuing.")
            return
        finally:
            self.app.operation_lock.release()
        self._redirect_home()


class NaiQueueHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address: tuple[str, int], app: QueueApplication) -> None:
        self.queue_app = app
        super().__init__(address, NaiQueueHandler)


def create_server(
    root: Path,
    host: str = "127.0.0.1",
    port: int = 8765,
    csrf_token: str | None = None,
) -> NaiQueueHTTPServer:
    try:
        is_loopback = ipaddress.ip_address(host).is_loopback
    except ValueError as error:
        raise ValueError("Host must be a numeric loopback address") from error
    if not is_loopback:
        raise ValueError("Queue server may bind only to a loopback address")
    return NaiQueueHTTPServer((host, port), QueueApplication(root, csrf_token))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--root", type=Path, default=nai_images.repository_root())
    args = parser.parse_args()
    server = create_server(args.root, port=args.port)
    try:
        print(f"Maple Myth NAI queue: http://127.0.0.1:{server.server_port}/")
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
