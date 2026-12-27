# Why LLM errors stay hidden

A streamed answer goes to the browser a piece at a time. The first piece is sent
with status 200, so nothing that goes wrong afterwards can change the status. If
your code does not say what happened, the browser sees a response that ended.

## The ways a stream fails

| What happens | What the user sees | Checked by LostError |
| ------------ | ------------------ | -------------------- |
| The answer reaches the token limit and nobody reads why the stream ended | Text that stops mid-sentence and looks finished | [LE003](rules/LE003.md) |
| The provider raises an error mid-stream and an `except` block only logs it | Half an answer, or nothing, with no error | [LE001](rules/LE001.md) |
| The server sends an error event and the client has no handler for it | The same: the answer just stops | Not yet (LE002, planned) |
| A content filter or a refusal ends the answer and the reason is read but ignored | A short or partial answer with no explanation | No |
| The error is not caught and the connection breaks | Whatever your frontend does with a broken request | No |

## Why it gets past you

- **Nothing crashes.** The request completes, so your error tracker may see only
  a log line, or nothing.
- **It depends on the input.** A token limit is reached by long answers, which a
  short test question does not produce.
- **The code looks careful.** An `except` around a stream reads like error
  handling, even when nothing reaches the user.

## What to do

Tell the browser how every stream ended. [Fix a cut-off answer](fix-cut-off.md)
and [fix a swallowed stream error](fix-errors.md) show how, for both SDKs.
