import json


def format_response(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def error_body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}
