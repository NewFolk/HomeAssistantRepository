"""Update Wealthfolio and its stable Alpine BusyBox packages together."""

from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
from urllib.request import urlopen


IMAGE = "ghcr.io/wealthfolio/wealthfolio"
PIN = re.compile(rf"^FROM {re.escape(IMAGE)}:(\d+\.\d+\.\d+)@(sha256:[a-f0-9]{{64}})$", re.M)
VERSION = re.compile(r'^version: "(\d+\.\d+\.\d+)"$', re.M)
BUSYBOX_PIN = re.compile(r'^ARG ALPINE_BRANCH="([\d.]+)"\nARG BUSYBOX_MIN_VERSION="([^"\n]+)"$', re.M)
BUSYBOX_PACKAGES = ("busybox", "busybox-binsh", "ssl_client")
ALPINE_INDEX = "https://dl-cdn.alpinelinux.org/alpine"
OLD_APK = "RUN apk upgrade --no-cache && apk add --no-cache jq openssl su-exec tini"
MINIMUM_APK = '''RUN test "$(cut -d. -f1,2 /etc/alpine-release)" = "$ALPINE_BRANCH" \\
    && apk upgrade --no-cache \\
    && apk add --no-cache "busybox>=$BUSYBOX_MIN_VERSION" \\
       "busybox-binsh>=$BUSYBOX_MIN_VERSION" "ssl_client>=$BUSYBOX_MIN_VERSION" \\
       jq openssl su-exec tini'''


def version(value):
    if not re.fullmatch(r"\d+\.\d+\.\d+", value):
        raise ValueError(f"Not a stable three-component version: {value!r}")
    return tuple(map(int, value.split(".")))


def apk_version(value):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)-r(\d+)", value)
    if not match:
        raise ValueError(f"Not a stable BusyBox package revision: {value!r}")
    return tuple(map(int, match.groups()))


def alpine_branch(image):
    release = subprocess.check_output([
        "docker", "run", "--rm", "--network", "none", "--entrypoint", "/bin/cat",
        image, "/etc/alpine-release",
    ], text=True).strip()
    match = re.fullmatch(r"(\d+\.\d+)\.\d+", release)
    if not match:
        raise ValueError(f"Expected a stable Alpine release, got {release!r}")
    return match[1]


def busybox_versions(index):
    versions = {}
    for package in index.split("\n\n"):
        fields = dict(line.split(":", 1) for line in package.splitlines() if ":" in line)
        if fields.get("P") in BUSYBOX_PACKAGES:
            name, value = fields["P"], fields["V"]
            apk_version(value)
            if name in versions:
                raise ValueError(f"Duplicate {name} in Alpine package index")
            versions[name] = value
    if set(versions) != set(BUSYBOX_PACKAGES):
        raise ValueError("Alpine main index is missing BusyBox package metadata")
    return versions


def busybox_floor(branch):
    if not re.fullmatch(r"\d+\.\d+", branch):
        raise ValueError("Expected an Alpine stable release branch")
    available = []
    for arch in ("x86_64", "aarch64"):
        url = f"{ALPINE_INDEX}/v{branch}/main/{arch}/APKINDEX.tar.gz"
        with urlopen(url, timeout=30) as response:
            data = response.read()
        with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
            index = archive.extractfile("APKINDEX").read().decode("utf-8")
        versions = busybox_versions(index)
        available.extend(versions.values())
        print(f"Alpine {branch} {arch}: " + ", ".join(f"{name}={value}" for name, value in versions.items()))
    return min(available, key=apk_version)


def plan(root, tag, digest, branch, floor):
    next_version = version(tag)
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("Invalid image digest")
    if not re.fullmatch(r"\d+\.\d+", branch):
        raise ValueError("Expected an Alpine stable release branch")
    apk_version(floor)
    docker = (root / "wealthfolio/Dockerfile").read_text()
    current_tag, current_digest = PIN.search(docker).groups()
    if next_version < version(current_tag):
        return {}
    current_pin = BUSYBOX_PIN.search(docker)
    if current_pin and current_pin[1] == branch:
        # A stale mirror must not lower an already published minimum.
        floor = max(floor, current_pin[2], key=apk_version)
    new_pin = f'ARG ALPINE_BRANCH="{branch}"\nARG BUSYBOX_MIN_VERSION="{floor}"'
    if (tag, digest) == (current_tag, current_digest) and current_pin and current_pin[0] == new_pin:
        return {}

    config = (root / "wealthfolio/config.yaml").read_text()
    current_package = VERSION.search(config)[1]
    major, minor, patch = version(current_package)
    package = f"{major}.{minor}.{patch + 1}"
    if f'ARG BUILD_VERSION="{current_package}"' not in docker:
        raise ValueError("Dockerfile and config.yaml versions differ")

    notes = []
    if (tag, digest) != (current_tag, current_digest):
        notes.append(f"- Update Wealthfolio from `{current_tag}` to `{tag}` with a pinned image digest.")
    if not current_pin or current_pin[0] != new_pin:
        notes.append(f"- Require BusyBox, busybox-binsh and ssl_client `{floor}` or newer from Alpine {branch}.")
    if current_pin:
        docker = BUSYBOX_PIN.sub(new_pin, docker)
    else:
        # Migrate the original Dockerfile on its first tested package release.
        if docker.count(OLD_APK) != 1 or docker.count("ARG BUILD_ARCH\n") != 1:
            raise ValueError("Unexpected Wealthfolio Dockerfile layout")
        docker = docker.replace("ARG BUILD_ARCH\n", f"ARG BUILD_ARCH\n{new_pin}\n")
        docker = docker.replace(OLD_APK, MINIMUM_APK)

    changelog = (root / "wealthfolio/CHANGELOG.md").read_text()
    return {
        "wealthfolio/Dockerfile": PIN.sub(f"FROM {IMAGE}:{tag}@{digest}", docker).replace(
            f'ARG BUILD_VERSION="{current_package}"', f'ARG BUILD_VERSION="{package}"'
        ),
        "wealthfolio/config.yaml": VERSION.sub(f'version: "{package}"', config),
        "wealthfolio/CHANGELOG.md": changelog.replace(
            "# Changelog\n",
            f"# Changelog\n\n## {package}\n\n" + "\n".join(notes) + "\n",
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
    docker = (root / "wealthfolio/Dockerfile").read_text()
    current, current_digest = PIN.search(docker).groups()
    current_pin = BUSYBOX_PIN.search(docker)
    if version(tag) > version(current):
        digest = image_digest(tag)
    else:
        tag, digest = current, current_digest
    branch = current_pin[1] if tag == current and current_pin else alpine_branch(f"{IMAGE}:{tag}@{digest}")
    floor = busybox_floor(branch)
    changes = plan(root, tag, digest, branch, floor)
    for name, content in changes.items():
        (root / name).write_text(content)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            output.write(f"changed={str(bool(changes)).lower()}\n")
            if changes:
                selected_floor = BUSYBOX_PIN.search(changes["wealthfolio/Dockerfile"])[2]
                output.write(f"tag={tag}\nbusybox={selected_floor}\ntarget={tag}-busybox-{selected_floor}-{digest[7:19]}\n")
    print(f"Wealthfolio {tag}, BusyBox common minimum {floor}: {'updated' if changes else 'no update'}")


if __name__ == "__main__":
    main()
