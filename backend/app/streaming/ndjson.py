import json


def ndjson_event(payload: dict) -> bytes:
    return (json.dumps(payload) + "\n").encode("utf-8")
