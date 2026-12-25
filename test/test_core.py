import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

# Add repository root to import path
repo_root = Path(__file__).resolve().parents[1]
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from src.core import evaluate, allowed_actions  # noqa: E402


class CoreEvalTests(unittest.TestCase):
    def test_allowed_actions(self):
        self.assertCountEqual(allowed_actions("station_system"), ["checkin", "account_read"])
        self.assertCountEqual(allowed_actions("inference_key"), ["inference"])
        self.assertEqual(allowed_actions("unknown"), [])

    def test_all_ok(self):
        credentials = [
            {"name": "c1", "role": "station_system", "shape": "opaque"},
            {"name": "c2", "role": "inference_key", "shape": "sk_prefixed"},
        ]
        planned = [
            {"credential": "c1", "action": "checkin"},
            {"credential": "c2", "action": "inference"},
        ]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "ok")
        self.assertFalse(res["issues"])

    def test_shape_warning(self):
        credentials = [
            {"name": "c1", "role": "station_system", "shape": "sk_prefixed"},
        ]
        planned = [{"credential": "c1", "action": "checkin"}]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "warn")
        self.assertEqual(len(res["issues"]), 1)
        self.assertEqual(res["issues"][0]["kind"], "warning")

    def test_unknown_role_blocked(self):
        credentials = [
            {"name": "c1", "role": "mystery", "shape": "opaque"},
        ]
        planned = [{"credential": "c1", "action": "checkin"}]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "blocked")
        self.assertEqual(res["issues"][0]["kind"], "blocked")

    def test_action_not_allowed(self):
        credentials = [
            {"name": "c1", "role": "station_system", "shape": "opaque"},
        ]
        planned = [{"credential": "c1", "action": "inference"}]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "blocked")
        self.assertIn("not allowed", res["issues"][0]["detail"])

    def test_missing_credential(self):
        credentials = []
        planned = [{"credential": "missing", "action": "checkin"}]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "blocked")
        self.assertIn("not found", res["issues"][0]["detail"])

    def test_unknown_action(self):
        credentials = [
            {"name": "c1", "role": "station_system", "shape": "opaque"},
        ]
        planned = [{"credential": "c1", "action": "fly"}]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "blocked")
        self.assertIn("unknown action", res["issues"][0]["detail"])

    def test_mixed_issues(self):
        credentials = [
            {"name": "c1", "role": "station_system", "shape": "sk_prefixed"},
            {"name": "c2", "role": "inference_key", "shape": "opaque"},
            {"name": "c3", "role": "unknown", "shape": "opaque"},
        ]
        planned = [
            {"credential": "c1", "action": "checkin"},
            {"credential": "c2", "action": "inference"},
            {"credential": "c3", "action": "account_read"},
            {"credential": "c2", "action": "checkin"},
        ]
        res = evaluate(credentials, planned)
        self.assertEqual(res["verdict"], "blocked")
        self.assertEqual(res["summary"]["blocked"], 2)  # c3 unknown role, c2 wrong action
        self.assertEqual(res["summary"]["warnings"], 2)  # shape mismatches for c1 and c2


    def test_allowed_actions_unknown(self):
        self.assertEqual(allowed_actions("unknown"), [])
    def test_empty_plan_ok(self):
        res=evaluate([],[]); self.assertEqual(res["verdict"],"ok")
    def test_unknown_shape_warns(self):
        res=evaluate([{"name":"c1","role":"inference_key","shape":"unknown"}],[{"credential":"c1","action":"inference"}])
        self.assertEqual(res["verdict"],"warn")
    def test_account_read_station_ok(self):
        res=evaluate([{"name":"c1","role":"station_system","shape":"opaque"}],[{"credential":"c1","action":"account_read"}])
        self.assertEqual(res["verdict"],"ok")

    def test_cli_success_ok(self):
        data = {
            "credentials": [
                {"name": "c1", "role": "station_system", "shape": "opaque"},
            ],
            "planned_calls": [{"credential": "c1", "action": "checkin"}],
        }
        with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".json") as tf:
            json.dump(data, tf)
            tf_path = tf.name

        try:
            result = subprocess.run(
                [sys.executable, "-m", "src.cli", tf_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0)
            out = json.loads(result.stdout)
            self.assertEqual(out["verdict"], "ok")
        finally:
            os.unlink(tf_path)

    def test_cli_warn(self):
        data = {
            "credentials": [
                {"name": "c1", "role": "station_system", "shape": "sk_prefixed"},
            ],
            "planned_calls": [{"credential": "c1", "action": "checkin"}],
        }
        with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".json") as tf:
            json.dump(data, tf)
            tf_path = tf.name

        try:
            result = subprocess.run(
                [sys.executable, "-m", "src.cli", tf_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            out = json.loads(result.stdout)
            self.assertEqual(out["verdict"], "warn")
        finally:
            os.unlink(tf_path)

    def test_cli_blocked(self):
        data = {
            "credentials": [
                {"name": "c1", "role": "station_system", "shape": "opaque"},
            ],
            "planned_calls": [{"credential": "c1", "action": "inference"}],
        }
        with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".json") as tf:
            json.dump(data, tf)
            tf_path = tf.name

        try:
            result = subprocess.run(
                [sys.executable, "-m", "src.cli", tf_path],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            out = json.loads(result.stdout)
            self.assertEqual(out["verdict"], "blocked")
        finally:
            os.unlink(tf_path)


if __name__ == "__main__":
    unittest.main()
