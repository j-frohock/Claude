import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent


class LoopTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.repo = self.tmp / "proj"
        shutil.copytree(SRC / "omega", self.repo / "omega", ignore=shutil.ignore_patterns("runs", "STOP", "__pycache__"))
        shutil.copy(SRC / ".gitignore", self.repo)
        (self.repo / "omega/gate.local.sh").write_text("test ! -e BROKEN\n")
        self.configure(max_iterations=3)
        self.state(goal="ship", tasks=[])
        self.git("init", "-q", "-b", "work")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.git("config", "commit.gpgsign", "false")
        self.commit()

    def git(self, *a, check=True):
        return subprocess.run(["git", *a], cwd=self.repo, check=check, text=True, capture_output=True).stdout.strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "setup")

    def configure(self, **kw):
        f = self.repo / "omega/config.json"
        f.write_text(json.dumps({**json.loads(f.read_text()), **kw}))

    def state(self, **kw):
        (self.repo / "omega/state.json").write_text(json.dumps({"questions": [], **kw}))

    def omega(self, body, *args):
        """Run omega.py with a fake `claude` whose behaviour is `body`."""
        fake = self.tmp / "claude"
        fake.write_text(f"#!{sys.executable}\n" + textwrap.dedent("""
            import json, os, subprocess, sys, time
            from pathlib import Path
            def state(status):
                p = Path("omega/state.json"); s = json.loads(p.read_text())
                s["tasks"] = [{"id": "T1", "title": "thing", "status": status}]; p.write_text(json.dumps(s))
            def finish(cost=0.5): print(json.dumps({"total_cost_usd": cost, "result": "ok", "is_error": False}))
            count = Path(os.environ["COUNT"]); n = int(count.read_text() or 0) + 1 if count.exists() else 1
            count.write_text(str(n))
            """) + textwrap.dedent(body))
        fake.chmod(0o755)
        env = {**os.environ, "OMEGA_CLAUDE": str(fake), "COUNT": str(self.tmp / "count")}
        return subprocess.run([sys.executable, "omega/omega.py", *(args or ["run"])], cwd=self.repo, env=env,
                              text=True, capture_output=True, timeout=60)

    def status(self):
        return json.loads((self.repo / "omega/runs/status.json").read_text())

    def commits(self):
        return int(self.git("rev-list", "--count", "HEAD"))

    def test_finishes_and_commits(self):
        r = self.omega("Path('a').write_text('x'); state('done'); finish()")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.status()["reason"], self.commits()), ("all tasks done", 2))
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_red_is_not_committed_and_is_passed_on(self):
        self.omega("""
            if n == 1: Path('BROKEN').touch(); state('doing')
            else:
                assert 'GATE RED' in sys.argv[2]
                Path('BROKEN').unlink(); state('done')
            finish()""")
        self.assertEqual((self.status()["iterations"], self.status()["commits"]), (2, 1))
        self.assertEqual(self.status()["reason"], "all tasks done")

    def test_done_claim_with_red_gate_does_not_finish(self):
        r = self.omega("Path('BROKEN').touch(); state('done'); finish()")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.commits(), 1)

    def test_limits(self):
        self.omega("state('doing'); finish()")
        self.assertEqual(self.status()["reason"], "iteration limit")

    def test_budget(self):
        self.configure(max_usd_total=1, max_iterations=50)
        self.commit()
        self.omega("state('doing'); finish(0.5)")
        self.assertEqual((self.status()["reason"], self.status()["iterations"]), ("budget limit", 2))

    def test_repeated_crashes_stop_and_cost_is_counted(self):
        self.configure(max_iterations=50)
        self.commit()
        self.omega("sys.exit(1)")
        self.assertEqual((self.status()["iterations"], self.status()["cost"]), (3, 9.0))

    def test_timeout_kills_children(self):
        self.configure(iteration_timeout_minutes=0.02, max_iterations=1)
        self.commit()
        self.omega("subprocess.Popen(['sh', '-c', 'sleep 3; touch LEAKED']); time.sleep(30)")
        subprocess.run(["sleep", "3"])
        self.assertFalse((self.repo / "LEAKED").exists())

    def test_protected_file(self):
        self.omega("Path('omega/gate.sh').write_text('exit 0'); state('done'); finish()")
        self.assertIn("protected files changed", self.status()["reason"])
        self.assertEqual(self.commits(), 1)

    def test_history_change(self):
        self.omega("subprocess.run(['git', 'commit', '--allow-empty', '-qm', 'x']); finish()")
        self.assertIn("history", self.status()["reason"])

    def test_push_is_disabled(self):
        self.git("init", "-q", "--bare", str(self.tmp / "remote.git"))
        self.git("remote", "add", "origin", str(self.tmp / "remote.git"))
        self.omega("""
            r = subprocess.run(['git', 'push', 'origin', 'HEAD'], capture_output=True)
            Path('push-code').write_text(str(r.returncode)); state('done'); finish()""")
        self.assertNotEqual((self.repo / "push-code").read_text(), "0")

    def test_stop_file(self):
        self.omega("Path('omega/STOP').touch(); state('doing'); finish()")
        self.assertEqual((self.status()["reason"], self.status()["iterations"]), ("STOP file", 1))

    def test_bad_state_file(self):
        self.omega("Path('omega/state.json').write_text('{'); finish()")
        self.assertIn("invalid", self.status()["reason"])

    def test_refusals(self):
        def refused(text):
            r = self.omega("finish()")
            self.assertIn(text, r.stderr)
            self.assertFalse((self.tmp / "count").exists(), "claude must not be started")
        (self.repo / "dirty").touch()
        refused("commit or stash")
        (self.repo / "dirty").unlink()
        self.git("switch", "-qc", "main")
        refused("work branch")
        self.git("switch", "-q", "work")
        self.state(goal="", tasks=[])
        self.commit()
        refused("set a goal")
        self.state(goal="g", tasks=[])
        (self.repo / "omega/gate.local.sh").unlink()
        self.commit()
        refused("no checks")

    def test_personas_refuse_remote(self):
        r = self.omega("finish()", "personas", "--url", "https://example.com")
        self.assertIn("--allow-remote", r.stderr)

    def test_fleet(self):
        (self.tmp / "list").write_text(f"# mine\n{self.repo}\n")
        self.omega("state('done'); finish()")
        r = self.omega("", "fleet", "status", str(self.tmp / "list"))
        self.assertIn("proj: stopped, iteration 1, gate green", r.stdout)


if __name__ == "__main__":
    unittest.main()
