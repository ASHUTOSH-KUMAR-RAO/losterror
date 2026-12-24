"""Ignore rules are matched by our own code, so check it against real git."""

import os
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from losterror.core.config import Config
from losterror.engine.discovery import discover

GIT = shutil.which("git")
ATOMS = ["a", "b", "c.py", "d.ts", "*", "**", "*.py", "*.ts", "?", "[ab]"]
TREES = 40


def pattern(rng: random.Random) -> str:
    parts = [rng.choice(ATOMS) for _ in range(rng.choice([1, 1, 1, 2, 2, 3]))]
    start = rng.choice(["", "", "", "!", "!"]) + rng.choice(["", "", "/"])
    return start + "/".join(parts) + rng.choice(["", "", "", "/", "/*", "/**"])


def make_tree(root: Path, rng: random.Random) -> None:
    directories = {root}
    for _ in range(8):
        directory = root
        for _ in range(rng.randint(0, 3)):
            directory /= rng.choice(["a", "b", "x"])
            directories.add(directory)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / rng.choice(["c.py", "d.ts", "e.py"])).write_text("")
    for directory in sorted(directories):
        if directory == root or rng.random() < 0.3:
            lines = [pattern(rng) for _ in range(rng.randint(1, 4))]
            (directory / ".gitignore").write_text("\n".join(lines))


@pytest.mark.skipif(GIT is None, reason="git is not installed")
def test_ignore_rules_match_git(tmp_path: Path) -> None:
    assert GIT is not None
    rng = random.Random(0)  # noqa: S311 - repeatable trees, not a secret
    repo = tmp_path / "repo"
    # Each tree has its own .gitignore files, so one git call checks them all.
    for number in range(TREES):
        make_tree(repo / f"t{number:03}", rng)
    # Keep the user's git settings, and any hook's GIT_DIR, out of the result.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def git(*args: str) -> str:
        options = ["-c", f"core.excludesFile={os.devnull}"]
        options += ["-c", "core.ignorecase=false"]
        return subprocess.run(  # noqa: S603 - git, on trees this test made
            [GIT, "-C", str(repo), *options, *args],
            check=True,
            capture_output=True,
            encoding="utf-8",
            env=env,
        ).stdout

    git("init", "--quiet", "--template=")
    listed = git("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    expected = sorted(p for p in listed if p.endswith((".py", ".ts")))

    found = [file.path for file in discover(repo, Config()).files]

    assert found == expected
    # The trees must exercise both outcomes, or the comparison proves little.
    assert 0 < len(found) < len([*repo.rglob("*.py"), *repo.rglob("*.ts")])
