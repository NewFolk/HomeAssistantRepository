"""Update the official Wealthfolio pin and its Home Assistant release together."""

import json
import os
from pathlib import Path
import re
import subprocess


IMAGE = "ghcr.io/wealthfolio/wealthfolio"
PIN = re.compile(rf"^FROM {re.escape(IMAGE)}:(\d+\.\d+\.\d+)@(sha256:[a-f0-9]{{64}})$", re.M)
VERSION = re.compile(r'^version: "(\d+\.\d+\.\d+)"$', re.M)


def version(value):
    if not re.fullmatch(r"\d+\.\d+\.\d+", value):
        raise ValueError(f"Not a stable three-component version: {value!r}")
    return tuple(map(int, value.split(".")))


def plan(root, tag, digest):
    next_version = version(tag)
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("Invalid image digest")
    docker = (root / "wealthfolio/Dockerfile").read_text()
    current_tag = PIN.search(docker)[1]
    if next_version <= version(current_tag):
        return {}

    config = (root / "wealthfolio/config.yaml").read_text()
    current_package = VERSION.search(config)[1]
    major, minor, patch = version(current_package)
    package = f"{major}.{minor}.{patch + 1}"
    if f'ARG BUILD_VERSION="{current_package}"' not in docker:
        raise ValueError("Dockerfile and config.yaml versions differ")

    changelog = (root / "wealthfolio/CHANGELOG.md").read_text()
    return {
        "wealthfolio/Dockerfile": PIN.sub(f"FROM {IMAGE}:{tag}@{digest}", docker).replace(
            f'ARG BUILD_VERSION="{current_package}"', f'ARG BUILD_VERSION="{package}"'
        ),
        "wealthfolio/config.yaml": VERSION.sub(f'version: "{package}"', config),
        "wealthfolio/CHANGELOG.md": changelog.replace(
            "# Changelog\n",
            f"# Changelog\n\n## {package}\n\n- Update Wealthfolio from "
            f"\x60{current_tag}\x60 to \x60{tag}\x60 with a pinned image digest.\n",
            1,
        ),
    }


def image_digest(tag):
    version(tag)
    inspect = ["docker", "buildx", "imagetools", "inspect"]
    summary = subprocess.check_output([*inspect, f"{IMAGE}:{tag}"], text=True)
    digest = re.search(r"^Digest:\s+(sha256:[a-f0-9]{64})$", summary, re.M)[1]
    manifest = json.loads(subprocess.check_output([*inspect, "--raw", f"{IMAGE}@{digest}"]))
    architectures = {
        item["platform"]["architecture"] for item in manifest.get("manifests", [])
        if item.get("platform", {}).get("os") == "linux"
    }
    if not {"amd64", "arm64"} <= architectures:
        raise ValueError("The pinned index must include linux/amd64 and linux/arm64")
    return digest


def main():
    root = Path(__file__).resolve().parents[1]
    release = json.loads(subprocess.check_output([
        "gh", "api", "repos/wealthfolio/wealthfolio/releases/latest",
    ]))
    if release["draft"] or release["prerelease"]:
        raise ValueError("Refusing a draft or prerelease")
    tag = release["tag_name"].removeprefix("v")
    current = PIN.search((root / "wealthfolio/Dockerfile").read_text())[1]
    changes = plan(root, tag, image_digest(tag)) if version(tag) > version(current) else {}
    for name, content in changes.items():
        (root / name).write_text(content)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"changed={str(bool(changes)).lower()}\ntag={tag}\n")
    print(f"Wealthfolio {tag}: {'updated' if changes else 'no update'}")


if __name__ == "__main__":
    main()
