"""Synchronize stable upstream images with their Home Assistant release metadata."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess


@dataclass(frozen=True)
class Target:
    name: str
    repo: str
    image: str
    tag_pattern: str
    architectures: tuple
    versioned_docs: tuple = ()


TARGETS = {
    "openlist": Target("OpenList", "OpenListTeam/OpenList", "docker.io/openlistteam/openlist",
                       r"v(\d+\.\d+\.\d+)", ("amd64",), ("README.md", "openlist/README.md", "openlist/DOCS.md")),
    "hindsight": Target("Hindsight", "hindsightai/hindsight", "images.hindsight.ai/hindsight",
                        r"(\d+\.\d+\.\d+)-slim", ("amd64", "arm64")),
}


def version(value):
    if not re.fullmatch(r"v?\d+\.\d+\.\d+", value):
        raise ValueError(f"Not a stable semantic version: {value!r}")
    return tuple(map(int, value.lstrip("v").split(".")))


def plan(root, tag, digest, addon="openlist"):
    target = TARGETS[addon]
    new_version = version(tag)
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("Invalid image digest")
    docker = (root / addon / "Dockerfile").read_text()
    pin = re.search(rf"^FROM {re.escape(target.image)}:({target.tag_pattern})@sha256:[a-f0-9]{{64}}$", docker, re.M)
    if not pin:
        raise ValueError(f"Missing pinned {target.name} image")
    old_tag, old_version = pin.groups()
    if new_version <= version(old_version):
        return {}
    new_tag = old_tag.replace(old_version, tag.lstrip("v"))
    config = (root / addon / "config.yaml").read_text()
    old_package = re.search(r'^version: "([\d.]+)"$', config, re.M)[1]
    major, minor, patch = version(old_package)
    package = f"{major}.{minor}.{patch + 1}"
    if f'ARG BUILD_VERSION="{old_package}"' not in docker:
        raise ValueError("Dockerfile and config.yaml versions differ")
    updated = docker.replace(pin[0], f"FROM {target.image}:{new_tag}@{digest}").replace(
        f'ARG BUILD_VERSION="{old_package}"', f'ARG BUILD_VERSION="{package}"')
    changes = {
        f"{addon}/Dockerfile": updated,
        f"{addon}/config.yaml": config.replace(f'version: "{old_package}"', f'version: "{package}"', 1),
    }
    for path in target.versioned_docs:
        content = (root / path).read_text()
        if old_tag not in content:
            raise ValueError(f"Upstream version missing from {path}")
        changes[path] = content.replace(old_tag, new_tag)
    changelog = (root / addon / "CHANGELOG.md").read_text()
    if not changelog.startswith("# Changelog\n"):
        raise ValueError("Cannot locate changelog heading")
    changes[f"{addon}/CHANGELOG.md"] = changelog.replace(
        "# Changelog\n", f"# Changelog\n\n## {package}\n\n- Update {target.name} from `{old_tag}` to `{new_tag}` with a pinned image digest.\n", 1)
    return changes


def main(addon="openlist"):
    target = TARGETS[addon]
    root = Path(__file__).resolve().parents[1]
    release = json.loads(subprocess.check_output(["gh", "api", f"repos/{target.repo}/releases/latest"]))
    if release["draft"] or release["prerelease"]:
        raise ValueError("Refusing a draft/prerelease")
    tag = release["tag_name"]
    version(tag)
    image_tag = tag if addon == "openlist" else tag.lstrip("v") + "-slim"
    inspect = ["docker", "buildx", "imagetools", "inspect"]
    inspection = subprocess.check_output([*inspect, f"{target.image}:{image_tag}"], text=True)
    digest = re.search(r"^Digest:\s+(sha256:[a-f0-9]{64})$", inspection, re.M)[1]
    manifest = json.loads(subprocess.check_output([*inspect, "--raw", f"{target.image}@{digest}"]))
    architectures = {m["platform"]["architecture"] for m in manifest.get("manifests", [])
                     if m.get("platform", {}).get("os") == "linux"}
    if not set(target.architectures) <= architectures:
        raise ValueError(f"Missing required Linux manifests for {target.name}")
    changes = plan(root, tag, digest, addon)
    for name, content in changes.items():
        (root / name).write_text(content)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"changed={str(bool(changes)).lower()}\ntag={tag}\n")
    print(f"{target.name} {tag}: {'updated' if changes else 'already current'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("addon", choices=TARGETS)
    main(parser.parse_args().addon)
