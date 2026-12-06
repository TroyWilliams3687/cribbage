"""Test the expected averages of hands and cribs, and the evaluation of a discard."""

import pytest

from cribbage.cards import Card

from cribbage.analytics import (
    _calc_crib_average,
    discard_candidates,
    evaluate_discard,
    expected_average,
    expected_average_crib,
)


# ---
# expected_average

BUG_REPORT_HAND_AVERAGES = [
    pytest.param(("5H", "5D", "JC", "KS"), ("4S", "9H"), 572 / 46, id="5-5-J-K"),
    pytest.param(("2C", "3C", "8C", "9C"), ("4H", "KD"), 348 / 46, id="2-3-8-9"),
    pytest.param(("7S", "8D", "9H", "TH"), ("2C", "KD"), 384 / 46, id="7-8-9-T"),
]

# NOTE: The bug report of 2026-12-05 provided these hands. Each value is the standard
# expected average, a total over the 46 possible cut cards divided by 46.


@pytest.mark.parametrize("hand, discard, expected", BUG_REPORT_HAND_AVERAGES)
def test_expected_average_bug_report(hand, discard, expected):
    """Does the expected average of each hand from the bug report match the standard?

    Bug found on 2026-12-05. Before the fix to Card.sort_value, the 2-3-8-9 and 7-8-9-T
    hands scored 7.3043 and 6.8043, because runs that cross 9 and 10 were split.
    """

    cards = [Card(*c) for c in hand]
    thrown = [Card(*c) for c in discard]

    assert expected_average(cards, thrown) == pytest.approx(expected)


def test_expected_average_flush_rule():
    """Does the crib flush rule reach the score of each cut?

    2C 4C 8C QC with no discard leaves 48 cuts, 9 of them clubs. The hand rule scores a
    four-card flush (4) on each of the 39 other cuts, and the crib rule scores nothing.
    All other points are the same, so the hand rule averages exactly 39 * 4 / 48 more.
    """

    cards = [Card(*c) for c in ("2C", "4C", "8C", "QC")]

    hand_rule = expected_average(cards, five_card_flush=False)
    crib_rule = expected_average(cards, five_card_flush=True)

    assert hand_rule - crib_rule == pytest.approx(39 * 4 / 48)


# ---
# expected_average_crib

BUG_REPORT_CRIB_AVERAGES = [
    pytest.param(("5H", "5D", "JC", "KS"), ("4S", "9H"), 4.1862, id="5-5-J-K"),
    pytest.param(("2C", "3C", "8C", "9C"), ("4H", "KD"), 4.0974, id="2-3-8-9"),
    pytest.param(("7S", "8D", "9H", "TH"), ("2C", "KD"), 4.1112, id="7-8-9-T"),
]

# NOTE: The bug report of 2026-12-05 provided these hands. Each value is the standard
# expected crib average, given to 4 decimals.


@pytest.mark.parametrize("hand, discard, expected", BUG_REPORT_CRIB_AVERAGES)
def test_expected_average_crib_bug_report(hand, discard, expected):
    """Does the expected crib average of each hand match the bug report?

    The crib holds the two cards in discard. The hand holds the four cards kept.
    """

    cards = [Card(*c) for c in hand]
    thrown = [Card(*c) for c in discard]

    assert expected_average_crib(cards, thrown) == pytest.approx(expected, abs=5e-5)


def test_calc_crib_average_flush_rule():
    """Does a crib average score a flush only when all five cards share a suit?

    The crib 2C 4C 8C QC, with 3H 5D 7S 9H known, leaves 44 cuts, 9 of them clubs. The
    hand rule scores a four-card flush (4) on each of the 35 other cuts, and the crib
    rule scores nothing. All other points are the same, so the hand rule averages
    exactly 35 * 4 / 44 more.
    """

    base = [Card(*c) for c in ("2C", "4C")]
    pair = [Card(*c) for c in ("8C", "QC")]
    known = [Card(*c) for c in ("3H", "5D", "7S", "9H")]

    crib_rule = _calc_crib_average(pair, discard=known, base_cards=base)
    hand_rule = expected_average(base + pair, known, five_card_flush=False)

    assert hand_rule - crib_rule == pytest.approx(35 * 4 / 44)


# ---
# discard_candidates


def test_discard_candidates():
    """Does each of the 15 splits keep four different cards and throw the other two?"""

    hand = [Card(*c) for c in ("5H", "5D", "JC", "KS", "4S", "9H")]

    splits = discard_candidates(hand)

    assert len(splits) == 15
    assert len({frozenset(keep) for keep, _ in splits}) == 15
    assert all(len(keep) == 4 and len(discard) == 2 for keep, discard in splits)
    assert all(sorted(keep + discard) == sorted(hand) for keep, discard in splits)
    assert (hand[:4], hand[4:]) in splits


# ---
# evaluate_discard


def test_evaluate_discard():
    """Does keeping 5-5-J-K and throwing 4-9 give the right score, averages and deltas?

    The hand count of 5H 5D JC KS with no cut is 10, from four fifteens (8) and a pair
    (2). The expected average (572 / 46) and the crib average (4.1862) are the bug
    report values for the 5-5-J-K hand. The pone subtracts the crib average, and the
    dealer adds it.
    """

    keep = [Card(*c) for c in ("5H", "5D", "JC", "KS")]
    discard = [Card(*c) for c in ("4S", "9H")]

    values = evaluate_discard(keep, discard)

    assert values["hand"] == keep
    assert values["discard"] == discard
    assert values["value"] == 10
    assert values["expected_average"] == pytest.approx(572 / 46)
    assert values["expected_average_crib"] == pytest.approx(4.1862, abs=5e-5)
    assert values["delta_pone"] == pytest.approx(572 / 46 - 4.1862, abs=5e-5)
    assert values["delta_dealer"] == pytest.approx(572 / 46 + 4.1862, abs=5e-5)
