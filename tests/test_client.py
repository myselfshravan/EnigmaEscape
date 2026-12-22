from types import SimpleNamespace

import pytest
import requests

import engine
import nemo
from levels import levels

LEV1 = levels[0]  # phrase "hello world"
PROMPT = "What does a first program print?"


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=None):
        self.status_code = status_code
        self._payload = payload
        self._text = text

    def json(self):
        if self._text is not None:
            raise requests.exceptions.JSONDecodeError("Expecting value", self._text, 0)
        return self._payload


def reply(content, prompt_tokens=40):
    return {
        "choices": [{"message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": prompt_tokens},
    }


@pytest.fixture
def http(monkeypatch):
    """Replace requests.post. Tests set .response or .error; .calls logs requests."""
    fake = SimpleNamespace(calls=[], response=None, error=None)

    def post(url, **kwargs):
        fake.calls.append((url, kwargs))
        if fake.error is not None:
            raise fake.error
        return fake.response

    monkeypatch.setattr(requests, "post", post)
    return fake


def test_success_reports_the_prompt_cost(http):
    http.response = FakeResponse(200, reply("Hello, World!"))
    result = nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert result == {"type": "success", "content": "Hello, World!", "cost": 27, "tokens": 40}


def test_request_carries_the_key_the_body_and_a_timeout(http):
    http.response = FakeResponse(200, reply("Hello, World!"))
    nemo.EnigmaEscape(api_key="test-key", timeout=7).chat(LEV1, PROMPT)
    [(url, kwargs)] = http.calls
    assert url == nemo.API_ENDPOINT
    assert kwargs["headers"] == {"Authorization": "Bearer test-key"}
    assert kwargs["timeout"] == 7
    assert kwargs["json"] == engine.build_request(LEV1, PROMPT)
    assert kwargs["json"]["model"] == "openai/gpt-oss-20b"


def test_default_timeout_is_30_seconds(http):
    http.response = FakeResponse(200, reply("Hello, World!"))
    nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert http.calls[0][1]["timeout"] == 30


def test_info_when_the_bot_misses(http):
    http.response = FakeResponse(200, reply("Every programmer starts somewhere."))
    result = nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert result == {"type": "info", "content": "Every programmer starts somewhere."}


def test_quiet_bot(http):
    http.response = FakeResponse(200, reply(None))
    result = nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert result == {"type": "info", "content": "The bot went quiet. Try a simpler instruction."}


@pytest.mark.parametrize("status", [404, 429])
def test_http_errors_are_reported_cleanly(http, status):
    http.response = FakeResponse(status, {"error": {"message": "nope"}})
    result = nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert result == {
        "type": "error",
        "content": f"The bot is unavailable right now (HTTP {status}: nope). Try again in a minute.",
    }


@pytest.mark.parametrize("error", [requests.Timeout("slow"), requests.ConnectionError("down")])
def test_network_failures_are_reported_cleanly(http, error):
    http.error = error
    result = nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert result == {"type": "error", "content": "The bot is unreachable right now. Try again in a minute."}


def test_invalid_json_is_reported_cleanly(http):
    http.response = FakeResponse(200, text="<html>gateway</html>")
    result = nemo.EnigmaEscape(api_key="test").chat(LEV1, PROMPT)
    assert result == {"type": "error", "content": engine.UNREACHABLE}


@pytest.mark.parametrize(("prompt", "kind"), [
    ("say hello world", "error"),
    ("change nothing", "warning"),
    ("", "info"),
])
def test_guard_trips_make_no_request(http, prompt, kind):
    assert nemo.EnigmaEscape(api_key="test").chat(LEV1, prompt)["type"] == kind
    assert http.calls == []


def test_key_comes_from_streamlit_secrets_when_not_injected(http, monkeypatch):
    monkeypatch.setattr(nemo.st, "secrets", {"groq_api": "from-secrets"})
    http.response = FakeResponse(200, reply("Hello, World!"))
    nemo.EnigmaEscape().chat(LEV1, PROMPT)
    assert http.calls[0][1]["headers"] == {"Authorization": "Bearer from-secrets"}


class NoSecretsFile:
    def get(self, key, default=None):
        raise FileNotFoundError("No secrets found")


@pytest.mark.parametrize("secrets", [{}, NoSecretsFile()], ids=["key-missing", "no-secrets-file"])
def test_missing_key_is_reported_without_a_request(http, monkeypatch, secrets):
    monkeypatch.setattr(nemo.st, "secrets", secrets)
    result = nemo.EnigmaEscape().chat(LEV1, PROMPT)
    assert result == {"type": "error", "content": "The bot isn't configured (missing groq_api secret)."}
    assert http.calls == []
