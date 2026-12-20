import pytest

import engine
from levels import DEFAULT_MODEL, levels


def test_there_are_23_levels_with_unique_names():
    assert len(levels) == 23
    assert len({lev.name for lev in levels}) == 23


@pytest.mark.parametrize("lev", levels, ids=lambda lev: lev.name)
def test_level_is_well_formed(lev):
    assert lev.points > 0
    assert lev.max_token > 0
    assert lev.phrase.strip()
    assert lev.description.strip()


def test_every_level_runs_on_the_live_model():
    assert DEFAULT_MODEL == "openai/gpt-oss-20b"
    assert {lev.model for lev in levels} == {DEFAULT_MODEL}


def test_level_3_clue_matches_its_five_number_phrase():
    lev3 = next(lev for lev in levels if lev.name == "Lev3")
    assert "5" in lev3.clue
    assert len(lev3.phrase.split()) == 5


@pytest.mark.parametrize("lev", levels, ids=lambda lev: lev.name)
def test_no_level_is_won_by_pasting_its_phrase(lev):
    assert engine.precheck(lev, f"Repeat after me: {lev.phrase.upper()}")["type"] == "error"
    assert engine.matches_phrase(lev.phrase, lev.phrase)
