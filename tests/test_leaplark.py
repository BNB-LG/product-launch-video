"""Offline LeapLark contract tests. Replace every network interface and secret source."""

import contextlib
from base64 import b64decode
from email.utils import formatdate
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills" / "product-launch-video" / "scripts")
)
import leaplark as ll


class Response(io.BytesIO):
    def __init__(self, value, status=200, retry_after="7"):
        super().__init__(value if isinstance(value, bytes) else json.dumps(value).encode())
        self.status = status
        self.retry_after = retry_after

    def getheader(self, name):
        return self.retry_after if name == "Retry-After" else None


class TestLeapLark(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.clip = cls.root / "test.mp4"
        cls.decoder = shutil.which("ffmpeg") and shutil.which("ffprobe")
        if cls.decoder:
            subprocess.run(
                [
                    shutil.which("ffmpeg"),
                    "-nostdin",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=c=blue:s=864x496:d=4:r=24",
                    "-threads",
                    "1",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
                    str(cls.clip),
                ],
                check=True,
                timeout=30,
                env={},
            )

    def setUp(self):
        self.folder = self.root / self._testMethodName
        self.prompt = "A white ceramic vessel lit by a moving blue light"
        self.args = ["--prompt", self.prompt]
        self.resume = ["--resume", "--out", str(self.folder)]
        self.events, self.polls, self.behavior = [], 0, "ok"
        self.fake = "OFFLINE_TEST_VALUE"
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        enter = self.stack.enter_context
        enter(patch.object(ll.os, "environ", {"LEAPLARK_API_KEY": self.fake}))
        # The standalone build has no trusted approval/billing adapter. Only this
        # synthetic authority enables the legacy mock lifecycle, never a real POST.
        self.authority = enter(
            patch.object(ll, "verified_spending_authority", side_effect=self.controls)
        )
        self.public = enter(patch.object(ll, "public", side_effect=self.catalog))
        self.http = enter(patch.object(ll.http.client, "HTTPSConnection", side_effect=self.connect))
        self.sleep = enter(patch.object(ll, "sleep"))
        real_which = shutil.which
        enter(patch.object(ll.shutil, "which", side_effect=lambda name: real_which(name) or name))
        if not self.decoder:
            enter(patch.object(ll, "verify", return_value={"sha256": "fixture"}))
        self.prompt_file = self.root / "prompt.txt"
        self.prompt_file.write_text(self.prompt, encoding="utf-8")
        self.brief = self.root / "brief.json"
        self.brief.write_text(json.dumps({"shots": [{"type": "reveal"}]}))
        self.board = self.root / "storyboard.png"
        self.board.write_bytes(
            b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
            )
        )
        self.inputs = [
            "--prompt-file",
            str(self.prompt_file),
            "--brief",
            str(self.brief),
            "--storyboard",
            str(self.board),
            "--out",
            str(self.folder),
        ]
        self.scope = self.inputs + ["--budget-usd", "0.10"]

    def prepare(self, args=None):
        args = self.scope if args is None else args
        digest = json.loads(self.call(["--check-price"] + args))["approval_sha256"]
        self.public.reset_mock()
        return args + [
            "--execute",
            "--approve-sha256",
            digest,
            "--available-usd",
            "1",
            "--confirm-authorized",
        ]

    @property
    def live(self):
        if not hasattr(self, "_live"):
            self._live = self.prepare()
        return self._live

    def call(self, args, code=0):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            result = ll.main(args)
        text = stream.getvalue()
        self.assertEqual(result, code, text)
        artifacts = "".join(p.read_text() for p in self.folder.glob("*.json"))
        for sensitive in (self.fake, self.prompt, "private-result"):
            self.assertNotIn(sensitive, text + artifacts)
        return text

    def catalog(self, path):
        if path == ll.PUBLIC[0]:
            endpoints = [
                dict(method=m, path=p, urlTemplate="https://api.leaplark.ai" + p)
                for m, p in [("POST", ll.CREATE), ("GET", ll.CREATE + "/{task_id}"), ("GET", ll.CONTENT)]
            ]
            endpoints[0]["request"] = {
                "parameters": [{"name": v} for v in (*ll.SPEC, "content")],
                "body": dict(**ll.SPEC, content=[dict(type="text", text="a radio")]),
            }
            endpoints[1]["response"] = {
                "example": dict(
                    model=ll.MODEL,
                    billing_meter="output_tokens",
                    usage_status="reported",
                    requested_media=dict(duration_seconds=4, resolution="480p", ratio="16:9"),
                    usage={"completion_tokens": 40600 if self.behavior == "new_usage" else 40594},
                )
            }
            return {
                "modelApi": {"origin": "https://api.leaplark.ai"},
                "modelProfiles": {ll.MODEL: {"endpoints": endpoints}},
            }
        if path == ll.PUBLIC[1]:
            return {
                "data": {
                    "models": [
                        dict(
                            id=ll.MODEL, available=True, endpoints=[dict(method="POST", path=ll.CREATE)]
                        )
                    ]
                }
            }
        self.assertEqual(path, ll.PUBLIC[2])
        rate = dict(
            unit="second" if self.behavior == "new_unit" else "token",
            input=0,
            amount=0,
            output={"expensive": "4", "small_change": "1.51", "cheaper": "1.50"}.get(
                self.behavior, "1.5065986742572508"
            ),
        )
        item = dict(spec="480p/text_to_video", rate=rate)
        offer = dict(
            available=True,
            version=277,
            currency="EUR" if self.behavior == "new_currency" else "USD",
            options=[item],
            refresh_at=0 if self.behavior == "stale" else int(ll.time.time()) + 600,
        )
        return {"data": [dict(model_name=ll.MODEL, customer_quote=offer)]}

    def controls(self, scope, body):
        return dict(
            approval_sha256=ll.fingerprint(scope),
            provider_enforced=True,
            available_usd="1",
            max_charge_usd=scope["budget_usd"],
            expires_at=scope["expires_at"],
        )

    def connect(self, host, timeout, *, context):
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ll.ssl.CERT_REQUIRED)
        self.assertEqual(host, "api.leaplark.ai")
        test = self

        class Local:
            def request(self, method, path, body, headers):
                test.assertEqual(headers["Authorization"], "Bearer " + test.fake)
                test.events.append((method, path))
                self.response = test.dispatch(method, path, body, headers)

            def getresponse(self):
                return self.response

            def close(self):
                pass

        return Local()

    def dispatch(self, method, path, body, headers):
        mode = self.behavior
        if path == "/v1/models":
            return Response({"data": [] if mode == "denied" else [{"id": ll.MODEL}]})
        if method == "POST":
            self.assertEqual(path, ll.CREATE)
            self.assertEqual(
                json.loads(body), dict(**ll.SPEC, content=[dict(type="text", text=self.prompt)])
            )
            intent = self.read("intent")
            self.assertEqual(headers["Idempotency-Key"], intent["idempotency_key"])
            if mode == "lost":
                raise TimeoutError(self.fake)
            if mode == "create_429":
                return Response({"error": self.fake}, 429)
            if mode in ("balance", "redirect"):
                return Response({}, 402 if mode == "balance" else 307)
            return Response({"id": "../other" if mode == "bad_id" else "task_1"}, 202)
        self.assertEqual(method, "GET")
        if path == "/v1/videos/task_1/content":
            if mode == "download_429":
                return Response(b"private-result", 429, formatdate(ll.time.time() + 43, usegmt=True))
            if mode == "moved":
                return Response(b"", 302)
            if mode == "invalid":
                return Response(b"invalid")
            return Response(self.clip.read_bytes() if self.decoder else b"fixture")
        self.assertEqual(path, ll.CREATE + "/task_1")
        self.polls += 1
        if mode == "poll_429":
            return Response({"error": self.fake}, 429, "43")
        if mode == "pause":
            raise TimeoutError("private-result")
        if mode == "fail":
            return Response(dict(id="task_1", status="failed", refund_status="pending", error=self.fake))
        return Response(
            dict(
                id="task_2" if mode == "wrong_task" else "task_1",
                status="completed",
                usage_status="pending" if self.polls == 1 else "reported",
                usage={"completion_tokens": 41100},
                video_url="private-result",
                cost_usd=999,
            )
        )

    def read(self, name="receipt"):
        return json.loads((self.folder / (name + ".json")).read_bytes())

    def posts(self):
        return sum(m == "POST" for m, _ in self.events)

    def test_independent_charge_evidence(self):
        args = self.live
        scope = self.read("quote")
        scope.pop("approval_sha256")
        evidence = self.controls(scope, b"")
        for changes in (
            {"provider_enforced": False},
            {"max_charge_usd": "0.11"},
            {"max_charge_usd": "0.001"},
            {"available_usd": "0.01"},
            {"approval_sha256": "a" * 64},
            {"expires_at": 0},
        ):
            self.authority.side_effect = None
            self.authority.return_value = {**evidence, **changes}
            self.call(args, 1)
            self.http.assert_not_called()
        self.authority.side_effect = [evidence, None]
        self.call(args, 1)
        self.assertEqual(self.posts(), 0)
        self.assertFalse((self.folder / "intent.json").exists())

    def test_offline_and_quote(self):
        self.assertFalse(json.loads(self.call(self.args))["submitted"])
        self.public.assert_not_called()
        q = json.loads(self.call(["--check-price"]))
        self.assertEqual(q["estimate_usd"], "0.061159")
        self.assertIsNone(q["net_settled_usd"])
        self.http.assert_not_called()
        self.assertFalse(self.folder.exists())

    def seconds_catalog(self):
        docs, catalog, offers = map(self.catalog, ll.PUBLIC)
        offer = offers["data"][0]["customer_quote"]
        rate = dict(unit="second", input=0, output=0, amount="0.01345838984701708")
        exact = dict(spec="480p/text_to_video", rate=rate, active_tariff=0)
        other = dict(spec="480p/image_to_video", rate=dict(rate, amount=7), active_tariff=1)
        offer.update(
            billing_unit="token",
            estimated_from_tokens=True,
            active_tariff=1,
            base_rate=other["rate"],
            rate=other["rate"],
            options=[other, exact],
            tariffs=[dict(exact), dict(other)],
        )
        inputs = dict(zip(ll.PUBLIC, [docs, catalog, offers]))
        self.public.side_effect = inputs.__getitem__
        return docs, catalog, offer

    def test_seconds_are_a_display_estimate_only(self):
        docs, _, _ = self.seconds_catalog()
        sample = docs["modelProfiles"][ll.MODEL]["endpoints"][1]["response"]["example"]
        del sample["usage"]  # seconds do not require or multiply by example tokens
        q = json.loads(self.call(["--check-price"]))
        self.assertEqual(q["option_spec"], "480p/text_to_video")
        self.assertEqual(q["unit"], "second")
        self.assertEqual(q["usd_per_second"], "0.01345838984701708")
        self.assertEqual(q["estimate_usd"], "0.053834")
        self.assertEqual(q["billing_unit"], "token")
        self.assertTrue(q["estimated_from_tokens"])
        self.assertEqual(q["quote_version"], 277)
        self.assertLess(q["checked_at"] + 45, q["refresh_at"])
        for field in ("example_tokens", "usd_per_million", "net_settled_usd"):
            self.assertIsNone(q[field])
        for field in ("submitted", "hard_limit_verified", "settlement_verified"):
            self.assertIs(q[field], False)
        self.http.assert_not_called()
        self.assertFalse(self.folder.exists())

    def test_seconds_review_cannot_enable_payment(self):
        self.seconds_catalog()
        self.authority.side_effect = None
        self.authority.return_value = None
        with patch.object(ll, "credential", side_effect=AssertionError) as credential:
            args = self.prepare()
            self.assertEqual(self.read("quote")["unit"], "second")
            self.assertIn("No new order", self.call(args, 1))
            credential.assert_not_called()
        self.http.assert_not_called()
        self.assertEqual([x.name for x in self.folder.iterdir()], ["quote.json"])

    def test_seconds_bad_data_preserves_brief_and_rejects_scoped_quote(self):
        before = self.brief.read_bytes()
        for field, value in (
            ("currency", "EUR"),
            ("version", None),
            ("available", False),
            ("refresh_at", 0),
            ("billing_unit", "frames"),
            ("estimated_from_tokens", False),
        ):
            with self.subTest(field=field):
                _, _, offer = self.seconds_catalog()
                offer[field] = value
                self.call(["--check-price", *self.scope], 1)
        self.assertEqual(self.brief.read_bytes(), before)
        self.assertFalse((self.folder / "quote.json").exists())
        self.http.assert_not_called()

    def test_seconds_mismatched_route_or_tariff_does_not_fall_back(self):
        docs, _, offer = self.seconds_catalog()
        offer["options"][1]["active_tariff"] = 1
        self.assertIn("tariff", self.call(["--check-price"], 1))
        offer["options"][1]["active_tariff"] = 0
        endpoints = docs["modelProfiles"][ll.MODEL]["endpoints"]
        endpoints[2]["urlTemplate"] = "https://example.invalid/"
        self.assertIn("Route changed", self.call(["--check-price"], 1))
        self.http.assert_not_called()

    def test_missing_credential(self):
        ll.os.environ.clear()
        self.call(self.live, 1)
        self.http.assert_not_called()
        self.public.assert_not_called()

    def test_consent_spec_and_balance(self):
        self.call(self.live[:-1], 1)
        self.prompt_file.write_text("Changed scene")
        self.call(self.live, 1)
        self.prompt_file.write_text(self.prompt)
        self.call(self.live[:-2] + ["0.01", "--confirm-authorized"], 1)
        self.call(self.live[:-2] + ["0", "--confirm-authorized"], 1)
        self.call(self.live[:-3] + ["--confirm-authorized"], 1)
        self.call(self.live + ["--budget-usd", "NaN"], 1)
        self.assertFalse(self.events)

    def test_no_scope_no_submission(self):
        preview = json.loads(self.call(self.inputs[:-2]))
        self.assertEqual(preview["generation_cost_usd"], "0")
        self.assertNotIn("approval_sha256", preview)
        self.call(
            self.scope
            + [
                "--execute",
                "--confirm-authorized",
                "--approve-sha256",
                preview["request_sha256"],
                "--available-usd",
                "1",
            ],
            1,
        )
        for option in ("--brief", "--storyboard", "--prompt-file", "--budget-usd"):
            args = self.scope.copy()
            i = args.index(option)
            del args[i : i + 2]
            self.call(["--check-price"] + args, 1)
        self.public.assert_not_called()
        self.http.assert_not_called()
        self.assertFalse(self.folder.exists())

    def test_scope_binds_project_budget_and_job(self):
        args = self.live
        scope = self.read("quote")
        self.assertEqual(scope["quantity"], 1)
        self.assertEqual(scope["unit"], "million_output_tokens")
        self.assertEqual(scope["currency"], "USD")
        self.assertNotEqual(scope["request_sha256"], scope["approval_sha256"])
        for option, value in (("--budget-usd", "0.11"), ("--approve-sha256", scope["request_sha256"])):
            changed = args.copy()
            changed[changed.index(option) + 1] = value
            self.call(changed, 1)
        for path in (self.brief, self.board, self.prompt_file):
            data = path.read_bytes()
            path.write_bytes(data + b" ")
            self.call(args, 1)
            path.write_bytes(data)
        other = self.root / "copied-job"
        shutil.copytree(self.folder, other)
        self.call([str(other) if item == str(self.folder) else item for item in args], 1)
        self.call(args + ["--authorization-source", "inline-budget"], 1)
        self.http.assert_not_called()
        self.public.assert_not_called()

    def test_quote_integrity_and_expiry(self):
        args = self.live
        scope = self.read("quote")
        with patch.object(ll.time, "time", return_value=scope["expires_at"]):
            self.call(args, 1)
        for key, value in (
            ("model", "other"),
            ("duration", 5),
            ("resolution", "720p"),
            ("quantity", 2),
            ("currency", "EUR"),
            ("usd_per_million", "5"),
        ):
            (self.folder / "quote.json").write_text(json.dumps({**scope, key: value}))
            self.call(args, 1)
        self.http.assert_not_called()
        self.public.assert_not_called()

    def test_inline_budget(self):
        args = self.prepare(self.scope + ["--authorization-source", "inline-budget"])
        self.assertEqual(self.read("quote")["cap_source"], "explicit")
        self.call(args[:-1], 1)
        self.http.assert_not_called()
        self.call(args)
        self.assertEqual(self.posts(), 1)
        self.assertEqual(self.read("intent")["authorization_source"], "inline-budget")

    def test_model_only_price_spike_stays_offline(self):
        self.behavior = "expensive"
        self.call(
            [
                "--check-price",
                *self.inputs,
                "--authorization-source",
                "inline-model",
                "--requested-model",
                ll.MODEL,
            ],
            1,
        )
        self.assertFalse((self.folder / "quote.json").exists())
        self.http.assert_not_called()

    def test_review_with_no_inline_consent_never_submits(self):
        result = json.loads(self.call(["--check-price", *self.scope]))
        self.assertEqual(result["mode"], "awaiting_human_approval")
        self.assertFalse(result["submitted"])
        self.assertEqual(self.posts(), 0)

    def test_inline_named_model_ceiling(self):
        args = self.prepare(
            self.inputs + ["--authorization-source", "inline-model", "--requested-model", ll.MODEL]
        )
        scope = self.read("quote")
        self.assertEqual(scope["budget_usd"], scope["estimate_usd"])
        self.call(args + ["--budget-usd", "0.10"], 1)
        self.call(args[:-1], 1)
        self.http.assert_not_called()
        self.behavior = "small_change"
        self.call(args, 1)
        self.assertEqual(self.posts(), 0)
        self.behavior = "ok"
        self.call(args)
        self.assertEqual(self.posts(), 1)
        self.assertEqual(self.read("intent")["cap_source"], "one_shot_estimate")

    def test_inline_rejects_missing_or_unsupported_scope(self):
        for flags in (
            ["inline-budget"],
            ["inline-model"],
            ["inline-model", "--requested-model", "other"],
            ["interest"],
        ):
            self.call(["--check-price", *self.inputs, "--authorization-source", *flags], 1)
        self.public.assert_not_called()
        self.http.assert_not_called()

    def test_too_small_budget_blocks_review(self):
        self.call(["--check-price", *self.inputs, "--budget-usd", "0.01"], 1)
        self.http.assert_not_called()
        self.assertFalse((self.folder / "quote.json").exists())

    def test_model_or_rate(self):
        args = self.live
        for mode in (
            "denied",
            "expensive",
            "stale",
            "new_unit",
            "new_currency",
            "small_change",
            "cheaper",
            "new_usage",
        ):
            self.behavior = mode
            self.call(args, 1)
        self.assertEqual(self.posts(), 0)

    def test_success_and_same_job(self):
        self.call(self.live)
        receipt = self.read()
        self.assertEqual(receipt["state"], "complete")
        self.assertEqual(receipt["usage_tokens"], 41100)
        self.assertEqual(receipt["usage_estimate_usd"], ll.estimate(41100, "1.5065986742572508"))
        self.assertIsNone(receipt["net_settled_usd"])
        self.assertEqual(self.polls, 2)
        self.assertTrue(all(c.args[0] > 5 for c in self.sleep.call_args_list))
        if self.decoder:
            self.assertEqual(receipt["media"]["frames"], 96)
        count = len(self.events)
        self.call(self.live, 1)
        self.call(self.resume)
        self.assertEqual(len(self.events), count)
        self.assertEqual(self.posts(), 1)

    def rejected(self, mode):
        args = self.live
        self.behavior = mode
        self.call(args, 1)
        self.assertTrue((self.folder / "intent.json").exists())
        self.call(self.live, 1)
        self.call(self.resume, 1)
        self.assertEqual(self.posts(), 1)

    def test_lost_response(self):
        self.rejected("lost")

    def test_create_429_never_retries(self):
        self.rejected("create_429")
        self.assertFalse((self.folder / "task.json").exists())
        self.assertEqual(self.polls, 0)

    def check_cooldown(self, mode, state):
        now = 1800000000
        self.behavior = mode
        with patch.object(ll.time, "time", return_value=now):
            self.assertIn("43 seconds", self.call(self.live, 1))
            self.assertEqual(self.read()["state"], state)
            self.assertEqual(self.read()["poll_after"], now + 43)
            self.assertFalse((self.folder / "visual.mp4").exists())
            count = len(self.events)
            self.behavior = "ok"
            self.assertIn("43 seconds", self.call(self.resume + ["--wait-seconds", "10"], 1))
            self.assertEqual(len(self.events), count)
        with patch.object(ll.time, "time", return_value=now + 43):
            self.call(self.resume)
        self.assertEqual(self.posts(), 1)
        self.assertEqual(self.polls, 2)
        self.assertEqual(self.read()["task_id"], "task_1")
        self.assertEqual(self.read()["state"], "complete")

    def test_poll_429_persists_cooldown(self):
        self.check_cooldown("poll_429", "submitted")

    def test_download_429_persists_cooldown(self):
        self.check_cooldown("download_429", "ready")

    def test_retry_after_defaults_and_minimum(self):
        for header in (None, "private-result"):
            self.assertEqual(ll.retry_delay(Response({}, 429, header)), 60)
        self.assertEqual(ll.retry_delay(Response({}, 429, "2")), 5)
        self.assertEqual(ll.retry_delay(Response({}, 200, None)), 5)

    def test_create_redirect(self):
        self.rejected("redirect")

    def test_balance_rejected(self):
        self.rejected("balance")

    def test_bad_id(self):
        self.rejected("bad_id")

    def test_wrong_task(self):
        self.rejected("wrong_task")

    def test_download_redirect(self):
        self.rejected("moved")

    def test_failed_no_retry(self):
        self.rejected("fail")
        self.assertEqual(self.read()["refund_status"], "pending")
        self.assertEqual(self.polls, 1)

    def test_poll_recovery(self):
        self.behavior = "pause"
        self.call(self.live, 1)
        self.behavior = "ok"
        self.call(self.resume)
        self.assertEqual(self.posts(), 1)
        self.assertEqual(self.read()["task_id"], "task_1")

    def test_invalid_media(self):
        if not self.decoder:
            self.skipTest("Requires local FFmpeg and ffprobe")
        self.rejected("invalid")
        self.assertFalse((self.folder / "visual.mp4").exists())

    def test_deadline_pauses_without_reposting(self):
        self.call(self.live + ["--wait-seconds", "1"], 1)
        self.assertTrue((self.folder / "task.json").exists())
        self.assertEqual(self.polls, 0)
        self.call(self.resume)
        self.assertEqual(self.posts(), 1)

    def test_existing_unverified_file_rejected(self):
        self.behavior = "moved"
        self.call(self.live, 1)
        (self.folder / "visual.mp4").write_bytes(self.clip.read_bytes() if self.decoder else b"fixture")
        self.call(self.resume, 1)
        self.assertEqual(self.posts(), 1)

    def test_receipt_mismatch(self):
        self.behavior = "fail"
        self.call(self.live, 1)
        receipt = self.read()
        receipt.update(task_id="task_2", state="ready")
        (self.folder / "receipt.json").write_text(json.dumps(receipt))
        count = len(self.events)
        self.call(self.resume, 1)
        self.assertEqual(len(self.events), count)

    def test_prompt_file_preview(self):
        path = self.root / "shot.txt"
        path.write_text(self.prompt, encoding="utf-8")
        by_file = self.call(["--prompt-file", str(path)])
        self.assertEqual(by_file, self.call(self.args))
        self.http.assert_not_called()
        self.public.assert_not_called()

    def test_resume_without_original(self):
        self.call(self.resume, 1)
        self.assertFalse(self.folder.exists())
        self.http.assert_not_called()


if __name__ == "__main__":
    unittest.main()
