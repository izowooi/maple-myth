from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).with_name("nai_images.py")
SPEC = importlib.util.spec_from_file_location("nai_images", MODULE_PATH)
assert SPEC and SPEC.loader
nai_images = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nai_images)


class NaiImagesTests(unittest.TestCase):
    @staticmethod
    def fake_webp(width: int = 1024, height: int = 1024) -> bytes:
        payload = b"\x00\x00\x00\x00" + (width - 1).to_bytes(3, "little") + (height - 1).to_bytes(3, "little")
        chunk = b"VP8X" + len(payload).to_bytes(4, "little") + payload
        return b"RIFF" + (len(chunk) + 4).to_bytes(4, "little") + b"WEBP" + chunk

    def test_deterministic_seed_is_stable_and_retry_is_distinct(self) -> None:
        self.assertEqual(
            nai_images.deterministic_seed("zeus"),
            nai_images.deterministic_seed("zeus"),
        )
        self.assertNotEqual(
            nai_images.deterministic_seed("zeus"),
            nai_images.deterministic_seed("zeus", retry=1),
        )
        self.assertGreaterEqual(nai_images.deterministic_seed("zeus"), 1)
        self.assertLessEqual(nai_images.deterministic_seed("zeus"), 2_147_483_646)

    def test_token_loader_reads_only_named_value(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env.local"
            env_path.write_text("IGNORED=value\nPERSISTENT_API_TOKEN='secret-value'\n", encoding="utf-8")
            self.assertEqual(nai_images.load_token(env_path), "secret-value")

    def test_prompt_uses_only_safe_style_elements(self) -> None:
        brief = {
            "id": "zeus",
            "dayIndex": 1,
            "primarySubject": "Zeus, king of the Greek gods",
            "presentation": "one mature man",
            "iconicAttributes": ["branching thunderbolt", "eagle at his feet"],
            "clothing": ["white himation with gold trim"],
            "action": "raising the thunderbolt above a marble throne",
            "environment": "Mount Olympus with storm clouds and distant temples",
            "palette": "muted blue and gold palette",
            "mood": "regal and awe-inspiring",
            "styleEligible": ["regal_classical"],
        }
        positive, negative, style = nai_images.compose_prompt(brief)
        self.assertEqual(style, "regal_classical")
        self.assertIn("Zeus", positive)
        self.assertIn("thunderbolt", positive)
        self.assertIn("masterpiece", positive)
        self.assertIn("no text", positive)
        self.assertIn("bad hands", negative)
        for term in nai_images.FORBIDDEN_PROMPT_TERMS:
            self.assertNotIn(term, positive.casefold())

    def test_monster_prompt_does_not_apply_human_anatomy_negative(self) -> None:
        brief = {
            "id": "lernaean-hydra",
            "dayIndex": 10,
            "primarySubject": "the many-headed Lernaean Hydra",
            "presentation": "monster focus, no humans",
            "iconicAttributes": ["nine serpent heads", "poisonous breath"],
            "clothing": [],
            "action": "rising from the marsh",
            "environment": "the dark marsh of Lerna",
            "palette": "deep green and black palette",
            "mood": "ominous and dangerous",
            "styleEligible": ["graphic_myth"],
        }
        _, negative, _ = nai_images.compose_prompt(brief)
        self.assertNotIn("extra arms", negative)
        self.assertIn("watermark", negative)

    def test_generation_payload_is_one_image_v5(self) -> None:
        entry = {
            "prompt": "rating:general, Zeus, masterpiece, no text",
            "negativePrompt": "lowres, watermark",
            "seed": 123,
        }
        payload = nai_images.generation_payload(entry)
        self.assertEqual(payload["model"], "nai-diffusion-5-full")
        self.assertEqual(payload["action"], "generate")
        self.assertEqual(payload["parameters"]["n_samples"], 1)
        self.assertEqual(payload["parameters"]["params_version"], 4)
        self.assertEqual(payload["parameters"]["noise_schedule"], "karras")
        self.assertEqual(payload["parameters"]["image_format"], "webp")

    def test_webp_dimensions_decode_vp8x(self) -> None:
        self.assertEqual(nai_images.webp_dimensions(self.fake_webp()), (1024, 1024))

    def test_human_action_must_match_exact_figure(self) -> None:
        nai_images.validate_human_action("zeus", "GENERATE zeus")
        with self.assertRaises(nai_images.NaiToolError):
            nai_images.validate_human_action("zeus", "GENERATE ALL")

    def test_operation_file_lock_blocks_a_second_process_scope(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with nai_images.operation_file_lock(root):
                with self.assertRaises(nai_images.OperationBusyError):
                    with nai_images.operation_file_lock(root):
                        self.fail("second lock unexpectedly succeeded")

    def test_post_balance_failure_preserves_generated_result_and_sidecar(self) -> None:
        entry = {
            "id": "zeus",
            "dayIndex": 1,
            "asset": "zeus.webp",
            "prompt": "rating:general, Zeus, masterpiece, no text",
            "negativePrompt": "lowres, watermark",
            "stylePreset": "regal_classical",
            "sourcePromptIndexes": [1],
            "seed": 123,
        }
        plan = {"entries": [entry], "parameters": nai_images.expected_plan_parameters()}
        progress = {
            "schemaVersion": 1,
            "generationVersion": nai_images.GENERATION_VERSION,
            "requests": {},
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                mock.patch.object(nai_images, "load_plan", return_value=plan),
                mock.patch.object(nai_images, "load_progress", return_value=progress),
                mock.patch.object(nai_images, "load_token", return_value="token"),
                mock.patch.object(
                    nai_images,
                    "check_auth_and_model",
                    return_value={"totalAnlas": 100, "active": False, "tier": 0},
                ),
                mock.patch.object(
                    nai_images,
                    "api_request",
                    return_value=(b"response", "application/json", 201),
                ),
                mock.patch.object(
                    nai_images,
                    "extract_generated_image",
                    return_value=(self.fake_webp(), 123),
                ),
                mock.patch.object(
                    nai_images,
                    "subscription_balance",
                    side_effect=nai_images.NaiToolError("balance unavailable"),
                ),
            ):
                output = nai_images.generate_one(root, "zeus", "canary", "GENERATE zeus")
            self.assertTrue(output.is_file())
            sidecar = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
            ledger = json.loads(
                (root / "gen-nai" / "progress.json").read_text(encoding="utf-8")
            )
            self.assertIsNone(sidecar["anlasAfter"])
            self.assertIn("postBalanceError", sidecar)
            self.assertEqual(ledger["requests"]["zeus"]["status"], "generated")

    def test_promotion_missing_progress_fails_before_canonical_write(self) -> None:
        entry = {"id": "zeus", "dayIndex": 1, "asset": "zeus.webp"}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with (
                mock.patch.object(nai_images, "load_plan", return_value={"entries": [entry]}),
                mock.patch.object(
                    nai_images,
                    "load_progress",
                    return_value={"requests": {}},
                ),
            ):
                with self.assertRaises(nai_images.NaiToolError):
                    nai_images.promote_one(root, "zeus", "canary")
            self.assertFalse(
                (root / "shared" / "app-assets" / "images" / "zeus.webp").exists()
            )

    def test_reconcile_recovers_image_only_requesting_state(self) -> None:
        entry = {
            "id": "zeus",
            "dayIndex": 1,
            "asset": "zeus.webp",
            "prompt": "rating:general, Zeus, masterpiece, no text",
            "negativePrompt": "lowres, watermark",
            "stylePreset": "regal_classical",
            "sourcePromptIndexes": [1],
            "seed": 123,
        }
        plan = {"entries": [entry], "parameters": nai_images.expected_plan_parameters()}
        progress = {
            "schemaVersion": 1,
            "generationVersion": nai_images.GENERATION_VERSION,
            "requests": {
                "zeus": {
                    "id": "zeus",
                    "kind": "canary",
                    "status": "requesting",
                    "anlasBefore": 100,
                }
            },
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "gen-nai" / "canary" / "zeus.webp"
            output.parent.mkdir(parents=True)
            output.write_bytes(self.fake_webp())
            with (
                mock.patch.object(nai_images, "load_plan", return_value=plan),
                mock.patch.object(nai_images, "load_progress", return_value=progress),
            ):
                reconciled = nai_images.reconcile_one(root, "zeus")
            self.assertEqual(reconciled, output)
            sidecar = json.loads(output.with_suffix(".json").read_text(encoding="utf-8"))
            ledger = json.loads(
                (root / "gen-nai" / "progress.json").read_text(encoding="utf-8")
            )
            self.assertTrue(sidecar["balanceReconciliationRequired"])
            self.assertEqual(ledger["requests"]["zeus"]["status"], "generated")

    def test_extract_json_image_requires_exactly_one_image(self) -> None:
        raw = json.dumps(
            {"images": [{"image": "UklGRggAAABXRUJQ", "index": 0, "seed": 123}]}
        ).encode()
        image, seed = nai_images.extract_generated_image(raw, "application/json")
        self.assertEqual(image, b"RIFF\x08\x00\x00\x00WEBP")
        self.assertEqual(seed, 123)


if __name__ == "__main__":
    unittest.main()
