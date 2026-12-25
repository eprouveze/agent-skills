# SPDX-License-Identifier: MIT
"""Runs the council with fake command-line models: no network, no cost.  python3 -m unittest discover skills/council/tests"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "council.py"
LONG = "A considered answer. " * 20


class Council(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        (self.d / "bin").mkdir()
        (self.d / "q.md").write_text('Should we "ship" $HOME `now`?', encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def fake(self, name, code):
        p = self.d / "bin" / name
        p.write_text(f"#!{sys.executable}\nimport sys\n{code}\n", encoding="utf-8")
        p.chmod(p.stat().st_mode | stat.S_IEXEC)

    def run_it(self, *args, **env):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              env={"PATH": str(self.d / "bin"), "HOME": self.tmp.name, **env}, timeout=60)

    def status(self, out="out"):
        return json.loads((self.d / out / "seat-status.json").read_text())

    codex = f"open(sys.argv[sys.argv.index('-o')+1],'w').write(sys.stdin.read()+{LONG!r})"
    agy = f"print(sys.argv[-1]+{LONG!r})"

    def test_two_outside_families_make_a_council_and_the_question_arrives_unchanged(self):
        self.fake("codex", self.codex)
        self.fake("agy", self.agy)
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"], s["asked"], s["families"]), ("council", 3, 3, ["google", "openai"]))
        for seat in ("theorist", "validator", "diagnostician"):
            self.assertIn('Should we "ship" $HOME `now`?', (self.d / "out" / f"{seat}.md").read_text())
        why = {x["seat"]: x.get("error") for x in s["seats"]}
        self.assertIn("KIMI_API_KEY", why["provocateur"])

    def test_one_family_is_only_a_second_opinion(self):
        self.fake("codex", self.codex)
        self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        self.assertEqual(self.status()["kind"], "second opinion")

    def test_claude_alone_is_labelled_as_the_same_model(self):
        self.fake("claude", f"print(sys.stdin.read()+{LONG!r})")
        self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        s = self.status()
        self.assertEqual((s["kind"], s["answered"]), ("same-model review", 3))

    def test_a_failed_or_empty_seat_is_never_counted(self):
        self.fake("codex", "sys.stderr.write('quota used up'); sys.exit(1)")
        self.fake("agy", "print('ok')")
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        self.assertEqual(r.returncode, 1)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"]), ("no answer", 0))
        self.assertIn("quota used up", json.dumps(s))

    def test_a_slow_seat_times_out_and_a_used_folder_is_refused(self):
        self.fake("agy", "import time; time.sleep(20)")
        self.fake("codex", self.codex)
        args = ("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--timeout", "2")
        self.run_it(*args)
        self.assertIn("no answer after 2 s", json.dumps(self.status()))
        self.assertIn("already holds a session", self.run_it(*args).stderr)

    def test_check_names_what_is_missing(self):
        out = self.run_it("check").stdout
        self.assertIn("install the Codex CLI", out)
        self.assertIn("no model can answer here", out)
        self.fake("claude", "")
        self.assertIn("not an independent view", self.run_it("check").stdout)

    def test_the_family_writing_the_synthesis_is_never_a_seat(self):
        self.fake("codex", self.codex)
        self.fake("claude", f"print(sys.stdin.read()+{LONG!r})")
        self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--synthesiser", "openai")
        s = self.status()
        self.assertEqual((s["kind"], s["families"]), ("second opinion", ["anthropic"]))

    def test_a_failed_seat_can_be_retried_in_the_same_session(self):
        self.fake("codex", self.codex)
        self.fake("agy", "print('ok')")
        args = ("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        self.run_it(*args)
        self.assertEqual(self.status()["kind"], "second opinion")
        self.assertEqual(self.run_it(*args, "--seats", "theorist").returncode, 1)
        self.fake("agy", self.agy)
        self.assertEqual(self.run_it(*args, "--seats", "theorist").returncode, 0)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"], s["asked"]), ("council", 3, 3))
        self.assertTrue((self.d / "out" / "theorist.earlier-2.md").exists())

    def test_a_retry_with_another_question_or_an_own_seat_is_refused(self):
        self.fake("codex", self.codex)
        args = ("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        self.run_it(*args)
        (self.d / "q.md").write_text("Another question", encoding="utf-8")
        self.assertIn("different question", self.run_it(*args, "--seats", "validator").stderr)
        self.assertIn("same family", self.run_it(*args, "--seats", "validator", "--synthesiser", "openai").stderr)

    def test_a_broken_key_never_reaches_the_status_file(self):
        self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--seats", "engineer",
                    DEEPSEEK_API_KEY="sk-secret\nvalue")
        text = (self.d / "out" / "seat-status.json").read_text()
        self.assertIn("[key]", text)
        self.assertNotIn("secret", text)

    def test_raw_sends_only_the_file(self):
        self.fake("agy", self.agy)
        self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--seats", "theorist", "--raw")
        self.assertTrue((self.d / "out" / "theorist.md").read_text().startswith('Should we "ship"'))


if __name__ == "__main__":
    unittest.main()
