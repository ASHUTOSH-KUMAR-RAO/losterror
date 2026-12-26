### ❌ LostError: 2 silent failures in this pull request

**API error** → `app.py:21` → **swallowed** → user sees half an answer or none

**Fix:** Send the client an error event from the handler, or re-raise. ([LE001](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE001.md), error)

<details>
<summary>Show code</summary>

Your code, from line 20:

```python
            yield chunk.choices[0].delta.content or ""
    except Exception as e:
        logger.error(e)


@app.post("/chat")
```

One way to fix it:

```python
except Exception as e:
    logger.error(e)
    yield 'event: error\ndata: {"message": "the answer was interrupted"}\n\n'
```

</details>

**token limit** → `app.py:19` → **reason dropped** → user sees half an answer

**Fix:** Check finish_reason or stop_reason and tell the caller it was cut off. ([LE003](https://github.com/ASHUTOSH-KUMAR-RAO/losterror/blob/main/docs/rules/LE003.md), warning)

<details>
<summary>Show code</summary>

Your code, from line 18:

```python
    )
    async for chunk in stream:
        yield chunk.choices[0].delta.content or ""
except Exception as e:
    logger.error(e)
```

One way to fix it:

```python
# OpenAI: after yielding the text of each chunk
if chunk.choices[0].finish_reason == "length":
    yield "\n\n[cut off at the token limit]"

# Anthropic: after the loop over stream.text_stream
if stream.get_final_message().stop_reason == "max_tokens":
    yield "\n\n[cut off at the token limit]"
```

</details>

<sub>LostError checks the Python files this pull request changes, one file at a time.</sub>
