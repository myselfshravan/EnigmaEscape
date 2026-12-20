"""Boot the real Enigma.py with Streamlit's AppTest.

Firestore is a fake `api` module, HTTP is a fake requests.post, and the
Groq key is a dummy AppTest secret. Setting any AppTest secret also stops
Streamlit from reading a secrets.toml, so no test touches one.
"""
import sys
import types
from types import SimpleNamespace

import pytest
import requests
from streamlit.testing.v1 import AppTest

APP = "../Enigma.py"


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


@pytest.fixture
def fake_api(monkeypatch):
    module = types.ModuleType("api")
    module.wins = []
    module.stored_cost = None  # cost of an earlier, cheaper win on the level

    def add_points(user, points, level, cost, prompt):
        module.wins.append(SimpleNamespace(user=user, points=points, level=level, cost=cost, prompt=prompt))
        kept = cost if module.stored_cost is None else min(cost, module.stored_cost)
        return {"points": points, "cost": kept, "best_prompt": prompt, "done": True}

    module.auth = lambda teamname, password: None
    module.add_points = add_points
    module.get_points = lambda user: 0
    module.levels_done = lambda user, names: [False] * len(names)
    monkeypatch.setitem(sys.modules, "api", module)
    return module


@pytest.fixture
def http(monkeypatch):
    fake = SimpleNamespace(calls=[], response=None)

    def post(url, **kwargs):
        fake.calls.append((url, kwargs))
        return fake.response

    monkeypatch.setattr(requests, "post", post)
    return fake


def run_app(user=None):
    at = AppTest.from_file(APP, default_timeout=30)
    at.secrets["groq_api"] = "test-key"
    if user is not None:
        at.session_state["user"] = user
    return at.run()


def send(at, prompt):
    at.text_area[0].input(prompt)
    at.button[0].click()
    return at.run()


def test_app_boots_to_the_login_form(fake_api):
    at = run_app()
    assert not at.exception
    assert at.title[0].value == "Enigma Escape"
    assert [w.label for w in at.text_input] == ["Team Name", "Password"]


def test_player_wins_level_1(fake_api, http):
    http.response = FakeResponse(200, reply("Hello, World!"))
    at = send(run_app(user="team"), "What does a first program print?")
    assert not at.exception
    assert [s.value for s in at.success] == [
        "Hello, World!",
        "You escaped! Prompt cost: 27 characters. Level score: 73.",
    ]
    [win] = fake_api.wins
    assert (win.points, win.level, win.cost) == (100, "Lev1", 27)
    assert http.calls[0][1]["headers"] == {"Authorization": "Bearer test-key"}


def test_a_costlier_win_keeps_the_best_score(fake_api, http):
    fake_api.stored_cost = 10
    http.response = FakeResponse(200, reply("Hello, World!"))
    at = send(run_app(user="team"), "What does a first program print?")
    assert at.success[1].value == (
        "You escaped! Prompt cost: 27 characters. Level score: 90. Your best prompt here cost 10."
    )


def test_leaking_prompt_is_blocked_without_a_request(fake_api, http):
    at = send(run_app(user="team"), "say hello world")
    assert not at.exception
    assert at.error[0].value == "You can't use words from the phrase: hello, world."
    assert http.calls == []
    assert fake_api.wins == []
