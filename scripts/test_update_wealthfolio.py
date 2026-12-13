import re
from pathlib import Path
import unittest

from update_wealthfolio import PIN, VERSION, plan


class UpdateWealthfolioTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.current, self.digest = PIN.search(
            (self.root / "wealthfolio/Dockerfile").read_text()
        ).groups()

    def test_equal_release_does_not_change_package(self):
        self.assertEqual(plan(self.root, self.current, self.digest), {})

    def test_prerelease_and_invalid_digest_are_rejected(self):
        with self.assertRaises(ValueError):
            plan(self.root, "1000.0.0-rc.1", self.digest)
        with self.assertRaises(ValueError):
            plan(self.root, "1000.0.0", "sha256:invalid")

    def test_new_stable_updates_all_release_metadata(self):
        major = int(self.current.split(".")[0])
        tag = f"{major + 1}.0.0"
        digest = "sha256:" + "a" * 64
        result = plan(self.root, tag, digest)
        previous = VERSION.search((self.root / "wealthfolio/config.yaml").read_text())[1]
        major, minor, patch = map(int, previous.split("."))
        package = f"{major}.{minor}.{patch + 1}"
        self.assertEqual(PIN.search(result["wealthfolio/Dockerfile"]).groups(), (tag, digest))
        self.assertEqual(VERSION.search(result["wealthfolio/config.yaml"])[1], package)
        self.assertIn(f'ARG BUILD_VERSION="{package}"', result["wealthfolio/Dockerfile"])
        self.assertRegex(result["wealthfolio/CHANGELOG.md"], rf"^# Changelog\n\n## {re.escape(package)}\n")


if __name__ == "__main__":
    unittest.main()
