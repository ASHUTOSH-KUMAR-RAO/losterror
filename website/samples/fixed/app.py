import logging

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI

app = FastAPI()
client = AsyncOpenAI()
logger = logging.getLogger(__name__)


async def answer(question: str):
    try:
        stream = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": question}],
            stream=True,
        )
        async for chunk in stream:
            yield chunk.choices[0].delta.content or ""
            if chunk.choices[0].finish_reason == "length":
                yield "\n\n[cut off at the token limit]"
    except Exception as e:
        logger.error(e)
        yield "\n\n[the answer was interrupted]"


@app.post("/chat")
async def chat(question: str):
    return StreamingResponse(answer(question))
