"""Cards take their numbers from the run that was recorded, never from the cut list."""

import pytest

from showcase_video.cards import fill_card, run_values
from showcase_video.cutlist import Card, CutListError


def test_fills_the_numbers_of_the_recorded_run() -> None:
    card = Card("Attempt 1 scored {a1_percent}%", ("{a1_correct} of {a1_total} right",), 3.0)
    filled = fill_card(card, {"a1_percent": 40, "a1_correct": 2, "a1_total": 5})
    assert filled == Card("Attempt 1 scored 40%", ("2 of 5 right",), 3.0)


def test_an_unknown_placeholder_names_itself() -> None:
    with pytest.raises(CutListError, match=r"card 'x \{nope\}'.*nope.*a1_percent"):
        fill_card(Card("x {nope}", (), 1.0), {"a1_percent": 40})


def test_run_values_flatten_the_attempts_and_the_store() -> None:
    run = {
        "attempts": [
            {"correct": 2, "total": 5, "percent": 40, "new_facts": 8},
            {"correct": 5, "total": 5, "percent": 100, "new_facts": 6},
        ],
        "stored": 14,
        "stored_correct": 7,
    }
    assert run_values(run) == {
        "a1_correct": 2, "a1_total": 5, "a1_percent": 40, "a1_new": 8,
        "a2_correct": 5, "a2_total": 5, "a2_percent": 100, "a2_new": 6,
        "stored": 14, "stored_correct": 7,
    }  # fmt: skip
