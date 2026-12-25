import time

import pytest

from losterror.core.secrets import MASK, escape, mask

# Built from pieces so that no secret scanner mistakes a fixture for a real key.
BODY = "Ab3dEf6hIj9lMn2pQr5tUv8xYz1" * 2
FAKE_KEYS = [
    "sk-" + BODY,
    "sk-proj-" + BODY,
    "sk-ant-api03-" + BODY,
    "sk_live_" + BODY,
    "rk_test_" + BODY,
    "whsec_" + BODY,
    "ghp_" + BODY,
    "github_pat_" + BODY,
    "glpat-" + BODY,
    "AKIA" + "ABCDEFGH12345678",
    "AIza" + BODY,
    "ya29." + BODY,
    "xoxb-" + BODY,
    "hf_" + BODY,
    "gsk_" + BODY,
    "r8_" + BODY,
    "xai-" + BODY,
    "pplx-" + BODY,
    "npm_" + BODY,
    "pypi-" + BODY,
    f"SG.{BODY[:22]}.{BODY[:40]}",
    f"eyJ{BODY[:20]}.eyJ{BODY[:30]}.{BODY[:30]}",
]


@pytest.mark.parametrize("key", FAKE_KEYS)
def test_key_is_masked_wherever_it_is(key: str) -> None:
    for text in (f"x = f('{key}')", f"# was {key}", f'log("\\n{key}")'):
        assert key not in mask(text)
        assert MASK in mask(text)


@pytest.mark.parametrize(
    "text",
    [
        'password = "hunter2"',
        "DB_PASSWORD: str = 'hunter2'",
        'config = {"api_key": "hunter2"}',
        'os.environ["CLIENT_SECRET"] = "hunter2"',
        'os.getenv("ACCESS_TOKEN", "hunter2")',
        'headers = {"Authorization": "hunter2"}',
        'client = OpenAI(api_key=("hunter2"))',
        'token = f"hunter2{x}"',
        'password = "hun" "hunter2"',
        'if password == "hunter2":',
        'db_pass = "hunter2"',
        'x = """\nexport API_KEY=hunter2\n"""',
        "# password: hunter2",
        "# export API_KEY=hunter2",
        'h = "Bearer hunter2hunter2"',
        'h = "Basic aHVudGVyMjpodW50ZXIy"',
        'url = "postgres://admin:hunter2@db/x"',
        'url = "redis://:hunter2@db"',
        'url = "https://hunter2hunter2hunter2@host/x"',
        'dsn = "Server=x;Password=hunter2;Db=y"',
        'url = "https://x/y?api_key=hunter2"',
        'key = "0123456789abcdef0123456789abcdef"',
    ],
)
def test_secret_by_name_or_place_is_masked(text: str) -> None:
    masked = mask(text)

    assert "hunter2" not in masked
    assert "aHVudGVy" not in masked
    assert "0123456789abcdef" not in masked
    assert MASK in masked


@pytest.mark.parametrize(
    "text",
    [
        "max_tokens = 100",
        "token = response.choices[0]",
        "api_key=api_key,",
        "password: str | None = None",
        'if event.type == "content_block_delta":',
        'yield {"type": "token", "content": text}',
        'model = "claude-3-5-sonnet-20241022"',
        'model = "meta-llama/Llama-3-70b-instruct-turbo-preview"',
        "# uses basic authentication",
        'url = "https://api.example.com/v1/chat"',
        "task_id = 'sk'",
    ],
)
def test_ordinary_code_is_left_alone(text: str) -> None:
    assert mask(text) == text


@pytest.mark.parametrize(
    "text",
    [
        'a\npassword = """\nhunter2\n"""\nb',
        'a\nk = """-----BEGIN RSA PRIVATE KEY-----\nhunter2\n'
        '-----END RSA PRIVATE KEY-----"""\nb',
        "a\n-----BEGIN PRIVATE KEY-----\nhunter2",
        'token = (\n    "hunter2"\n)',
    ],
)
def test_secret_over_several_lines_keeps_the_line_count(text: str) -> None:
    masked = mask(text)

    assert "hunter2" not in masked
    assert masked.count("\n") == text.count("\n")


@pytest.mark.parametrize(
    "piece",
    [
        "password",
        "getenv('token',",
        "password='",
        "eyJ-",
        "SG.",
        "://a:",
        "-----BEGIN ",
        "# pwd=",
        "a",
    ],
)
def test_hostile_text_does_not_stall(piece: str) -> None:
    assert_fast(piece * (512 * 1024 // len(piece)))


@pytest.mark.parametrize(
    "start", ["password", "password:", "password=(", "# pwd:", "bearer", "API_KEY="]
)
def test_long_run_of_spaces_does_not_stall(start: str) -> None:
    assert_fast(start + " " * 512 * 1024)


def assert_fast(text: str) -> None:
    start = time.monotonic()

    mask(text)

    assert time.monotonic() - start < 10


def test_escape() -> None:
    assert escape("a\x1b[2J\r\x00‮\u009bé") == "a\\x1b[2J\\r\\x00\\u202e\\x9bé"
