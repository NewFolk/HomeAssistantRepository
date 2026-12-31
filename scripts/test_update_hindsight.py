from pathlib import Path
import re
import unittest

from update_pinned_addon import plan, version


class HindsightUpdateTests(unittest.TestCase):
    def test_slim_index_and_package_move_together(self):
        root = Path(__file__).resolve().parents[1]
        config = (root / "hindsight/config.yaml").read_text()
        current_package = re.search(r'^version: "([^"]+)"$', config, re.M)[1]
        major, minor, patch = version(current_package)
        package = f"{major}.{minor}.{patch + 1}"
        docker = (root / "hindsight/Dockerfile").read_text()
        old = re.search(r"hindsight:(\d+\.\d+\.\d+)-slim@", docker)[1]
        new = f"{version(old)[0] + 1}.0.0"
        digest = "sha256:" + "a" * 64
        changes = plan(root, "v" + new, digest, "hindsight")
        self.assertIn(f"hindsight:{new}-slim@{digest}", changes["hindsight/Dockerfile"])
        self.assertIn(f'ARG BUILD_VERSION="{package}"', changes["hindsight/Dockerfile"])
        self.assertIn(f'version: "{package}"', changes["hindsight/config.yaml"])
        self.assertIn(f"## {package}\n", changes["hindsight/CHANGELOG.md"])
        self.assertEqual(plan(root, "v" + old, digest, "hindsight"), {})
