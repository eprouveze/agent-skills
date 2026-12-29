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

    def test_codex_alone_runs_single_subscription_fallback(self):
        self.fake(
            "codex",
            f"assert '-m' not in sys.argv, f'unexpected -m in {{sys.argv}}'\n"
            f"open(sys.argv[sys.argv.index('-o')+1],'w').write(sys.stdin.read()+{LONG!r})",
        )
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--synthesiser", "openai")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"], s["asked"], s["families"]), ("same-model review", 3, 3, ["openai"]))
        self.assertEqual({x["seat"] for x in s["seats"]}, {"audience", "sceptic", "builder"})
        for seat in ("audience", "sceptic", "builder"):
            self.assertIn('Should we "ship" $HOME `now`?', (self.d / "out" / f"{seat}.md").read_text())

    def test_agy_alone_runs_single_subscription_fallback(self):
        self.fake("agy", self.agy)
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--synthesiser", "google")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"], s["asked"], s["families"]), ("same-model review", 3, 3, ["google"]))
        self.assertEqual({x["seat"] for x in s["seats"]}, {"audience", "sceptic", "builder"})

    def test_single_subscription_hats_runs_all_five_isolated_hats(self):
        self.fake("claude", f"import os; print('CWD:' + os.getcwd() + '\\n' + sys.stdin.read() + {LONG!r})")
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"), "--hats")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"], s["asked"], s["families"]), ("same-model review", 5, 5, ["anthropic"]))
        hats = ("white", "red", "black", "yellow", "green")
        self.assertEqual({x["seat"] for x in s["seats"]}, set(hats))
        cwds = set()
        for hat in hats:
            text = (self.d / "out" / f"{hat}.md").read_text()
            self.assertIn(f"{hat.upper()} HAT", text)
            cwds.add(text.splitlines()[0])
        self.assertEqual(len(cwds), 5)

    def test_check_single_subscription_openai_and_google(self):
        r_none = self.run_it("check", "--synthesiser", "anthropic")
        self.assertEqual(r_none.returncode, 0)
        self.assertIn("subagent", r_none.stdout)

        self.fake("codex", self.codex)
        r_openai = self.run_it("check", "--synthesiser", "openai")
        self.assertEqual(r_openai.returncode, 0)
        self.assertIn("not an independent view", r_openai.stdout)
        self.assertIn("Codex", r_openai.stdout)
        self.assertNotIn("no model can answer here", r_openai.stdout)

        (self.d / "bin" / "codex").unlink()
        self.fake("agy", self.agy)
        r_google = self.run_it("check", "--synthesiser", "google")
        self.assertEqual(r_google.returncode, 0)
        self.assertIn("not an independent view", r_google.stdout)
        self.assertIn("Antigravity", r_google.stdout)
        self.assertNotIn("no model can answer here", r_google.stdout)

    def test_fallback_seat_failure_excluded_and_preserves_outside_files(self):
        sentinel = self.d / "keep-me.txt"
        sentinel.write_text("original user data", encoding="utf-8")
        before_entries = set(os.listdir(self.d))
        self.fake(
            "claude",
            "text = sys.stdin.read()\n"
            "if 'sceptical editor' in text:\n"
            "    sys.stderr.write('simulated crash'); sys.exit(1)\n"
            "if 'person who has to make it' in text:\n"
            "    print('')\n"
            "else:\n"
            f"    print(text + {LONG!r})\n",
        )
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "out"))
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.status()
        self.assertEqual((s["kind"], s["answered"], s["asked"]), ("same-model review", 1, 3))
        by_seat = {x["seat"]: x for x in s["seats"]}
        self.assertTrue(by_seat["audience"]["ok"])
        self.assertFalse(by_seat["sceptic"]["ok"])
        self.assertIn("simulated crash", by_seat["sceptic"]["error"])
        self.assertFalse(by_seat["builder"]["ok"])
        self.assertIn("under 200 characters", by_seat["builder"]["error"])
        self.assertEqual(sentinel.read_text(encoding="utf-8"), "original user data")
        self.assertEqual(set(os.listdir(self.d)) - before_entries, {"out"})

    def test_hats_multi_model_raw_retry_and_api_only_fallback(self):
        self.fake("codex", self.codex)
        self.fake("agy", "print('too short')")
        r = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "hats-out"), "--hats")
        self.assertEqual(r.returncode, 0, r.stderr)
        s = self.status("hats-out")
        self.assertEqual((s["kind"], s["answered"], s["asked"], s["families"]), ("second opinion", 2, 3, ["openai"]))
        by_seat = {x["seat"]: x for x in s["seats"]}
        self.assertIn("DEEPSEEK_API_KEY", by_seat["white"]["error"])
        self.assertIn("KIMI_API_KEY", by_seat["black"]["error"])
        self.assertFalse(by_seat["green"]["ok"])

        self.fake("agy", self.agy)
        r_retry = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "hats-out"), "--hats", "--seats", "green")
        self.assertEqual(r_retry.returncode, 0, r_retry.stderr)
        s2 = self.status("hats-out")
        self.assertEqual((s2["kind"], s2["answered"], s2["asked"], s2["families"]), ("council", 3, 3, ["google", "openai"]))
        self.assertTrue((self.d / "hats-out" / "green.earlier-1.md").exists())

        r_raw = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "hats-raw"), "--hats", "--seats", "green", "--raw")
        self.assertEqual(r_raw.returncode, 0, r_raw.stderr)
        self.assertTrue((self.d / "hats-raw" / "green.md").read_text().startswith('Should we "ship"'))

        r_guard = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "hats-guard"), "--hats", "--seats", "validator", "--synthesiser", "openai")
        self.assertNotEqual(r_guard.returncode, 0)
        self.assertIn("same family", r_guard.stderr)

        (self.d / "bin" / "codex").unlink()
        (self.d / "bin" / "agy").unlink()
        r_empty = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "moonshot-none"), "--synthesiser", "moonshot")
        self.assertEqual(r_empty.returncode, 1)
        self.assertEqual(self.status("moonshot-none")["kind"], "no answer")

        self.fake("claude", f"print(sys.stdin.read()+{LONG!r})")
        r_api_cli = self.run_it("run", str(self.d / "q.md"), "--out", str(self.d / "moonshot-cli"), "--synthesiser", "moonshot")
        self.assertEqual(r_api_cli.returncode, 0, r_api_cli.stderr)
        self.assertEqual((self.status("moonshot-cli")["kind"], self.status("moonshot-cli")["families"]), ("second opinion", ["anthropic"]))


if __name__ == "__main__":
    unittest.main()
