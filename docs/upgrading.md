# Upgrading and releases

## Upgrade or pin a version

| How you run it | Get the latest | Stay on 0.1.0 |
| -------------- | -------------- | ------------- |
| uvx | `uvx losterror@latest scan .` | `uvx losterror@0.1.0 scan .` |
| pipx | `pipx upgrade losterror` | `pipx install losterror==0.1.0` |
| pip | `pip install -U losterror` | `pip install losterror==0.1.0` |
| GitHub Action | `uses: ASHUTOSH-KUMAR-RAO/losterror@v0` | `uses: ASHUTOSH-KUMAR-RAO/losterror@0dd0491f6731e61b3007f1edaeabf6bbd5eb6375` |

`v0` is a tag that moves to each new release before 1.0.0. The long value is the
commit of `v0.1.0`, which cannot move.

## Verify a release

Releases are published from this repository's release workflow, with no stored
password, and PyPI holds a signed record of that. This checks a file on PyPI
against it:

```sh
uvx pypi-attestations verify pypi --repository https://github.com/ASHUTOSH-KUMAR-RAO/losterror pypi:losterror-0.1.0-py3-none-any.whl
```

```
OK: losterror-0.1.0-py3-none-any.whl
```

The [GitHub release](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/releases/tag/v0.1.0) carries the same files.

## Follow new releases

- **On GitHub.** On the [repository](https://github.com/ASHUTOSH-KUMAR-RAO/losterror), choose Watch, then Custom, then
  Releases.
- **In a feed reader.** Subscribe to
  [the release feed](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/releases.atom).
- **From PyPI.** Its feed is at `https://pypi.org/rss/project/losterror/releases.xml`.

## Version numbers before 1.0.0

Versions follow Semantic Versioning. Until 1.0.0, a new minor version, such as
0.2.0, may break things: an option, the output or what a rule reports. Pin a
version where a surprise would hurt, such as in CI. Only the latest release gets
[security fixes](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/SECURITY.md).
