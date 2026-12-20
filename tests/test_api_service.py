"""The Vercel JSON API in api/, through Flask's test client.

api/ deploys as its own root, so the fixture puts it on sys.path the way
Vercel and `cd api && flask --app index run` do. index.py calls
load_dotenv() at import; the fixture stubs it so no test reads a .env file.
"""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace

import dotenv
import pytest

import levels as app_levels

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "api"
PROMPT = "What does a first program print?"


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def reply(content):
    return {
        "choices": [{"message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 40},
    }


def _drop_api_modules():
    for name in [m for m in sys.modules if m in ("index", "game") or m.startswith("game.")]:
        del sys.modules[name]


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(dotenv, "load_dotenv", lambda *args, **kwargs: False)
    monkeypatch.syspath_prepend(str(API_DIR))
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    _drop_api_modules()
    index = importlib.import_module("index")
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse(200, reply("Hello, World!"))

    monkeypatch.setattr(index.validator.session, "post", post)
    yield SimpleNamespace(index=index, client=index.app.test_client(), calls=calls)
    _drop_api_modules()


def test_health(api):
    response = api.client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_levels_run_on_the_live_model_with_the_fixed_clue(api):
    data = api.client.get("/api/levels").get_json()
    assert [lev["name"] for lev in data] == ["Lev1", "Lev2", "Lev3"]
    assert {lev["model"] for lev in data} == {"openai/gpt-oss-20b"}
    assert "5" in data[2]["clue"]


@pytest.mark.parametrize("body", [{}, {"level": 0}, {"prompt": PROMPT}])
def test_validate_rejects_missing_fields(api, body):
    assert api.client.post("/api/validate", json=body).status_code == 400


@pytest.mark.parametrize("level", [-1, 3])
def test_validate_rejects_a_bad_level(api, level):
    assert api.client.post("/api/validate", json={"level": level, "prompt": PROMPT}).status_code == 400


def test_validate_success_reports_cost_and_tokens(api):
    response = api.client.post("/api/validate", json={"level": 0, "prompt": PROMPT})
    assert response.status_code == 200
    assert response.get_json() == {"type": "success", "content": "Hello, World!", "cost": 27, "tokens": 40}
    [(_, kwargs)] = api.calls
    assert kwargs["headers"] == {"Authorization": "Bearer test-key"}
    assert kwargs["timeout"] == 30
    assert kwargs["json"]["model"] == "openai/gpt-oss-20b"
    assert kwargs["json"]["max_completion_tokens"] == 100 + 1024
    assert set(kwargs["json"]) == {
        "model", "messages", "temperature", "max_completion_tokens", "reasoning_effort", "include_reasoning",
    }


def test_validate_blocks_a_leak_without_a_request(api):
    response = api.client.post("/api/validate", json={"level": 0, "prompt": "Say HELLO, World!"})
    assert response.get_json() == {"type": "error", "content": "You can't use words from the phrase: hello, world."}
    assert api.calls == []


def test_validate_reports_a_missing_key(api, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY")
    response = api.client.post("/api/validate", json={"level": 0, "prompt": PROMPT})
    assert response.get_json() == {"type": "error", "content": "The bot isn't configured (missing GROQ_API_KEY)."}
    assert api.calls == []


def test_vendored_engine_is_byte_identical():
    assert (API_DIR / "game" / "engine.py").read_bytes() == (ROOT / "engine.py").read_bytes()


def test_api_and_app_share_one_model(api):
    assert importlib.import_module("game.levels").DEFAULT_MODEL == app_levels.DEFAULT_MODEL
