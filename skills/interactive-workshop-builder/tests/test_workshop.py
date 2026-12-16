import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class WorkshopEndToEnd(unittest.TestCase):
    def test_three_days_from_backup_to_term_sheet(self):
        with tempfile.TemporaryDirectory() as workspace:
            command = [sys.executable, str(ROOT / "scripts" / "serve.py"),
                       "--no-open", "--port", "0", "--workspace", workspace]

            def start():
                process = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
                self.addCleanup(process.stdout.close)
                self.addCleanup(stop, process)
                url = process.stdout.readline().strip()
                self.assertTrue(url.startswith("http://127.0.0.1:"), url)
                return process, url

            def stop(process):
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=5)

            def get(path):
                return urlopen(url + path, timeout=5)

            def state():
                with get("/api/workshop") as response:
                    return json.load(response)

            def post(path, payload, origin=None):
                request = Request(url + path, data=json.dumps(payload).encode(), headers={
                    "Content-Type": "application/json", "Origin": origin or url,
                })
                with urlopen(request, timeout=5) as response:
                    return json.load(response)

            def save(revision, topic, change):
                return post("/api/save", {"revision": revision, "topicId": topic, "change": change})

            process, url = start()
            with get("/") as response:
                self.assertIn("Review Term Sheet", response.read().decode())
            with get("/app.js") as response:
                self.assertIn("Carry-forward from earlier sessions", response.read().decode())

            initial = state()
            self.assertEqual(len(initial["workshop"]["perspectives"]), 3)
            self.assertEqual(len(initial["workshop"]["sessions"]), 3)
            day1 = save(initial["revision"], "ordering", {
                "feedback": {"operations": {"position": "concern", "note": "PRIVATE DEMO SENTINEL"}},
                "joint": {"status": "agreed in principle", "decision": "Trial direct quote requests.",
                          "owner": "Procurement", "due": "2030-01-15", "nextAction": "Draft exception criteria."},
            })
            with get("/api/backup") as response:
                self.assertIn("workshop-backup.json", response.headers["Content-Disposition"])
                backup = json.load(response)

            stop(process)
            _, url = start()
            self.assertEqual(state()["edits"], backup["edits"])
            day2 = save(day1["revision"], "ordering", {"joint": {"decision": "Changed after backup"}})

            with self.assertRaises(HTTPError) as wrong:
                post("/api/restore", {"revision": day2["revision"],
                                      "backup": {**backup, "workshopId": "different-workshop"}})
            self.assertEqual(wrong.exception.code, 400)
            wrong.exception.close()
            self.assertEqual(state()["edits"]["ordering"]["joint"]["decision"], "Changed after backup")
            with self.assertRaises(HTTPError) as stale:
                post("/api/restore", {"revision": day1["revision"], "backup": backup})
            self.assertEqual(stale.exception.code, 409)
            stale.exception.close()

            restored = post("/api/restore", {"revision": day2["revision"], "backup": backup})
            self.assertEqual(restored["edits"], backup["edits"])
            self.assertEqual(state()["edits"]["ordering"]["joint"]["decision"], "Trial direct quote requests.")
            catalog = save(restored["revision"], "bundles", {
                "joint": {"status": "proposed", "decision": "Validate eligibility for existing orders."},
            })
            save(catalog["revision"], "approval", {
                "joint": {"status": "agreed in principle", "decision": "Review the Term Sheet together."},
            })
            with get("/api/term-sheet") as response:
                self.assertIn("term-sheet.md", response.headers["Content-Disposition"])
                term_sheet = response.read().decode()
            for expected in ("Workshop Term Sheet", "Day 1", "Day 2", "Day 3",
                             "Trial direct quote requests.", "Procurement", "2030-01-15",
                             "Draft exception criteria.", "Status: Proposed",
                             "Validate eligibility for existing orders.", "Review the Term Sheet together.",
                             "Status: Open", "No joint wording recorded"):
                self.assertIn(expected, term_sheet)
            for excluded in ("PRIVATE DEMO SENTINEL", "Changed after backup", "Fictional order · example 01"):
                self.assertNotIn(excluded, term_sheet)

            with self.assertRaises(HTTPError) as foreign:
                post("/api/restore", {"revision": state()["revision"], "backup": backup},
                     origin="https://example.invalid")
            self.assertEqual(foreign.exception.code, 403)
            foreign.exception.close()


if __name__ == "__main__":
    unittest.main()
