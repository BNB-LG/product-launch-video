"""Offline catalog fixtures for the read-only comparison command."""

import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills" / "product-launch-video" / "scripts")
)
import budgets as b


class TestBudget(unittest.TestCase):
    def setUp(self):
        self.docs = {"modelApi": {"origin": "https://api.leaplark.ai"}, "modelProfiles": {}}
        self.models = []
        self.prices = []
        for name in b.MODELS:
            body = dict(model=name, duration=4, ratio="16:9")
            if name == "seedance-2.0":
                body.update(prompt="a radio", size="480p")
            else:
                body.update(content=[{"type": "text", "text": "a radio"}], resolution="480p")
            sample = dict(
                model=name,
                requested_media=dict(b.SPEC),
                billing_meter="output_tokens",
                usage_status="reported",
                usage={"completion_tokens": 38830 if "2.5" in name else 40594},
            )
            self.docs["modelProfiles"][name] = dict(
                endpoints=[
                    dict(method="POST", path=b.ll.CREATE, request=dict(body=body)),
                    dict(method="GET", path=b.ll.CREATE + "/{task_id}", response=dict(example=sample)),
                ]
            )
            self.models.append(
                dict(id=name, available=True, endpoints=[dict(method="POST", path=b.ll.CREATE)])
            )
            rate = dict(unit="token", input=0, amount=0, output="1.5" if name == b.ll.MODEL else "3")
            self.prices.append(
                dict(
                    model_name=name,
                    customer_quote=dict(
                        currency="USD",
                        version=277,
                        available=True,
                        refresh_at=4102444800,
                        options=[dict(spec="480p/text_to_video", rate=rate)],
                    ),
                )
            )
        self.get = self.enterContext(
            patch.object(
                b.ll,
                "public",
                side_effect=[self.docs, dict(data=dict(models=self.models)), dict(data=self.prices)],
            )
        )
        for key in ("credential", "request"):
            mock = self.enterContext(patch.object(b.ll, key, side_effect=AssertionError))
            self.addCleanup(mock.assert_not_called)

    def invoke(self, *args, code=0):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            self.assertEqual(b.main(args), code)
        return stream.getvalue()

    def test_local_by_default(self):
        result = json.loads(self.invoke("--budget-usd", "0"))
        self.assertEqual(result["models"], [])
        self.assertEqual([i["generation_cost_usd"] for i in result["free_routes"]], ["0", "0"])
        self.invoke("--execute", code=1)
        self.invoke("--check-price", "--budget-usd", "-1", code=1)
        self.get.assert_not_called()

    def test_usage_budget_and_routes(self):
        result = json.loads(self.invoke("--check-price", "--budget-usd", "0.060891"))
        self.assertEqual([c.args[0] for c in self.get.call_args_list], list(b.ll.PUBLIC))
        self.assertFalse(result["submitted"])
        rows = result["models"]
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0]["model"], b.ll.MODEL)
        self.assertEqual(rows[0]["estimate_usd"], "0.060891")
        self.assertTrue(rows[0]["within_budget"])
        self.assertTrue(
            all(r["adapter"] == "comparison_only" and not r["within_budget"] for r in rows[1:])
        )
        self.assertEqual(rows[1]["estimate_usd"], "0.116490")
        self.assertEqual(rows[-1]["estimate_usd"], "0.121782")

    def test_missing_stale_and_incompatible(self):
        self.models[0]["available"] = False
        self.prices[1]["customer_quote"]["refresh_at"] = 0
        self.prices[2]["customer_quote"]["currency"] = "EUR"
        self.prices[3]["customer_quote"]["options"][0]["rate"]["unit"] = "second"
        del self.docs["modelProfiles"][b.MODELS[-1]]
        result = json.loads(self.invoke("--check-price", code=1))
        self.assertEqual(result["models"], [])
        self.assertEqual(result["excluded"], list(b.MODELS))
        self.assertEqual(list(result["excluded_reasons"]), list(b.MODELS))

    def test_mixed_units_compare_totals_including_budget_boundary(self):
        offer = self.prices[2]["customer_quote"]
        offer.update(billing_unit="token", estimated_from_tokens=True)
        offer["options"][0]["rate"] = dict(
            unit="second", input=0, output=0, amount="0.01345838984701708"
        )
        self.prices[1]["customer_quote"]["options"][0]["rate"] = dict(
            unit="second", input=0, output=0, amount="0.025000000001"
        )
        result = json.loads(self.invoke("--check-price", "--budget-usd", "0.10"))
        mini, fast, other = result["models"][:3]
        self.assertEqual((mini["estimate_usd"], mini["within_budget"]), ("0.053834", True))
        self.assertEqual((fast["estimate_usd"], fast["within_budget"]), ("0.100001", False))
        self.assertEqual((other["option_unit"], other["estimate_usd"]), ("token", "0.116490"))
        self.assertEqual(other["example_tokens"], 38830)
        self.assertTrue(all(r["net_settled_usd"] is None for r in result["models"]))
        self.assertFalse(result["submitted"])

    def test_missing_wrong_or_ambiguous_exact_option(self):
        quotes = [p["customer_quote"] for p in self.prices]
        quotes[0]["options"] = []
        quotes[1]["options"][0]["spec"] = "480p/image_to_video"
        quotes[2]["options"][0]["spec"] = "720p/text_to_video"
        quotes[3]["options"] *= 2
        quotes[4]["options"][0]["rate"]["unit"] = "minute"
        result = json.loads(self.invoke("--check-price", code=1))
        self.assertEqual(result["excluded"], list(b.MODELS))
        self.assertIn("unsupported", result["excluded_reasons"][b.MODELS[4]])
        self.assertEqual(len(result["free_routes"]), 2)

    def test_tokens_require_reported_usage_for_same_model_input_and_spec(self):
        endpoints = [self.docs["modelProfiles"][n]["endpoints"] for n in b.MODELS]
        samples = [e[1]["response"]["example"] for e in endpoints]
        samples[0]["usage_status"] = "pending"
        samples[1]["usage"]["completion_tokens"] = True
        samples[2]["requested_media"]["ratio"] = "9:16"
        samples[3]["model"] = b.ll.MODEL
        endpoints[4][0]["request"]["body"]["content"][0]["type"] = "image"
        self.assertEqual(json.loads(self.invoke("--check-price", code=1))["models"], [])

    def test_expiry_margin_versions_and_zero_budget(self):
        quotes = [p["customer_quote"] for p in self.prices]
        quotes[0]["refresh_at"] = 2045
        quotes[1]["refresh_at"] = 2046
        del quotes[2]["version"]
        quotes[3]["version"] = True
        quotes[4]["refresh_at"] = 4102444800000
        with patch.object(b.time, "time", return_value=2000):
            result = json.loads(self.invoke("--check-price", "--budget-usd", "0"))
        (valid,) = result["models"]
        self.assertEqual(valid["model"], b.MODELS[1])
        self.assertEqual(valid["checked_at"], result["checked_at"])
        self.assertFalse(valid["within_budget"])

    def test_nonpositive_missing_or_mixed_rates(self):
        rates = [p["customer_quote"]["options"][0]["rate"] for p in self.prices]
        rates[0]["output"] = 0
        rates[1]["output"] = "NaN"
        rates[2]["input"] = False
        rates[3]["cache_write"] = 1
        rates[4].update(unit="second", output=0)
        del rates[4]["amount"]
        self.assertEqual(json.loads(self.invoke("--check-price", code=1))["models"], [])

    def test_conflicting_sources_do_not_invent_a_quote(self):
        quotes = [p["customer_quote"] for p in self.prices]
        quotes[0]["checked_at"] = 1
        quotes[1]["checked_at"] = 3000
        quotes[2]["options"][0]["currency"] = "EUR"
        self.docs["modelProfiles"][b.MODELS[3]]["endpoints"][0]["request"]["body"]["image_url"] = "x"
        self.prices.append(self.prices[-1])
        with patch.object(b.time, "time", return_value=2000):
            result = json.loads(self.invoke("--check-price", code=1))
        self.assertEqual(result["excluded"], list(b.MODELS))
        self.assertEqual(len(result["excluded_reasons"]), len(b.MODELS))
