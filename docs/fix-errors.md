# Fix a swallowed stream error

By the time a stream fails, your server has already answered with status 200. An
`except` block that only logs then ends the response normally, and the user is
left with half an answer. This is what [LE001](rules/LE001.md) looks for.

## OpenAI: before

```python
import json
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from pydantic import BaseModel

app = FastAPI()
client = AsyncOpenAI()
logger = logging.getLogger(__name__)


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    try:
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
    except Exception:  # LE001
        logger.exception("chat stream failed")


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## OpenAI: after

Send an `error` event from the handler. Keep the details in your log: an
exception message can hold things your user should not see.

```python
import json
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from pydantic import BaseModel

app = FastAPI()
client = AsyncOpenAI()
logger = logging.getLogger(__name__)


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    try:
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
    except Exception:
        logger.exception("chat stream failed")
        yield event("error", {"message": "The answer was interrupted."})


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## Anthropic: before

```python
import json
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from anthropic import AsyncAnthropic
from pydantic import BaseModel

app = FastAPI()
client = AsyncAnthropic()
logger = logging.getLogger(__name__)


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    try:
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
    except Exception:  # LE001
        logger.exception("chat stream failed")


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## Anthropic: after

```python
import json
import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from anthropic import AsyncAnthropic
from pydantic import BaseModel

app = FastAPI()
client = AsyncAnthropic()
logger = logging.getLogger(__name__)


class Question(BaseModel):
    text: str


def event(name: str, data: dict) -> str:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n"


async def answer(question: str):
    try:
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
    except Exception:
        logger.exception("chat stream failed")
        yield event("error", {"message": "The answer was interrupted."})


@app.post("/chat")
def chat(question: Question):
    return StreamingResponse(answer(question.text), media_type="text/event-stream")
```

## In the frontend

Handle the `error` event, and treat a stream that ends without `done` as failed.
[The function in the cut-off guide](fix-cut-off.md#in-the-frontend) does both.
Keep the text that already arrived, mark it as incomplete and offer to try again.

> [!WARNING]
> Keep a broad `except` here. A clause for the SDK's errors alone lets anything
> else, such as a bug in your own code inside the loop, end the stream unsaid.
