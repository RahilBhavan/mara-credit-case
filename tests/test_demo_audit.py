import hashlib
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class DemoAuditTests(unittest.TestCase):
    def test_demo_audit_matches_video(self):
        video = ROOT / "outputs" / "demo.mp4"
        audit = json.loads((ROOT / "artifacts" / "demo-audit.json").read_text(encoding="utf-8"))
        self.assertEqual(audit["artifact"], "outputs/demo.mp4")
        # Date visible on the first slide of the original recording.
        if audit["sha256"] == "31ff5abff32360fd5ca8668005e21a7a5cdbca4418db2287781e4806c8439ab7":
            self.assertEqual(audit["information_date"], "June 30, 2026")
        self.assertEqual(audit["slide_count"], 6)
        self.assertEqual(audit["stream_types"], ["audio", "video"])
        self.assertEqual(audit["failure_count"], 0)
        self.assertGreaterEqual(audit["duration_seconds"], 90)
        self.assertLessEqual(audit["duration_seconds"], 180)
        self.assertEqual(audit["sha256"], hashlib.sha256(video.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
