from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
import urllib.parse
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nai_queue_server


CSRF = "test-csrf-token"


class NaiQueueServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "gen-nai" / "generated").mkdir(parents=True)
        (self.root / "shared" / "app-assets" / "images").mkdir(parents=True)
        self.plan = {
            "entries": [
                {"id": "hera", "asset": "hera.webp", "dayIndex": 2},
                {"id": "poseidon", "asset": "poseidon.webp", "dayIndex": 3},
            ]
        }
        self.progress = {"requests": {}}
        self._write_state()
        self.plan_patcher = mock.patch.object(
            nai_queue_server.nai_images, "load_plan", side_effect=lambda _root: self.plan
        )
        self.progress_patcher = mock.patch.object(
            nai_queue_server.nai_images,
            "load_progress",
            side_effect=lambda _root: self.progress,
        )
        self.plan_patcher.start()
        self.progress_patcher.start()
        self.server = nai_queue_server.create_server(
            self.root, port=0, csrf_token=CSRF
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.progress_patcher.stop()
        self.plan_patcher.stop()
        self.temporary.cleanup()

    def _write_state(self) -> None:
        (self.root / "gen-nai" / "prompts.json").write_text(
            json.dumps(self.plan), encoding="utf-8"
        )
        (self.root / "gen-nai" / "progress.json").write_text(
            json.dumps(self.progress), encoding="utf-8"
        )

    def _request(
        self,
        method: str,
        path: str,
        fields: dict[str, str] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> tuple[int, bytes, dict[str, str]]:
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=3
        )
        body = urllib.parse.urlencode(fields) if fields is not None else None
        headers = (
            {"Content-Type": "application/x-www-form-urlencoded"}
            if fields is not None
            else {}
        )
        if extra_headers:
            headers.update(extra_headers)
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        payload = response.read()
        result_headers = {key: value for key, value in response.getheaders()}
        connection.close()
        return response.status, payload, result_headers

    def test_get_shows_current_next_id_and_csrf_form(self) -> None:
        status, body, _ = self._request("GET", "/")
        self.assertEqual(status, 200)
        page = body.decode("utf-8")
        self.assertIn("Generate exactly one: hera", page)
        self.assertIn(f'value="{CSRF}"', page)
        self.assertNotIn("PERSISTENT_API_TOKEN", page)

    def test_generate_button_calls_generate_one_exactly_once(self) -> None:
        with mock.patch.object(
            nai_queue_server.nai_images,
            "generate_one",
            return_value=self.root / "gen-nai/generated/hera.webp",
        ) as generate:
            status, _, headers = self._request(
                "POST", "/generate", {"csrf": CSRF, "id": "hera"}
            )
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/")
        generate.assert_called_once_with(
            self.root.resolve(), "hera", "primary", "GENERATE hera"
        )

    def test_promote_button_calls_promote_one_exactly_once(self) -> None:
        self.progress["requests"]["hera"] = {"status": "generated"}
        generated = self.root / "gen-nai" / "generated" / "hera.webp"
        generated.write_bytes(b"generated-webp")
        self._write_state()
        with mock.patch.object(
            nai_queue_server.nai_images,
            "promote_one",
            return_value=self.root / "shared/app-assets/images/hera.webp",
        ) as promote:
            status, _, _ = self._request(
                "POST", "/promote", {"csrf": CSRF, "id": "hera"}
            )
        self.assertEqual(status, 303)
        promote.assert_called_once_with(self.root.resolve(), "hera", "generated")

    def test_unpromoted_result_blocks_the_next_generation(self) -> None:
        self.progress["requests"]["hera"] = {"status": "generated"}
        generated = self.root / "gen-nai" / "generated" / "hera.webp"
        generated.write_bytes(b"generated-webp")
        status, body, _ = self._request("GET", "/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertNotIn("Generate exactly one: poseidon", page)
        self.assertIn("Resolve or promote the current request first", page)

    def test_invalid_csrf_and_non_next_id_are_blocked(self) -> None:
        with mock.patch.object(nai_queue_server.nai_images, "generate_one") as generate:
            invalid_csrf, body, _ = self._request(
                "POST", "/generate", {"csrf": "wrong", "id": "hera"}
            )
            invalid_id, _, _ = self._request(
                "POST", "/generate", {"csrf": CSRF, "id": "poseidon"}
            )
        self.assertEqual(invalid_csrf, 403)
        self.assertIn(b"Invalid CSRF token", body)
        self.assertEqual(invalid_id, 409)
        generate.assert_not_called()

    def test_image_route_rejects_path_traversal_and_serves_exact_id(self) -> None:
        canonical = self.root / "shared" / "app-assets" / "images" / "hera.webp"
        canonical.write_bytes(b"canonical-webp")
        stale = self.root / "gen-nai" / "generated" / "hera.webp"
        stale.write_bytes(b"stale-generated-webp")
        status, payload, _ = self._request("GET", "/image?id=hera")
        traversal, _, _ = self._request("GET", "/image?id=..%2F..%2Fsecret")
        duplicate, _, _ = self._request("GET", "/image?id=hera&id=poseidon")
        self.assertEqual((status, payload), (200, b"canonical-webp"))
        self.assertEqual(traversal, 404)
        self.assertEqual(duplicate, 400)

    def test_parallel_generate_is_rejected_and_calls_api_once(self) -> None:
        entered = threading.Event()
        release = threading.Event()

        def slow_generate(*_args: object) -> Path:
            entered.set()
            self.assertTrue(release.wait(timeout=3))
            return self.root / "gen-nai/generated/hera.webp"

        first_result: list[tuple[int, bytes, dict[str, str]]] = []
        with mock.patch.object(
            nai_queue_server.nai_images, "generate_one", side_effect=slow_generate
        ) as generate:
            first = threading.Thread(
                target=lambda: first_result.append(
                    self._request(
                        "POST", "/generate", {"csrf": CSRF, "id": "hera"}
                    )
                )
            )
            first.start()
            self.assertTrue(entered.wait(timeout=2))
            second_status, _, _ = self._request(
                "POST", "/generate", {"csrf": CSRF, "id": "hera"}
            )
            release.set()
            first.join(timeout=3)
        self.assertFalse(first.is_alive())
        self.assertEqual(first_result[0][0], 303)
        self.assertEqual(second_status, 409)
        self.assertEqual(generate.call_count, 1)

    def test_server_rejects_non_loopback_bind(self) -> None:
        with self.assertRaises(ValueError):
            nai_queue_server.create_server(self.root, host="0.0.0.0", port=0)

    def test_invalid_host_header_is_rejected_without_csrf_page(self) -> None:
        status, body, _ = self._request(
            "GET", "/", extra_headers={"Host": "attacker.example"}
        )
        self.assertEqual(status, 421)
        self.assertNotIn(CSRF.encode(), body)

    def test_corrupt_request_record_fails_closed(self) -> None:
        self.progress["requests"]["hera"] = "corrupt"
        status, body, _ = self._request("GET", "/")
        page = body.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("Queue state could not be loaded", page)
        self.assertNotIn("Generate exactly one", page)

    def test_two_servers_share_a_cross_process_operation_lock(self) -> None:
        second_server = nai_queue_server.create_server(
            self.root, port=0, csrf_token=CSRF
        )
        second_thread = threading.Thread(
            target=second_server.serve_forever, daemon=True
        )
        second_thread.start()
        entered = threading.Event()
        release = threading.Event()
        api_calls = 0

        def locked_generate(*_args: object) -> Path:
            nonlocal api_calls
            with nai_queue_server.nai_images.operation_file_lock(self.root):
                api_calls += 1
                entered.set()
                self.assertTrue(release.wait(timeout=3))
                return self.root / "gen-nai/generated/hera.webp"

        def request_second() -> tuple[int, bytes, dict[str, str]]:
            connection = http.client.HTTPConnection(
                "127.0.0.1", second_server.server_port, timeout=3
            )
            body = urllib.parse.urlencode({"csrf": CSRF, "id": "hera"})
            connection.request(
                "POST",
                "/generate",
                body=body,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            response = connection.getresponse()
            payload = response.read()
            headers = dict(response.getheaders())
            connection.close()
            return response.status, payload, headers

        first_result: list[tuple[int, bytes, dict[str, str]]] = []
        try:
            with mock.patch.object(
                nai_queue_server.nai_images,
                "generate_one",
                side_effect=locked_generate,
            ):
                first = threading.Thread(
                    target=lambda: first_result.append(
                        self._request(
                            "POST", "/generate", {"csrf": CSRF, "id": "hera"}
                        )
                    )
                )
                first.start()
                self.assertTrue(entered.wait(timeout=2))
                second_status, _, _ = request_second()
                release.set()
                first.join(timeout=3)
            self.assertEqual(first_result[0][0], 303)
            self.assertEqual(second_status, 409)
            self.assertEqual(api_calls, 1)
        finally:
            second_server.shutdown()
            second_server.server_close()
            second_thread.join(timeout=2)

    def test_dependency_error_is_escaped_or_hidden(self) -> None:
        with mock.patch.object(
            nai_queue_server.nai_images,
            "generate_one",
            side_effect=RuntimeError('<script>alert("secret-header")</script>'),
        ):
            status, body, _ = self._request(
                "POST", "/generate", {"csrf": CSRF, "id": "hera"}
            )
        page = body.decode("utf-8")
        self.assertEqual(status, 502)
        self.assertNotIn("<script>", page)
        self.assertNotIn("secret-header", page)


if __name__ == "__main__":
    unittest.main()
