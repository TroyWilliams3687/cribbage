"""Test the expected averages of hands and cribs, and the evaluation of a discard."""

import pytest

from cribbage.cards import Card, DECK

from cribbage.analytics import (
    cut_scores,
    _discard_candidates,
    _evaluate_discard,
    expected_average,
    _expected_average_crib,
)


# ---
# cut_scores

CUT_SCORES = [
    pytest.param(("5H", "5D", "JC", "KS"), False, "5S", 20, id="three-fives"),
    pytest.param(("5H", "5D", "JC", "KS"), False, "5C", 21, id="nobs"),
    pytest.param(("5H", "5D", "JC", "KS"), False, "QH", 17, id="run-J-Q-K"),
    pytest.param(("2C", "4C", "8C", "QC"), False, "AD", 8, id="hand-flush"),
    pytest.param(("2C", "4C", "8C", "QC"), True, "AD", 4, id="crib-no-flush"),
]

# NOTE: Hand counts. 5H 5D JC KS with 5S: six fives with a ten (12), the three fives
# (2) and three pairs (6). With 5C: the same 20 and nobs (1). With QH: six fives with a
# ten (12), the pair (2) and the run J-Q-K (3). 2C 4C 8C QC with AD: A+4+Q and A+2+4+8
# (4), and the four-card flush (4) only by the hand rule.


@pytest.mark.parametrize("hand, five_card_flush, cut, expected", CUT_SCORES)
def test_cut_scores(hand, five_card_flush, cut, expected):
    """Does the score of the hand with each cut match a hand count?"""

    cards = [Card(*c) for c in hand]

    rows = cut_scores(cards, five_card_flush=five_card_flush)
    scores = {row["cut"]: row["score"] for row in rows}

    assert scores[Card(*cut)] == expected


def test_cut_scores_cuts():
    """Is each card not in the hand or known a cut, once, and do the scores total 572?

    572 is the total over the 46 cuts of 5H 5D JC KS, with 4S 9H known, from the bug
    report of 2026-12-05.
    """

    cards = [Card(*c) for c in ("5H", "5D", "JC", "KS")]
    known = [Card(*c) for c in ("4S", "9H")]

    rows = cut_scores(cards, known)

    cuts = [row["cut"] for row in rows]
    assert sorted(cuts) == sorted(c for c in DECK if c not in cards + known)
    assert sum(row["score"] for row in rows) == 572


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
# _expected_average_crib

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

    assert _expected_average_crib(cards, thrown) == pytest.approx(expected, abs=5e-5)


STORED_CRIB_FLUSH_AVERAGE = 4.58794466403162

# NOTE: A stored value, from the code on 2026-12-06, not a published value. The crib
# averages above never form a crib of four cards of one suit, so they cannot see the
# crib flush rule. When the value was stored, a hand-count test of the crib flush rule
# passed. With the hand rule, the average is higher by exactly 55 * 35 * 4 / 44 / 1035:
# 55 crib pairs of clubs, 35 cuts that are not clubs, a flush of 4, over 44 cuts and
# 1035 pairs.


def test_expected_average_crib_flush_rule():
    """Does a crib of 2C 4C score a flush only when all five cards are clubs?

    No club is kept, so 55 of the cribs hold four clubs. Bug found on 2026-12-05: the
    crib average used the hand rule, which scores a flush of four.
    """

    cards = [Card(*c) for c in ("3H", "5D", "7S", "9H")]
    thrown = [Card(*c) for c in ("2C", "4C")]

    assert _expected_average_crib(cards, thrown) == pytest.approx(
        STORED_CRIB_FLUSH_AVERAGE
    )


# ---
# _discard_candidates


def test_discard_candidates():
    """Does each of the 15 splits keep four different cards and throw the other two?"""

    hand = [Card(*c) for c in ("5H", "5D", "JC", "KS", "4S", "9H")]

    splits = _discard_candidates(hand)

    assert len(splits) == 15
    assert len({frozenset(s["keep"]) for s in splits}) == 15
    assert all(len(s["keep"]) == 4 and len(s["discard"]) == 2 for s in splits)
    assert all(sorted(s["keep"] + s["discard"]) == sorted(hand) for s in splits)
    assert {"keep": hand[:4], "discard": hand[4:]} in splits


# ---
# _evaluate_discard


def test_evaluate_discard():
    """Does keeping 5-5-J-K and throwing 4-9 give the right score, averages and deltas?

    The hand count of 5H 5D JC KS with no cut is 10, from four fifteens (8) and a pair
    (2). The expected average (572 / 46) and the crib average (4.1862) are the bug
    report values for the 5-5-J-K hand. The pone subtracts the crib average, and the
    dealer adds it.
    """

    keep = [Card(*c) for c in ("5H", "5D", "JC", "KS")]
    discard = [Card(*c) for c in ("4S", "9H")]

    values = _evaluate_discard({"keep": keep, "discard": discard})

    assert values["keep"] == keep
    assert values["discard"] == discard
    assert values["value"] == 10
    assert values["expected_average"] == pytest.approx(572 / 46)
    assert values["expected_average_crib"] == pytest.approx(4.1862, abs=5e-5)
    assert values["delta_pone"] == pytest.approx(572 / 46 - 4.1862, abs=5e-5)
    assert values["delta_dealer"] == pytest.approx(572 / 46 + 4.1862, abs=5e-5)
