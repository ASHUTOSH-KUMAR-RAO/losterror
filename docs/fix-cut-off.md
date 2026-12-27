# Fix a cut-off answer

A model stops when it reaches its token limit, often in the middle of a sentence.
The stream then closes like any other, so your code has to ask why it stopped and
tell the browser. This is what [LE003](rules/LE003.md) looks for.

The servers below send server-sent events named `text`, `cut_off` and `done`. The
[error guide](fix-errors.md) adds `error`.

## OpenAI: before

The answer is streamed on and the reason is never read.

```python
import json

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from pydantic import BaseModel

app = FastAPI()
client = AsyncOpenAI()


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    stream = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": question}],
        stream=True,
    )
    async for chunk in stream:  # LE003
        choice = chunk.choices[0]
        if choice.delta.content:
            yield event("text", {"text": choice.delta.content})
    yield event("done", {})


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## OpenAI: after

Read `finish_reason` on each chunk. The value `length` means the token limit.

```python
import json

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from pydantic import BaseModel

app = FastAPI()
client = AsyncOpenAI()


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    stream = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": question}],
        stream=True,
    )
    async for chunk in stream:
        choice = chunk.choices[0]
        if choice.delta.content:
            yield event("text", {"text": choice.delta.content})
        if choice.finish_reason == "length":
            yield event("cut_off", {})
    yield event("done", {})


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## Anthropic: before

```python
import json

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from anthropic import AsyncAnthropic
from pydantic import BaseModel

app = FastAPI()
client = AsyncAnthropic()


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    async with client.messages.stream(
        model="claude-haiku-5-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": question}],
    ) as stream:
        async for text in stream.text_stream:  # LE003
            yield event("text", {"text": text})
    yield event("done", {})


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## Anthropic: after

Ask the stream for its final message once the text has ended. Its `stop_reason`
is `max_tokens` when the answer hit the limit.

```python
import json

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from anthropic import AsyncAnthropic
from pydantic import BaseModel

app = FastAPI()
client = AsyncAnthropic()


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    async with client.messages.stream(
        model="claude-haiku-5-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": question}],
    ) as stream:
        async for text in stream.text_stream:
            yield event("text", {"text": text})
        message = await stream.get_final_message()
        if message.stop_reason == "max_tokens":
            yield event("cut_off", {})
    yield event("done", {})


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## In the frontend

Show the text as it arrives, and keep three endings apart: finished, cut off and
failed. A stream that closes without a `done` event is a failure too.

```js
async function ask(question, view) {
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: question }),
    });
    if (!response.ok) return view.failed("The request failed.");
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop(); // the last one may not be whole yet
      for (const block of blocks) {
        const name = /^event: (.+)$/m.exec(block)[1];
        const data = JSON.parse(/^data: (.+)$/m.exec(block)[1]);
        if (name === "text") view.text(data.text);
        if (name === "cut_off") view.cutOff();
        if (name === "error") return view.failed(data.message);
        if (name === "done") return view.done();
      }
    }
  } catch {
    // The network failed. Fall through: the answer is not whole.
  }
  view.failed("The connection ended before the answer did.");
}
```

`view` is your own interface, with four functions: `text`, `cutOff`, `done` and
`failed`. On `cutOff`, say next to the answer that it is not complete.

> [!NOTE]
> LostError reads Python only. It does not check this JavaScript, or whether your
> frontend handles any of these events.

## Other reasons to stop

The token limit is not the only one. OpenAI uses `content_filter` when a filter
cut the answer, and Anthropic has reasons such as `refusal`. Decide what your
user should see for each. LE003 only checks that a reason is read, not which
values you handle.
