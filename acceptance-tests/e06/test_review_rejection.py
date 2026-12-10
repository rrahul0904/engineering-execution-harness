import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engineering-execution-harness-v0.2"))
from controller import Controller, git, head


class ReviewRejectionReceiptAcceptanceTests(unittest.TestCase):
    def test_rejection_receipt_is_bounded_redacted_and_revision_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo = root / "repo"
            repo.mkdir()
            git(repo, "init", "-b", "develop")
            git(repo, "config", "user.email", "test@example.invalid")
            git(repo, "config", "user.name", "Fixture")
            (repo / "app").mkdir()
            (repo / "app" / "module.py").write_text("baseline\n")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "baseline")
            base = head(repo)
            marker = "sk-proj-" + "A" * 32
            config_path = root / "config.json"
            config_path.write_text(json.dumps({
                "workspace": str(repo),
                "state_dir": str(root / "state"),
                "branch": "develop",
                "push": False,
                "review_model": "fixture",
                "max_attempts": 1,
                "max_turn_seconds": 10,
                "max_tasks_per_run": 1,
                "tasks": [{
                    "id": "A",
                    "title": "Fixture",
                    "acceptance": ["fixture criterion"],
                    "allowed_paths": ["app"],
                    "depends_on": [],
                    "gates": [{
                        "name": "fixture",
                        "argv": [sys.executable, "-c", "assert True"],
                        "timeout": 5,
                    }],
                }],
            }))

            def bridge(request, emit):
                if request["mode"] == "agent":
                    (Path(request["cwd"]) / "app" / "module.py").write_text("changed\n")
                    emit({"type": "thread", "id": "fixture-session"})
                    emit({"type": "done"})
                else:
                    emit({
                        "type": "review",
                        "pass": False,
                        "reason": "Rejected patch; synthetic secret " + marker,
                        "findings": [{
                            "severity": "major",
                            "path": "app/module.py",
                            "line": 1,
                            "evidence": "Required behavior is absent; synthetic secret " + marker,
                            "action": "Implement and verify the required behavior.",
                        }],
                    })

            controller = Controller(config_path, bridge=bridge)
            try:
                rows = controller.run()
                self.assertEqual(rows[0]["state"], "failed")
                self.assertIsNone(rows[0]["commit_sha"])
                self.assertEqual(head(repo), base)
                row = controller.db.execute(
                    "SELECT data FROM events WHERE task='A' AND kind='review'"
                ).fetchone()
                self.assertIsNotNone(row)
                receipt = json.loads(row["data"])
                self.assertIs(receipt["pass"], False)
                self.assertEqual(receipt["base"], base)
                self.assertRegex(receipt["patch_sha256"], r"^[0-9a-f]{64}$")
                self.assertLessEqual(len(receipt["reason"]), 1000)
                self.assertIn("[REDACTED_SECRET]", receipt["reason"])
                self.assertNotIn(marker, receipt["reason"])
                self.assertEqual(receipt["findings"][0]["path"], "app/module.py")
                self.assertIn("[REDACTED_SECRET]", receipt["findings"][0]["evidence"])
                self.assertNotIn(marker, receipt["findings"][0]["evidence"])
            finally:
                controller.db.close()


if __name__ == "__main__":
    unittest.main()
