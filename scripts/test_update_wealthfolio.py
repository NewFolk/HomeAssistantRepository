from io import BytesIO
import os
import re
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from update_wealthfolio import BUSYBOX_PIN, IMAGE, OLD_APK, PIN, VERSION, busybox_floor, main, plan


class UpdateWealthfolioTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        addon = self.root / "wealthfolio"
        addon.mkdir()
        self.current, self.digest = "3.13.1", "sha256:" + "b" * 64
        (addon / "Dockerfile").write_text(
            f'FROM {IMAGE}:{self.current}@{self.digest}\n\n'
            f'ARG BUILD_VERSION="0.1.0"\nARG BUILD_ARCH\n\nUSER root\n{OLD_APK}\n'
        )
        (addon / "config.yaml").write_text('version: "0.1.0"\n')
        (addon / "CHANGELOG.md").write_text("# Changelog\n\n## 0.1.0\n")

    def apply(self, changes):
        for name, content in changes.items():
            (self.root / name).write_text(content)

    def test_equal_release_does_not_change_package(self):
        self.apply(plan(self.root, self.current, self.digest, "3.24", "1.37.0-r32"))
        self.assertEqual(plan(self.root, self.current, self.digest, "3.24", "1.37.0-r32"), {})

    def test_prerelease_and_invalid_digest_are_rejected(self):
        with self.assertRaises(ValueError):
            plan(self.root, "1000.0.0-rc.1", self.digest, "3.24", "1.37.0-r32")
        with self.assertRaises(ValueError):
            plan(self.root, "1000.0.0", "sha256:invalid", "3.24", "1.37.0-r32")

    def test_new_stable_updates_all_release_metadata(self):
        major = int(self.current.split(".")[0])
        tag = f"{major + 1}.0.0"
        digest = "sha256:" + "a" * 64
        result = plan(self.root, tag, digest, "3.24", "1.37.0-r32")
        previous = VERSION.search((self.root / "wealthfolio/config.yaml").read_text())[1]
        major, minor, patch = map(int, previous.split("."))
        package = f"{major}.{minor}.{patch + 1}"
        self.assertEqual(PIN.search(result["wealthfolio/Dockerfile"]).groups(), (tag, digest))
        self.assertEqual(VERSION.search(result["wealthfolio/config.yaml"])[1], package)
        self.assertIn(f'ARG BUILD_VERSION="{package}"', result["wealthfolio/Dockerfile"])
        self.assertRegex(result["wealthfolio/CHANGELOG.md"], rf"^# Changelog\n\n## {re.escape(package)}\n")
        docker = result["wealthfolio/Dockerfile"]
        self.assertEqual(BUSYBOX_PIN.search(docker).groups(), ("3.24", "1.37.0-r32"))
        for name in ("busybox", "busybox-binsh", "ssl_client"):
            self.assertIn(f'"{name}>=$BUSYBOX_MIN_VERSION"', docker)

    def test_busybox_only_update_and_stale_mirror(self):
        self.apply(plan(self.root, self.current, self.digest, "3.24", "1.37.0-r9"))
        result = plan(self.root, self.current, self.digest, "3.24", "1.37.0-r35")
        docker = result["wealthfolio/Dockerfile"]
        self.assertEqual(PIN.search(docker).groups(), (self.current, self.digest))
        self.assertEqual(BUSYBOX_PIN.search(docker)[2], "1.37.0-r35")
        self.assertEqual(VERSION.search(result["wealthfolio/config.yaml"])[1], "0.1.2")
        self.assertIn("1.37.0-r35", result["wealthfolio/CHANGELOG.md"])
        self.apply(result)
        self.assertEqual(plan(self.root, self.current, self.digest, "3.24", "1.37.0-r32"), {})

    def test_updater_creates_security_release_without_new_wealthfolio_tag(self):
        self.apply(plan(self.root, self.current, self.digest, "3.24", "1.37.0-r32"))
        output = self.root / "github-output"
        release = b'{"tag_name":"v3.13.1","draft":false,"prerelease":false}'
        with patch("update_wealthfolio.__file__", str(self.root / "scripts/update_wealthfolio.py")), \
             patch("update_wealthfolio.subprocess.check_output", return_value=release) as command, \
             patch("update_wealthfolio.busybox_floor", return_value="1.37.0-r35"), \
             patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}):
            main()
            command.assert_called_once()
        self.assertIn("changed=true", output.read_text())
        self.assertIn("target=3.13.1-busybox-1.37.0-r35-", output.read_text())
        self.assertEqual(VERSION.search((self.root / "wealthfolio/config.yaml").read_text())[1], "0.1.2")

    def test_new_alpine_branch_may_reset_package_revision(self):
        self.apply(plan(self.root, self.current, self.digest, "3.24", "1.37.0-r35"))
        result = plan(self.root, "3.14.0", self.digest, "3.25", "1.37.0-r0")
        self.assertEqual(BUSYBOX_PIN.search(result["wealthfolio/Dockerfile"]).groups(), ("3.25", "1.37.0-r0"))

    @staticmethod
    def index_archive(version, names=("busybox", "busybox-binsh", "ssl_client")):
        index = "\n\n".join(f"P:{name}\nV:{version}" for name in names).encode()
        data = BytesIO()
        with tarfile.open(fileobj=data, mode="w:gz") as archive:
            member = tarfile.TarInfo("APKINDEX")
            member.size = len(index)
            archive.addfile(member, BytesIO(index))
        return BytesIO(data.getvalue())

    def test_common_floor_waits_for_the_slower_architecture(self):
        with patch("update_wealthfolio.urlopen", side_effect=[
            self.index_archive("1.37.0-r35"), self.index_archive("1.37.0-r32"),
        ]) as fetch:
            self.assertEqual(busybox_floor("3.24"), "1.37.0-r32")
            self.assertTrue(fetch.call_args_list[0].args[0].endswith("/x86_64/APKINDEX.tar.gz"))
            self.assertTrue(fetch.call_args_list[1].args[0].endswith("/aarch64/APKINDEX.tar.gz"))
        with patch("update_wealthfolio.urlopen", side_effect=[
            self.index_archive("1.37.0-r35"), self.index_archive("1.37.0-r35"),
        ]):
            self.assertEqual(busybox_floor("3.24"), "1.37.0-r35")

    def test_missing_package_blocks_candidate(self):
        with patch("update_wealthfolio.urlopen", return_value=self.index_archive("1.37.0-r35", ("busybox",))):
            with self.assertRaises(ValueError):
                busybox_floor("3.24")


if __name__ == "__main__":
    unittest.main()
