"""The checks of a release, run by .github/workflows/release.yml.

Standard library only. See docs/releasing.md.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

NAME = "losterror"
_TAG = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
# What a smoke scan must report: a stream whose stop reason nothing reads.
_SAMPLE = """\
def generate():
    for chunk in client.chat.completions.create(model="m", stream=True):
        yield chunk.choices[0].delta.content
"""


class ReleaseError(Exception):
    pass


def notes(changelog: str, version: str) -> str:
    """The entry of a dated version in CHANGELOG.md."""
    heading = rf"^## \[{re.escape(version)}\] - \d{{4}}-\d\d-\d\d[ \t]*$"
    found = re.search(rf"{heading}\n(.*?)(?=^## |^\[|\Z)", changelog, re.M | re.S)
    if not found or not found[1].strip():
        raise ReleaseError(
            f"CHANGELOG.md needs a filled '## [{version}] - YYYY-MM-DD' entry"
        )
    return found[1].strip() + "\n"


def _git(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - no shell
        ["git", *arguments],  # noqa: S607
        cwd=root,
        capture_output=True,
        text=True,
    )


def check(root: Path, tag: str, main: str = "origin/main") -> str:
    """Fail unless the tag, the version, the changelog and main agree."""
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    version: str = project["project"]["version"]
    if not _TAG.fullmatch(tag) or tag != f"v{version}":
        raise ReleaseError(
            f"tag {tag} does not match version {version} in pyproject.toml"
        )
    notes((root / "CHANGELOG.md").read_text(encoding="utf-8"), version)
    if _git(root, "merge-base", "--is-ancestor", "HEAD", main).returncode:
        raise ReleaseError(f"the tagged commit is not on {main}")
    return version


def major_tag(tag: str, tags: list[str]) -> str | None:
    """The tag such as v0 to move to ``tag``, unless a newer release exists."""
    found = _TAG.fullmatch(tag)
    if not found:
        raise ReleaseError(f"{tag} is not a version tag")
    new = tuple(map(int, found.groups()))
    for other in filter(None, map(_TAG.fullmatch, tags)):
        old = tuple(map(int, other.groups()))
        if old[0] == new[0] and old > new:
            return None
    return f"v{new[0]}"


def _get(url: str) -> bytes:
    if not url.startswith("https://"):
        raise ReleaseError(f"not an https URL: {url}")
    with urllib.request.urlopen(url, timeout=30) as answer:  # noqa: S310
        data: bytes = answer.read()
    return data


def verify(
    index: str, version: str, dist: Path, download: Path | None = None, tries: int = 30
) -> None:
    """Fail unless ``index`` serves exactly the files in ``dist``.

    With ``download``, also fetch the wheel from the index into that directory.
    """
    built = {
        file.name: hashlib.sha256(file.read_bytes()).hexdigest()
        for file in dist.iterdir()
    }
    if not built:
        raise ReleaseError(f"no files in {dist}")
    url = f"{index}/pypi/{NAME}/{version}/json"
    served: dict[str, tuple[str, str]] = {}
    # An index can take a while to list a new upload.
    for attempt in range(tries):
        try:
            served = {
                file["filename"]: (file["digests"]["sha256"], file["url"])
                for file in json.loads(_get(url))["urls"]
            }
        except urllib.error.URLError as error:
            print(f"{url}: {error}", file=sys.stderr)
        if served.keys() >= built.keys():
            break
        if attempt + 1 < tries:
            time.sleep(10)
    hashes = {name: digest for name, (digest, _) in served.items()}
    if hashes != built:
        raise ReleaseError(
            f"{index} does not serve the built files.\nbuilt:  {built}\n"
            f"served: {hashes}"
        )
    if download:
        download.mkdir(parents=True, exist_ok=True)
        for name, (digest, file_url) in served.items():
            if name.endswith(".whl"):
                data = _get(file_url)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise ReleaseError(f"{name} was changed on the way")
                (download / name).write_bytes(data)


def smoke(command: str, version: str) -> None:
    """Scan a sample with an installed ``losterror`` and check the report."""
    with tempfile.TemporaryDirectory() as directory:
        (Path(directory) / "app.py").write_text(_SAMPLE, encoding="utf-8")
        done = subprocess.run(  # noqa: S603 - no shell
            [command, "scan", ".", "--format", "json"],
            cwd=directory,
            capture_output=True,
            text=True,
        )
    if done.returncode != 1:
        raise ReleaseError(f"scan exited {done.returncode}, not 1: {done.stderr}")
    report = json.loads(done.stdout)
    rules = [finding["rule"] for finding in report["findings"]]
    if (report["tool_version"], rules) != (version, ["LE003"]):
        raise ReleaseError(f"unexpected report: {report}")
    print(f"losterror {version} scanned the sample and found LE003")


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "notes", "major-tag", "verify", "smoke"):
        sub = commands.add_parser(name)
        if name in ("check", "major-tag"):
            sub.add_argument("tag")
        if name == "smoke":
            sub.add_argument("executable")
        if name == "verify":
            sub.add_argument("index")
        if name in ("notes", "verify", "smoke"):
            sub.add_argument("version")
        if name == "verify":
            sub.add_argument("dist", type=Path)
            sub.add_argument("--download", type=Path)
    args = parser.parse_args(arguments)
    root = Path.cwd()
    try:
        if args.command == "check":
            print(check(root, args.tag))
        elif args.command == "notes":
            changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            sys.stdout.write(notes(changelog, args.version))
        elif args.command == "major-tag":
            listed = _git(root, "tag", "--list")
            if listed.returncode:
                raise ReleaseError(listed.stderr)
            print(major_tag(args.tag, listed.stdout.split()) or "")
        elif args.command == "verify":
            verify(args.index, args.version, args.dist, args.download)
        else:
            smoke(args.executable, args.version)
    except ReleaseError as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main()
