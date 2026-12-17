import tempfile
import unittest
from pathlib import Path

from installer_fixture import BASH, NAME, POWERSHELL, prepare
from fake_git_fixture import invoke_fake

PINS = ("ab2f84ab10597c59fac186ecda6d5edd5dcc8b92", "773a52944ba4747a18bd4ae9ade53fff041adcbc")
DEPENDENCIES = {
    "paper-lookup", "scientific-writing", "peer-review", "statistical-analysis",
    "scientific-visualization", "clinical-decision-support", "experimental-design",
    "scikit-learn", "pytorch-lightning", "ml-paper-writing", "academic-plotting",
    "langchain", "llamaindex", "crewai-multi-agent", "evaluating-llms-harness",
}


class PinnedCheckoutTest(unittest.TestCase):
    def exercise(self, backend):
        for mode in ("ok", "wrong-pin", "fetch-failure"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(prefix="pin-") as directory:
                repo = prepare(directory)
                root = Path(directory) / "skills"
                result, log = invoke_fake(backend, repo, root, mode)
                self.assertFalse(list((Path(directory) / "scratch").iterdir()))
                if mode == "ok":
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual({p.name for p in root.iterdir()}, DEPENDENCIES | {NAME})
                    for name in DEPENDENCIES:
                        self.assertEqual((root / name / "SKILL.md").read_text().strip(), "dependency")
                    self.assertEqual(log.count("|fetch "), 2)
                    self.assertEqual(log.count("|rev-parse HEAD"), 2)
                    for pin in PINS:
                        self.assertEqual(log.count("origin " + pin), 1)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(list(root.iterdir()))
                    if mode == "wrong-pin":
                        self.assertIn("Pinned commit verification failed", result.stdout + result.stderr)
                        self.assertEqual(log.count("|fetch "), 1)
                    else:
                        self.assertIn("failed after 4 attempts", result.stdout + result.stderr)
                        self.assertEqual(log.count("|fetch "), 4)

    @unittest.skipUnless(BASH, "Bash is not installed")
    def test_bash_checks_pins_retries_and_cleans_checkouts(self):
        self.exercise("bash")

    @unittest.skipUnless(POWERSHELL, "PowerShell is not installed")
    def test_powershell_checks_pins_retries_and_cleans_checkouts(self):
        self.exercise("powershell")
