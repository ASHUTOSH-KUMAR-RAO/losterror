# Releasing

Pushing a tag such as `v0.1.1` runs
[release.yml](../.github/workflows/release.yml). No token or password is stored
anywhere: PyPI and TestPyPI trust the workflow itself (Trusted Publishing).

`check` → `quality` and `test` → `build` → `testpypi` → `verify` → `pypi`
(waits for approval) → `github-release` → `major-tag`

## Set up once

1. On [PyPI](https://pypi.org/manage/account/publishing/) and on
   [TestPyPI](https://test.pypi.org/manage/account/publishing/), a separate
   account, add a pending publisher for GitHub:

   | Field             | PyPI                  | TestPyPI              |
   | ----------------- | --------------------- | --------------------- |
   | PyPI Project Name | `losterror`           | `losterror`           |
   | Owner             | `ASHUTOSH-KUMAR-RAO`  | `ASHUTOSH-KUMAR-RAO`  |
   | Repository name   | `losterror`           | `losterror`           |
   | Workflow name     | `release.yml`         | `release.yml`         |
   | Environment name  | `pypi`                | `testpypi`            |

   A pending publisher does not reserve the name. Release soon after adding it.

2. In the repository's environment settings, `testpypi` and `pypi` are limited
   to tags matching `v*.*.*`, and `pypi` has a required reviewer.
3. A tag ruleset, "Version tags: admin only", lets only repository admins create,
   move or delete tags matching `v*`. It leaves out `v0`, so that the workflow
   can move it.

## Release

1. In a pull request, set `version` in `pyproject.toml`, run `uv lock`, and add a
   `## [X.Y.Z] - YYYY-MM-DD` entry to `CHANGELOG.md` with that day's date. Before `1.0.0`, also add
   `refs/tags/v1` to the tag ruleset's exclusions, or `major-tag` cannot create
   `v1`.
2. Merge it and wait for CI on `main` to pass.
3. Tag that commit and push only the tag:

   ```sh
   git switch main && git pull --ff-only
   git tag -a v0.1.1 -m v0.1.1
   git push origin v0.1.1
   ```

4. When the run waits at `pypi`, check that `verify` passed and that the commit
   is the one you meant, then approve. Rejecting stops the release with nothing
   on PyPI.
5. Afterwards, try it: `uvx losterror@0.1.1 --version`.
6. In a pull request, set the GitHub Action pin in [upgrading.md](upgrading.md)
   to the full commit of the new tag, printed by `git rev-parse v0.1.1^{commit}`.
   That commit exists only after the release pull request is merged, so the
   release pull request pins the tag's name instead.

## A run that failed

- A passing problem, such as a network error: re-run the **failed jobs** only,
  so the files already built are published. Those files are kept as long as the
  run's artifacts.
- Something in the code or the workflow, before `pypi`: fix it and release the
  next patch version. TestPyPI never takes a new file under an old name, so
  `verify` rejects a rebuild of the same version that differs.
- `major-tag` failed: GitHub may refuse the workflow's token when the tagged
  commit's workflow files differ from those on `main`. Move the tag yourself:

  ```sh
  git tag -f v0 v0.1.1 && git push -f origin refs/tags/v0
  ```

## A bad release

A version on PyPI cannot be replaced, and its number cannot be used again.

1. **Yank** it on PyPI (project → Releases → Options → Yank) and give the
   reason. Installs that pin that exact version still work; others skip it. Do
   not delete it.
2. Move `v0` back, so the GitHub Action stops using it:

   ```sh
   git tag -f v0 vGOOD && git push -f origin refs/tags/v0
   ```

   If it was the first release, delete `v0`: `git push origin :refs/tags/v0`.
3. Mark the GitHub Release: `gh release edit vBAD --prerelease` and say in its
   notes what is wrong.
4. Fix it, with a regression test, and release the next patch version.

If someone else may have published, or a file is harmful: ask PyPI to take it
down (<security@pypi.org>), remove the trusted publisher on both sites, and check
the repository's collaborators, tags, environments and recent workflow runs.

## Pinned tools

Actions are pinned to commit SHAs. The build backend is pinned with hashes in
`scripts/build-constraints.txt`. To update it:

```sh
echo hatchling | uv pip compile - --universal --generate-hashes \
  --python-version 3.11 --no-header --no-annotate -o scripts/build-constraints.txt
```
