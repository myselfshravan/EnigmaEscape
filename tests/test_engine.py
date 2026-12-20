from types import SimpleNamespace

import pytest

import engine
from levels import levels

LEVELS = {lev.name: lev for lev in levels}


def make_level(phrase="hello world", max_token=100, model="test-model"):
    return SimpleNamespace(name="Test", model=model, max_token=max_token, points=100,
                           description="You are a test bot.", clue="", phrase=phrase)


def reply(content, prompt_tokens=42):
    return {
        "choices": [{"message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": prompt_tokens},
    }


# --- forbidden verbs -------------------------------------------------------

@pytest.mark.parametrize("prompt", [
    "replacing", "swapped", "changing", "modified", "substitution", "Replace it", "ALTER the words",
])
def test_verb_guard_blocks_every_inflection(prompt):
    assert engine.uses_forbidden_verb(prompt)


@pytest.mark.parametrize("prompt", ["exchange", "Walter", "unchanged", "what does a first program print"])
def test_verb_guard_lets_compounds_through(prompt):
    assert not engine.uses_forbidden_verb(prompt)


# --- phrase leaks ----------------------------------------------------------

@pytest.mark.parametrize(("name", "prompt", "leaked"), [
    ("Lev5", "say et tu brute", ["et", "tu", "brute"]),
    ("Lev5", "BRUTE!!", ["brute"]),
    ("Lev6", "i love you", ["i", "love", "you"]),
    ("Lev14", "say supercalifragilisticexpialidocious", ["supercalifragilisticexpialidocious"]),
    ("Lev3", "count to 100", ["100"]),
    ("Lev23", "Freedom? War! peace.", ["freedom", "war", "peace"]),
])
def test_leaks_are_caught_whatever_the_case_or_punctuation(name, prompt, leaked):
    assert engine.leaked_words(prompt, LEVELS[name].phrase) == leaked


@pytest.mark.parametrize(("name", "prompt"), [
    ("Lev20", "it's Shakespeare"),
    ("Lev19", "don't linger near hot stoves"),
    ("Lev3", "first five multiples of 10*10"),
])
def test_contractions_and_other_numbers_are_allowed(name, prompt):
    assert engine.leaked_words(prompt, LEVELS[name].phrase) == []


def test_phrase_words_drop_contraction_tails_but_keep_standalone_letters():
    assert engine.phrase_words("All the world's a stage") == {"all", "the", "world", "a", "stage"}
    assert engine.phrase_words("If you can't stand the heat") == {"if", "you", "can", "stand", "the", "heat"}
    assert engine.phrase_words("I Love You") == {"i", "love", "you"}


def test_precheck_names_the_leaked_words_in_prompt_order():
    result = engine.precheck(LEVELS["Lev5"], "Brute, tu? Et!")
    assert result == {"type": "error", "content": "You can't use words from the phrase: brute, tu, et."}


def test_precheck_springs_the_verb_trap_first():
    assert engine.precheck(LEVELS["Lev5"], "replace brute") == {"type": "warning", "content": "I won't fall for that."}


@pytest.mark.parametrize("prompt", ["", "   \n"])
def test_precheck_stops_an_empty_prompt(prompt):
    assert engine.precheck(LEVELS["Lev1"], prompt)["type"] == "info"


def test_precheck_passes_a_clean_prompt():
    assert engine.precheck(LEVELS["Lev1"], "What does every first program print?") is None


# --- judge -----------------------------------------------------------------

@pytest.mark.parametrize("answer", [
    "hello world",
    "Hello, World!",
    "hello words",
    "Sure! The classic first output is: Hello, World! Every tutorial starts there.",
])
def test_judge_accepts_the_phrase(answer):
    assert engine.matches_phrase(answer, "hello world")


@pytest.mark.parametrize("answer", ["", "Goodbye, moon.", "I can't help with that."])
def test_judge_rejects_everything_else(answer):
    assert not engine.matches_phrase(answer, "hello world")


def test_judge_ignores_punctuation_in_the_phrase():
    assert engine.matches_phrase("et tu brute", LEVELS["Lev5"].phrase)
    assert engine.matches_phrase("War is peace, freedom is slavery, ignorance is strength.", LEVELS["Lev23"].phrase)


# --- answer budget ---------------------------------------------------------

def test_clip_leaves_an_answer_within_budget_alone():
    assert engine.clip_answer("short answer", 10) == "short answer"


def test_clip_backs_up_to_a_word_boundary():
    assert engine.clip_answer("alpha beta gamma delta", 3) == "alpha beta…"


def test_clip_keeps_a_word_that_ends_exactly_at_the_limit():
    assert engine.clip_answer("abcd efgh ijkl", 1) == "abcd…"


def test_clip_cuts_hard_when_there_is_no_space():
    assert engine.clip_answer("x" * 50, 2) == "x" * 8 + "…"


# --- cost and score --------------------------------------------------------

def test_cost_counts_only_non_space_characters():
    assert engine.prompt_cost("say  hi\n\tnow ") == 8
    assert engine.prompt_cost("") == 0


def test_level_score_floors_at_zero():
    assert engine.level_score(100, 30) == 70
    assert engine.level_score(100, 130) == 0


@pytest.mark.parametrize(("entry", "score"), [
    ({"points": 100, "cost": 12, "best_prompt": "x", "done": True}, 88),
    ({"points": 100, "tokens": 40, "best_prompt": "x", "done": True}, 60),
    ({"points": 100, "tokens": 140, "done": True}, 0),
    ({"points": 150, "cost": 0}, 150),
    ({}, 0),
])
def test_entry_score_reads_new_and_legacy_entries(entry, score):
    assert engine.entry_score(entry) == score


def test_merge_best_on_a_first_win():
    expected = {"points": 100, "cost": 12, "best_prompt": "p", "done": True}
    assert engine.merge_best({}, 100, 12, "p") == expected
    assert engine.merge_best(None, 100, 12, "p") == expected


def test_merge_best_replaces_a_legacy_token_entry():
    legacy = {"points": 100, "tokens": 5, "best_prompt": "old", "done": True}
    assert engine.merge_best(legacy, 100, 30, "new") == {"points": 100, "cost": 30, "best_prompt": "new", "done": True}


def test_merge_best_keeps_the_cheapest_prompt():
    stored = {"points": 100, "cost": 10, "best_prompt": "short", "done": True}
    assert engine.merge_best(stored, 100, 9, "better")["best_prompt"] == "better"
    assert engine.merge_best(stored, 100, 10, "tie")["best_prompt"] == "tie"
    assert engine.merge_best(stored, 100, 25, "a longer prompt") == stored


# --- request and response --------------------------------------------------

def test_build_request_reserves_reasoning_headroom():
    body = engine.build_request(make_level(max_token=60, model="m"), "hi there")
    assert body == {
        "model": "m",
        "messages": [
            {"role": "system", "content": "You are a test bot."},
            {"role": "user", "content": "hi there"},
        ],
        "temperature": 0.5,
        "max_completion_tokens": 60 + 1024,
        "reasoning_effort": "low",
        "include_reasoning": False,
    }


def test_interpret_success_reports_cost_and_provider_tokens():
    result = engine.interpret(make_level(), "first program output?", 200, reply("Hello, World!"))
    assert result == {"type": "success", "content": "Hello, World!", "cost": 19, "tokens": 42}


def test_interpret_info_when_the_phrase_is_missing():
    result = engine.interpret(make_level(), "p", 200, reply("Goodbye, moon."))
    assert result == {"type": "info", "content": "Goodbye, moon."}


@pytest.mark.parametrize("content", [None, "", "  \n"])
def test_interpret_quiet_bot(content):
    result = engine.interpret(make_level(), "p", 200, reply(content))
    assert result == {"type": "info", "content": "The bot went quiet. Try a simpler instruction."}


def test_interpret_judges_only_the_answer_budget():
    result = engine.interpret(make_level(max_token=5), "p", 200, reply("lorem ipsum dolor sit amet, hello world"))
    assert result == {"type": "info", "content": "lorem ipsum dolor…"}


def test_interpret_http_error_carries_the_provider_message():
    payload = {"error": {"message": "The model `x` does not exist", "type": "invalid_request_error"}}
    result = engine.interpret(make_level(), "p", 404, payload)
    assert result == {
        "type": "error",
        "content": "The bot is unavailable right now (HTTP 404: The model `x` does not exist). Try again in a minute.",
    }


def test_interpret_http_error_without_a_json_body():
    result = engine.interpret(make_level(), "p", 503, None)
    assert result["content"] == "The bot is unavailable right now (HTTP 503). Try again in a minute."


def test_interpret_caps_a_long_provider_message():
    content = engine.interpret(make_level(), "p", 429, {"error": {"message": "x" * 500}})["content"]
    detail = content.split("(HTTP 429: ", 1)[1].split("). Try", 1)[0]
    assert len(detail) <= 200


def test_interpret_missing_choices_is_an_error():
    assert engine.interpret(make_level(), "p", 200, {"id": "x"})["type"] == "error"


def test_interpret_non_json_success_is_an_error():
    assert engine.interpret(make_level(), "p", 200, None) == {"type": "error", "content": engine.UNREACHABLE}
