"""The release checks, and what the workflows and the README promise."""

import hashlib
import html
import json
import re
import shutil
import subprocess
import urllib.error
from importlib.metadata import version
from pathlib import Path

import pytest
from typer.testing import CliRunner

import release
from losterror.cli.main import app as cli

ROOT = Path(__file__).parent.parent
REPOSITORY = "https://github.com/ASHUTOSH-KUMAR-RAO/losterror"


def git(root: Path, *arguments: str) -> None:
    identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(  # noqa: S603
        ["git", *identity, *arguments],  # noqa: S607
        cwd=root,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n')
    (tmp_path / "CHANGELOG.md").write_text("## [1.2.3] - 2026-01-02\n\nNews.\n")
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-m", "one")
    return tmp_path


def test_a_matching_release(project: Path) -> None:
    assert release.check(project, "v1.2.3", "main") == "1.2.3"


@pytest.mark.parametrize("tag", ["v1.2.4", "1.2.3", "v1.2", "v1"])
def test_a_tag_that_is_not_the_version(project: Path, tag: str) -> None:
    with pytest.raises(release.ReleaseError, match="does not match"):
        release.check(project, tag, "main")


@pytest.mark.parametrize(
    "changelog",
    [
        "## [1.2.2] - 2026-01-02\n\nOld.\n",
        "## [1.2.3] - Unreleased\n\nNews.\n",
        "## [1.2.3] - 2026-01-02\n\n## [1.2.2] - 2025-01-01\n\nOld.\n",
    ],
)
def test_a_changelog_without_the_entry(project: Path, changelog: str) -> None:
    (project / "CHANGELOG.md").write_text(changelog)

    with pytest.raises(release.ReleaseError, match="CHANGELOG"):
        release.check(project, "v1.2.3", "main")


def test_a_commit_that_is_not_on_main(project: Path) -> None:
    git(project, "switch", "-c", "side")
    git(project, "commit", "--allow-empty", "-m", "two")

    with pytest.raises(release.ReleaseError, match="not on main"):
        release.check(project, "v1.2.3", "main")


def test_this_repository_is_ready_to_release() -> None:
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    assert "LE003" in release.notes(changelog, version("losterror"))


@pytest.mark.parametrize(
    ("tag", "tags", "moved"),
    [
        ("v0.1.0", ["v0.1.0"], "v0"),
        ("v0.10.0", ["v0.9.0", "v0.10.0", "v0"], "v0"),
        ("v0.1.1", ["v0.1.1", "v0.2.0"], None),
        ("v0.2.0", ["v0.2.0", "v1.0.0"], "v0"),
        ("v1.0.0", ["v0.2.0", "v1.0.0"], "v1"),
    ],
)
def test_major_tag(tag: str, tags: list[str], moved: str | None) -> None:
    assert release.major_tag(tag, tags) == moved


WHEEL, SDIST = "losterror-1-py3-none-any.whl", "losterror-1.tar.gz"
FILES = {WHEEL: b"wheel", SDIST: b"sdist"}


def index(
    monkeypatch: pytest.MonkeyPatch,
    served: dict[str, bytes],
    wheel: bytes = b"wheel",
) -> None:
    urls = [
        {
            "filename": name,
            "digests": {"sha256": hashlib.sha256(data).hexdigest()},
            "url": f"https://files.example/{name}",
        }
        for name, data in served.items()
    ]

    def get(url: str) -> bytes:
        if url.endswith("/json"):
            if not urls:
                raise urllib.error.URLError("404")
            return json.dumps({"urls": urls}).encode()
        return wheel

    monkeypatch.setattr(release, "_get", get)


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    directory = tmp_path / "dist"
    directory.mkdir()
    for name, data in FILES.items():
        (directory / name).write_bytes(data)
    return directory


def test_verify_downloads_the_served_wheel(
    dist: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index(monkeypatch, FILES)

    release.verify("https://i", "1", dist, tmp_path / "got", tries=1)

    assert [f.name for f in (tmp_path / "got").iterdir()] == [WHEEL]


@pytest.mark.parametrize(
    "served",
    [
        {},
        {WHEEL: b"wheel"},
        {WHEEL: b"other", SDIST: b"sdist"},
        {**FILES, "losterror-1-extra.whl": b"x"},
    ],
)
def test_verify_rejects_other_files(
    dist: Path, served: dict[str, bytes], monkeypatch: pytest.MonkeyPatch
) -> None:
    index(monkeypatch, served)

    with pytest.raises(release.ReleaseError, match="does not serve"):
        release.verify("https://i", "1", dist, tries=1)


def test_verify_rejects_a_changed_download(
    dist: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index(monkeypatch, FILES, wheel=b"tampered")

    with pytest.raises(release.ReleaseError, match="changed on the way"):
        release.verify("https://i", "1", dist, tmp_path / "got", tries=1)


def test_smoke_scans_with_the_installed_command() -> None:
    command = shutil.which("losterror")
    assert command

    release.smoke(command, version("losterror"))

    with pytest.raises(release.ReleaseError, match="unexpected report"):
        release.smoke(command, "9.9.9")


def test_a_failure_is_one_line_and_no_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(ROOT)

    with pytest.raises(SystemExit, match=r"error: tag v9\.9\.9"):
        release.main(["check", "v9.9.9"])


def test_every_action_is_pinned_to_a_commit() -> None:
    files = [ROOT / "action.yml", *(ROOT / ".github/workflows").glob("*.yml")]
    used = [
        line
        for file in files
        for line in re.findall(r"uses: (.+)", file.read_text(encoding="utf-8"))
    ]

    assert used
    assert [u for u in used if not re.fullmatch(r"\S+@[0-9a-f]{40} # v\S+", u)] == []


def test_a_release_tests_all_that_main_and_the_weekly_run_test() -> None:
    def matrix(name: str) -> set[tuple[str, str]]:
        text = (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
        pair = r'\{ ?"?os"?: "?([\w-]+)"?, "?python"?: "([\d.]+)" ?\}'
        return set(re.findall(pair, text))

    assert len(matrix("release.yml")) == 7
    assert matrix("release.yml") == matrix("ci.yml") | matrix("macos.yml")
    # macOS runners are scarce, so no push may wait for one.
    assert not any("macos" in os for os, _ in matrix("ci.yml"))


def test_readme_links_work_on_pypi() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)]+)\)", readme)

    # PyPI resolves no relative link, and gives headings no anchor.
    assert [link for link in links if not link.startswith("https://")] == []
    for link in links:
        if link.startswith(f"{REPOSITORY}/blob/main/"):
            path = link.removeprefix(f"{REPOSITORY}/blob/main/").split("#")[0]
            assert (ROOT / path).is_file(), link


def test_the_readme_demo_is_real(tmp_path: Path) -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    demo = readme.split("<summary>")[1].split("</details>")[0]
    app, _, shown = re.findall(r"```\w*\n(.*?)```", demo, re.S)
    (tmp_path / "app.py").write_text(app, encoding="utf-8")

    result = CliRunner().invoke(cli, ["scan", str(tmp_path)], env={"COLUMNS": "100"})

    assert result.exit_code == 1
    assert [line.rstrip() for line in result.output.rstrip().splitlines()] == [
        line.rstrip() for line in shown.rstrip().splitlines()
    ]


def test_the_readme_fix_fixes_the_readme_app(tmp_path: Path) -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    part = readme.split("## Before and after")[1]
    before, after, app = re.findall(r"```python\n(.*?)```", part, re.S)[:3]
    assert before in app
    (tmp_path / "app.py").write_text(app.replace(before, after), encoding="utf-8")

    result = CliRunner().invoke(cli, ["scan", str(tmp_path)])

    assert result.exit_code == 0
    assert "0 findings. 0 ignored." in result.output
    assert "`0 findings. 0 ignored. Scanned 1 Python file, skipped 0.`" in readme


def test_the_readme_animation_shows_the_real_scan() -> None:
    svg = (ROOT / ".github/readme/demo.svg").read_text(encoding="utf-8")
    shown = html.unescape(svg.split("<desc>")[1].split("</desc>")[0])
    sample = ROOT / "website/samples/broken"

    real = CliRunner().invoke(cli, ["scan", str(sample)], env={"COLUMNS": "46"})

    # The terminal wraps lines, so only the words are compared.
    assert shown.split() == real.output.split()


def test_the_readme_animation_cuts_no_finding() -> None:
    svg = (ROOT / ".github/readme/demo.svg").read_text(encoding="utf-8")
    words = html.unescape(svg.split("<desc>")[1].split("</desc>")[0])
    findings = re.findall(r"^(?:warning|error) LE.*?^Docs: .*?\n\n", words, re.S | re.M)
    clip = re.search(r'<clipPath id="c"><rect [^>]*height="(\d+)"', svg)
    assert clip
    window, part = divmod(int(clip[1]), 19)  # the height of one row

    assert part == 0, "the window ends in the middle of a row"
    assert len(findings) == 2
    for finding in findings:
        # The terminal is 46 characters wide and wraps what is longer.
        lines = finding.rstrip().split("\n")
        assert sum(max(1, -(-len(line) // 46)) for line in lines) <= window


def test_readme_images_have_alt_text_and_exist() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    images = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", readme)
    tags = re.findall(r'<img src="([^"]+)" width="\d+" alt="([^"]+)">', readme)
    assert len(tags) == readme.count("<img")
    images += [(alt, source) for source, alt in tags]
    raw = f"{REPOSITORY.replace('github.com', 'raw.githubusercontent.com')}/main/"

    for alt, source in images:
        assert alt, source
        assert source.startswith("https://"), source
        if source.startswith(raw):
            assert (ROOT / source.removeprefix(raw)).is_file(), source
    assert sum(source.startswith(raw) for _, source in images) == 4


def test_old_readme_anchors_still_work() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    headings = re.findall(r"^##+ (.+)$", readme, re.M)
    anchors = {title.lower().replace(" ", "-") for title in headings}
    anchors |= set(re.findall(r'<a name="([^"]+)">', readme))

    assert anchors >= {
        "status",
        "demo",
        "quick-start",
        "what-it-catches",
        "limits",
        "github-action",
        "what-you-see",
        "permissions",
        "output-and-options",
        "silencing-a-finding",
        "secrets",
        "documentation",
        "contributing",
        "license",
    }
