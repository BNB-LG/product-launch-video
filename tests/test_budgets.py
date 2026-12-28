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
