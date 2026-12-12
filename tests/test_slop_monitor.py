"""Offline tests for the slop monitor."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hooks"))
import slop_monitor as sm  # noqa: E402


class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        g = lambda *a: subprocess.run(["git", "-C", self.d] + list(a), check=True, capture_output=True)  # noqa: E731
        g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
        with open(os.path.join(self.d, "a.py"), "w") as f:
            f.write("x = 1\n")
        g("add", "."); g("commit", "-qm", "init")
        os.environ["SLOP_MONITOR_LINES"] = "10"
        os.environ["SLOP_MONITOR_MAX"] = "2"

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)
        for k in ("SLOP_MONITOR_LINES", "SLOP_MONITOR_MAX", "SLOP_MONITOR_DISABLE"):
            os.environ.pop(k, None)

    def ev(self, tool="Write"):
        return {"tool_name": tool, "cwd": self.d, "session_id": "s1"}

    def write(self, name, n):
        with open(os.path.join(self.d, name), "w") as f:
            f.write("".join("y%d = %d\n" % (i, i) for i in range(n)))

    def test_below_threshold_is_silent(self):
        self.write("b.py", 5)
        self.assertIsNone(sm.decide(self.ev()))

    def test_fires_once_then_resets(self):
        self.write("b.py", 12)
        out = sm.decide(self.ev())
        self.assertIn("clean up", out["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(sm.decide(self.ev()))
        self.write("c.py", 11)
        self.assertIsNotNone(sm.decide(self.ev()))
        self.write("d.py", 30)
        self.assertIsNone(sm.decide(self.ev()), "max cleanups reached")

    def test_docs_and_other_tools_ignored(self):
        self.write("notes.md", 50)
        self.assertIsNone(sm.decide(self.ev()))
        self.write("b.py", 50)
        self.assertIsNone(sm.decide(self.ev("Read")))

    def test_bytecode_ignored(self):
        os.makedirs(os.path.join(self.d, "__pycache__"))
        with open(os.path.join(self.d, "__pycache__", "a.cpython-312.pyc"), "wb") as f:
            f.write(b"\x00\n" * 50)
        self.assertIsNone(sm.decide(self.ev()))

    def test_state_is_gitignored(self):
        self.write("b.py", 3)
        sm.decide(self.ev())
        st = subprocess.run(["git", "-C", self.d, "status", "--short"], capture_output=True, text=True).stdout
        self.assertNotIn(".slop-monitor", st)

    def test_disable_and_fail_open(self):
        os.environ["SLOP_MONITOR_DISABLE"] = "1"
        self.write("b.py", 50)
        self.assertIsNone(sm.decide(self.ev()))
        p = subprocess.run([sys.executable, os.path.join(HERE, "..", "hooks", "slop_monitor.py")],
                           input="{bad", capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
