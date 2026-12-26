def history(messages: list[dict[str, str]], limit: int = 20):
    return messages[-limit:]
