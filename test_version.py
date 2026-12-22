import subprocess
import sys
import unittest
from pathlib import Path


class ReleaseTests(unittest.TestCase):
    def test_command_reports_declared_version(self):
        root = Path(__file__).parent
        version = next(
            line.split('"')[1]
            for line in (root / "pyproject.toml").read_text(encoding="utf-8").splitlines()
            if line.startswith("version = ")
        )
        result = subprocess.run(
            [sys.executable, str(root / "__main__.py"), "--version"],
            check=True,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.stdout.strip(), "PDF MetaClean " + version)
