"""Mask secrets and escape control characters in text taken from a scanned project.

Every pattern is anchored or bounded, runs of spaces included: the text is
hostile, and a pattern that backtracks over it could stall a scan.
"""

import re

MASK = "****"

# Keys that can be told by their own shape.
_TOKEN = re.compile(
    # Not inside a word, but "\n" before a key in a string is not part of it.
    r"(?:(?<![A-Za-z0-9])|(?<=\\[ntr]))(?:"
    r"sk-[\w-]{8,}"  # OpenAI, Anthropic
    r"|(?:sk|rk)_(?:live|test)_\w{8,}|whsec_\w{16,}"  # Stripe
    r"|gh[pousr]_\w{16,}|github_pat_\w{20,}|glpat-[\w-]{16,}"  # GitHub, GitLab
    r"|(?:AKIA|ASIA)[0-9A-Z]{16}"  # AWS access key ID
    r"|AIza[\w-]{30,}|ya29\.[\w-]{20,}"  # Google
    r"|xox[abposr]-[\w-]{10,}"  # Slack
    r"|(?:hf|gsk|r8)_\w{20,}|xai-[\w-]{20,}|pplx-\w{20,}"  # AI providers
    r"|npm_\w{30,}|pypi-[\w-]{40,}"
    r"|SG\.[\w-]{16,64}\.[\w-]{16,64}"  # SendGrid
    r"|eyJ[\w-]{5,2000}\.[\w-]{5,8000}\.[\w-]*"  # JWT
    r")",
    re.ASCII,
)
_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----[\s\S]*?"
    r"(?:-----END [A-Z ]{0,40}PRIVATE KEY(?: BLOCK)?-----|\Z)"
)
# "Bearer x", but not the words "basic authentication".
_AUTH_HEADER = re.compile(
    r"\b((?i:bearer|basic)[ \t]{1,40})(?![a-z]+(?![\w.~+/=-]))[\w.~+/=-]{8,}"
)
_URL_PASSWORD = re.compile(r"(://[^/\s'\"@:]{0,256}:)[^/\s'\"]{1,512}(?=@)")
_URL_TOKEN = re.compile(r"(://)[^/\s'\"@:{}]{16,512}(?=@)")
# "...;Password=x;" and "?api_key=x" inside a connection string or a URL.
_PARAMETER = re.compile(
    r"([;&?](?i:password|pwd|secret|token|sig|api_?key|accountkey|sharedaccesskey)=)"
    r"[^;&\s'\"{}]+"
)

_NAME = (
    r"(?<![\w-])[\w-]{0,60}?"
    r"(?i:passw(?:or)?d|passphrase|pwd|secret|token|credential|authorization|cookie"
    r"|(?<=[_-])pass(?![a-z])"
    r"|(?:api|access|private|account|auth)[_-]?key)"
    r"[\w-]{0,60}"
)
_STRING = (
    r"[rRbBuUfF]{0,2}(?:"
    r'"""[\s\S]*?(?:"""|\Z)'
    r"|'''[\s\S]*?(?:'''|\Z)"
    r'|"(?:\\[\s\S]|[^"\\\n])*"'
    r"|'(?:\\[\s\S]|[^'\\\n])*'"
    r")"
)
# A string given to a secret name: password = "x", {"token": "x"},
# os.getenv("API_KEY", "x"), api_key: str = "x". A comma counts only in such a
# call: {"type": "token", "content": x} gives "content" to nothing.
_NAMED = re.compile(
    rf"({_NAME}(?:[\"']\]?)?[ \t]{{0,40}}"
    rf"(?::[ \t]{{0,8}}[\w\[\]. |]{{1,60}}?[ \t]{{0,8}})?"
    rf"(?:==|!=|:=|=|:)\s{{0,200}}(?:\(\s{{0,200}})?)"
    rf"({_STRING}(?:\s{{0,200}}(?:\+\s{{0,200}})?{_STRING})*)"
)
_DEFAULT = re.compile(
    rf"((?:getenv|setenv|setdefault|add_header|\.get)\(\s{{0,200}}[\"']{_NAME}[\"']"
    rf"\s{{0,40}},\s{{0,200}})({_STRING})"
)
# Unquoted values are only taken from comments: in code they are expressions.
_COMMENT = re.compile(r"#[^\n]*")
_UNQUOTED = re.compile(rf"({_NAME}[ \t]{{0,40}}[=:][ \t]{{0,40}})[^\s\"',;*]{{6,}}")
# "export API_KEY=x" on a line of its own, as in a .env file quoted in a docstring.
_ENV_LINE = re.compile(
    r"^([ \t]{0,40}(?:export[ \t]{1,8})?[A-Z][A-Z0-9_]{0,60}?"
    r"(?:PASSWORD|SECRET|TOKEN|KEY)[A-Z0-9_]{0,60}=)[^\s\"'(){}\[\]]{6,}",
    re.MULTILINE,
)
# Any long quoted run of letters and digits, such as a hex or base64 key.
_QUOTED_BLOB = re.compile(r"(?<=[\"'])[\w+/=-]{32,}(?=[\"'])", re.ASCII)


def is_secret_name(name: str) -> bool:
    """Whether a value given to ``name`` is taken for a secret."""
    return re.fullmatch(_NAME, name) is not None


def mask(text: str) -> str:
    """Replace what looks like a secret. The number of lines does not change."""

    def hide(match: re.Match[str], keep: str = "", replacement: str = MASK) -> str:
        return keep + replacement + "\n" * match[0].count("\n", len(keep))

    text = _PRIVATE_KEY.sub(hide, text)
    for pattern in (_NAMED, _DEFAULT):
        text = pattern.sub(lambda m: hide(m, m[1], f'"{MASK}"'), text)
    text = _TOKEN.sub(hide, text)
    for pattern in (_AUTH_HEADER, _URL_PASSWORD, _URL_TOKEN, _PARAMETER, _ENV_LINE):
        text = pattern.sub(lambda m: hide(m, m[1]), text)
    text = _COMMENT.sub(lambda c: _UNQUOTED.sub(rf"\g<1>{MASK}", c[0]), text)
    return _QUOTED_BLOB.sub(lambda m: MASK if _is_random(m[0]) else m[0], text)


def escape(text: str) -> str:
    """Show control and other unprintable characters as escapes.

    Scanned text could otherwise move the cursor, recolor the terminal or
    reorder what is read (bidirectional overrides).
    """
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in text)


def clean(text: str) -> str:
    """Make a path or a message safe to output."""
    return escape(mask(text))


def _is_random(value: str) -> bool:
    # Words joined by "-", "_" or "/" (model names, paths) have no long run.
    return any(
        len(run) >= 20 and any(c.isdigit() for c in run)
        for run in re.split(r"[+/=_-]", value)
    )
