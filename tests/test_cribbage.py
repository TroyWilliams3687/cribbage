"""Test the card checks and the output format of the command module."""

import pytest

from cribbage.cards import Card, Style, score_breakdown
from typing import TYPE_CHECKING

from cribbage.cribbage import (
    find_repeats,
    format_breakdown,
    format_cut_row,
    format_discard_row,
    format_progress_row,
    read_cards,
)

if TYPE_CHECKING:
    from cribbage.analytics import DiscardOption


# ---
# Constants

# One discard option, for the row formats. The averages only fill their places.
OPTION: DiscardOption = {
    "keep": [Card(*c) for c in ("5S", "3H", "5D", "4D")],
    "discard": [Card(*c) for c in ("JS", "2C")],
    "value": 8,
    "expected_average": 12.478,
    "expected_average_crib": 3.898,
    "delta_pone": 8.58,
    "delta_dealer": 16.376,
}


# ---
# read_cards


def test_read_cards():
    """Does read_cards read upper and lower case text as cards, in order?"""

    assert read_cards(["5H", "as", "tD"]) == [
        Card("5", "H"),
        Card("A", "S"),
        Card("T", "D"),
    ]


BAD_CARDS = [
    pytest.param("1H", id="no-rank-1"),
    pytest.param("10H", id="three-letters"),
    pytest.param("5X", id="no-suit-X"),
    pytest.param("H", id="one-letter"),
]


@pytest.mark.parametrize("text", BAD_CARDS)
def test_read_cards_bad(text):
    """Does read_cards refuse a text that is not a rank and a suit, and name it?"""

    with pytest.raises(ValueError, match=f"^{text} is not a card"):
        read_cards(["5H", text])


# ---
# find_repeats

REPEATS = [
    pytest.param(("5H", "6S", "7D"), [], id="none"),
    pytest.param(("5H", "6S", "5H"), ["5H"], id="one"),
    pytest.param(("6S", "5H", "5H", "6S", "6S"), ["5H", "6S"], id="two-in-order"),
]


@pytest.mark.parametrize("texts, expected", REPEATS)
def test_find_repeats(texts, expected):
    """Does find_repeats give each repeated card once, in the order of its repeat?"""

    cards = [Card(*c) for c in texts]

    assert find_repeats(cards) == [Card(*c) for c in expected]


# ---
# format_breakdown


def test_format_breakdown():
    """Does the breakdown of 4H 5D 5C 6S with cut JD show the hand count of 16?

    By hand, the fifteens are 5-J twice and 4-5-6 twice (8), the pair is 5-5 (2), and
    the runs are 4-5-6 twice (6).
    """

    hand = [Card(*c) for c in ("4H", "5D", "5C", "6S")]
    cut = Card(*"JD")
    combinations, points = score_breakdown(
        hand,
        cut,
        include_nibs=False,
        five_card_flush=False,
    )

    lines = format_breakdown(hand, cut, combinations, points, style=Style.LETTERS)

    assert lines == [
        "Hand = 4H, 5D, 5C, 6S",
        "Cut  = JD",
        "------------------",
        "4 Fifteens for 8",
        "1 Pairs for    2",
        "2 Runs for     6",
        "Flush for      0",
        "Nobs for       0",
        "Nibs for       0",
        "------------------",
        "Total:         16",
        "",
        "Fifteens:",
        "",
        "1 - 5D, JD",
        "2 - 5C, JD",
        "3 - 4H, 5D, 6S",
        "4 - 4H, 5C, 6S",
        "",
        "Pairs:",
        "",
        "1, 5D, 5C",
        "",
        "Runs:",
        "",
        "1 - 4H, 5D, 6S",
        "2 - 4H, 5C, 6S",
        "",
    ]


def test_format_breakdown_empty_category():
    """Does the breakdown leave out the list of a category with no combinations?

    By hand, 2S 3C 6D 8H with cut 3S has only the pair of threes.
    """

    hand = [Card(*c) for c in ("2S", "3C", "6D", "8H")]
    cut = Card(*"3S")
    combinations, points = score_breakdown(
        hand,
        cut,
        include_nibs=False,
        five_card_flush=False,
    )

    lines = format_breakdown(hand, cut, combinations, points, style=Style.LETTERS)

    # The total is line 10. The pairs follow it, with no fifteens or runs.
    assert lines[10:] == ["Total:         2", "", "Pairs:", "", "1, 3C, 3S", ""]


# ---
# format_discard_row


def test_format_discard_row():
    """Does a row sort the cards kept and thrown, and show the chosen delta?"""

    row = format_discard_row(1, OPTION, "delta_dealer")

    assert row == (
        " 1 3♥, 4♦, 5♦, 5♠ (8); 2♣, J♠, EA = 12.478, CEA =  3.898, Δ = 16.376"
    )


# ---
# format_cut_row


def test_format_cut_row():
    """Does a row sort the hand, put the cut last, and align the number and score?

    The score only fills its place. format_cut_row does not compute it.
    """

    hand = [Card(*c) for c in ("5S", "3H", "5D", "4D")]

    row = format_cut_row(3, hand, Card("2", "C"), 12)

    assert row == " 3: 3♥, 4♦, 5♦, 5♠, 2♣ = 12"


# ---
# format_progress_row


def test_format_progress_row():
    """Does a row sort the cards kept and thrown, and show them as joined text?"""

    row = format_progress_row(1, OPTION)

    assert row == " 1 H = 3♥, 4♦, 5♦, 5♠ D = 2♣, J♠"
