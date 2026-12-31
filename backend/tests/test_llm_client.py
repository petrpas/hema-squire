"""The model's client under work that runs behind requests: each piece in a
thread, and so an event loop, of its own (app.llm.get_model)."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from pydantic_ai import Agent
from pydantic_ai.settings import ModelSettings

from app.config import settings
from app.llm import get_model


class Anthropic(BaseHTTPRequestHandler):
    """Answers every message with "ok", and keeps the connection open for a
    client that wants it."""

    protocol_version = "HTTP/1.1"
    # four calls at once are answered together, so each has its own connection
    together = threading.Barrier(4)

    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_POST(self) -> None:
        asked = json.loads(self.rfile.read(int(self.headers["content-length"])))
        self.together.wait(timeout=5)
        answer = json.dumps(
            {
                "id": "msg",
                "type": "message",
                "role": "assistant",
                "model": asked["model"],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
                "content": [{"type": "text", "text": "ok"}],
            }
        ).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)


@pytest.fixture
def anthropic(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Anthropic)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(settings, "anthropic_api_key", "a key of no account")
    yield
    server.shutdown()
    server.server_close()


def test_calls_behind_requests_do_not_share_a_connection(anthropic):
    def call(_: int) -> str:
        # a set limit, without which the answer would be asked for as a stream
        agent = Agent(get_model(), model_settings=ModelSettings(max_tokens=100))
        return agent.run_sync("?").output

    for _ in range(3):
        with ThreadPoolExecutor(4) as threads:
            assert list(threads.map(call, range(4))) == ["ok"] * 4
