# Rules

Each rule looks for one way an LLM failure stays hidden from your user.
[About the rules](about.md#at-a-glance) compares them and shows each one running.

## [LE001: error swallowed in a stream](LE001.md)

Severity: error.

A FastAPI stream catches the OpenAI or Anthropic error and only logs it. The
person using your app is never told.

## [LE003: cut-off answer looks complete](LE003.md)

Severity: warning.

The stream stops at the token limit and nobody checks why. Half an answer passes
as a whole one.

## LE002: error event nobody listens for

Planned, not available yet.

The server sends an error event and the React client has no handler for it.
LostError does not check this yet: it reads Python only.
