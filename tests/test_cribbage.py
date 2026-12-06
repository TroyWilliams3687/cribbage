"""
Test module for testing them the cribbage methods.
"""

# ------------
# System Modules - Included with Python

from math import comb

# ------------
# 3rd Party - From pip

import pytest

# ------------
# Custom Modules

from cribbage.cards import (
    Card,
    display_hand,
    make_deck,
    hand_combinations,
    find_fifteens,
    find_pairs,
    find_runs,
    find_flushes,
    find_combinations,
    find_nobs,
    find_nibs,
    score,
    rank_key,
    score_cuts,
    score_breakdown,
    score_hand,
    score_ranks,
)

from cribbage.analytics import (
    # maximum_four_card_score,
    expected_average,
    # discard_max_hand_value,
    expected_average_crib,
    _calc_crib_average,
    discard_candidates,
    evaluate_discard,
)

from cribbage.cribbage import (
    find_repeats,
    format_breakdown,
    format_discard_row,
    read_cards,
)

# -------------


# -------------
# Test Card - init

# suits = 'D', 'H', 'C', 'S'
# rank  = 'A', '2','3','4','5','6','7','8','9','T','J','Q','K'


def test_card_init_upper_case():
    """Does a card given in lower case hold its rank and suit in upper case?"""

    c = Card("t", "d")

    assert (c.rank, c.suit) == ("T", "D")


# -------------
# Test Card - value

data = [
    ("8D", 8),
    ("9H", 9),
    ("TH", 10),
    ("AS", 1),
    ("KC", 10),
    ("JD", 10),
    ("QS", 10),
    ("2C", 2),
]


@pytest.mark.parametrize("data", data)
def test_card_value(data):

    left, right = data

    c = Card(*left)

    assert c.face_value() == right


# -------------
# Test Card - sort


data = [
    (("TC", "AS", "3H"), ("AS", "3H", "TC")),
    (("TC", "AS", "3H", "6C", "4D"), ("AS", "3H", "4D", "6C", "TC")),
    (("4S", "3H", "5C", "4D"), ("3H", "4D", "4S", "5C")),
    # Ties in rank sort by suit: H, D, S, then C.
    (("9C", "AS", "3D", "AC", "AH"), ("AH", "AS", "AC", "3D", "9C")),
]


@pytest.mark.parametrize("data", data)
def test_card_sort(data):

    left, right = data

    cards = sorted([Card(*c) for c in left])

    assert tuple(str(c) for c in cards) == right


# -------------
# Test Card - Exceptions

data = [
    "H5",
    "S6",
    "SS",
    "A ",
    "1S",
    "GH",
]


@pytest.mark.parametrize("data", data)
def test_card_exception(data):

    with pytest.raises(ValueError):
        Card(*data)


@pytest.mark.parametrize(
    "fields",
    [{"rank": "5"}, {"suit": "H"}],
    ids=["no-suit", "no-rank"],
)
def test_card_missing_field(fields):
    """Does a card with no rank or no suit raise a ValueError?"""

    with pytest.raises(ValueError):
        Card(**fields)


# -------------
# Test make_deck


def test_make_deck():

    deck = make_deck()

    assert len(deck) == 52

    assert Card(*"3H") in deck

    assert Card(*"5S") in deck

    assert Card(*"AS") in deck


# ---
# Card.cool_display

# NOTE: The symbols are from the Unicode charts. The suits are U+2660 to U+2666, and
# the playing cards are U+1F0A1 (ace of spades) to U+1F0DE (king of clubs).

COOL_DISPLAY = [
    pytest.param("2H", {}, "2♥", id="suit-symbol"),
    pytest.param("2H", {"display_card": True}, "\U0001f0b2", id="card-2H"),
    pytest.param("AS", {"display_card": True}, "\U0001f0a1", id="card-AS"),
    pytest.param("KC", {"display_card": True}, "\U0001f0de", id="card-KC"),
    pytest.param("2H", {"basic": True}, "2H", id="basic"),
    pytest.param("2H", {"display_card": True, "basic": True}, "2H", id="basic-wins"),
]


@pytest.mark.parametrize("card, options, expected", COOL_DISPLAY)
def test_cool_display(card, options, expected):
    """Does each option of cool_display give the text of the card in Unicode?"""

    assert Card(*card).cool_display(**options) == expected


# ---
# display_hand

DISPLAY_HAND = [
    pytest.param({}, ["2H", "TS"], id="letters"),
    pytest.param({"cool": True}, ["2♥", "T♠"], id="cool"),
    pytest.param({"super_cool": True}, ["2H", "TS"], id="super-cool-needs-cool"),
    pytest.param(
        {"cool": True, "super_cool": True},
        ["\U0001f0b2", "\U0001f0aa"],
        id="super-cool",
    ),
    pytest.param({"as_string": True}, "2H, TS", id="as-string"),
    pytest.param({"cool": True, "as_string": True}, "2♥, T♠", id="cool-string"),
]


@pytest.mark.parametrize("options, expected", DISPLAY_HAND)
def test_display_hand(options, expected):
    """Does each option of display_hand give the text of 2H and TS in Unicode?"""

    hand = [Card(*c) for c in ("2H", "TS")]

    assert display_hand(hand, **options) == expected


# -------------
# Test hand_combinations

# NOTE: Five cards have 2**5 = 32 combinations of all lengths, from 0 to 5, and
# C(5, 2) = 10 combinations of 2.

HAND = ("TC", "AS", "3H", "QD", "5S")


def test_hand_combinations_all_lengths():
    """Does a hand give one combination for each subset, of every length?"""

    cards = [Card(*c) for c in HAND]

    combos = list(hand_combinations(cards))

    assert len(combos) == 32
    assert sorted(len(c) for c in combos) == sorted(
        n for n in range(6) for _ in range(comb(5, n))
    )


def test_hand_combinations_one_length():
    """Does a length give only the combinations of that length?"""

    cards = [Card(*c) for c in HAND]

    combos = list(hand_combinations(cards, combination_length=2))

    assert len(combos) == 10
    assert all(len(c) == 2 for c in combos)


# -------------
# Test find_fifteens

left = ("TC", "5D", "3H", "2H", "6S")
right = (
    ("TC", "5D"),
    ("TC", "3H", "2H"),
)

data = [(left, right)]


@pytest.mark.parametrize("data", data)
def test_find_fiffteens(data):

    left, right = data

    cards = [Card(*c) for c in left]

    counts = [c for c in find_fifteens(cards)]

    assert len(counts) == len(right)

    for a, b in zip(counts, right):
        assert all(str(u) == v for u, v in zip(a, b))


# -------------
# Test find_pairs

# NOTE: The order matters - we don't sort in this portion

left = ("TC", "5D", "5H", "5C", "6S")
right = (
    ("5D", "5H"),
    ("5D", "5C"),
    ("5H", "5C"),
)

data = [(left, right)]


@pytest.mark.parametrize("data", data)
def test_find_pairs(data):

    left, right = data

    cards = [Card(*c) for c in left]

    counts = [c for c in find_pairs(cards)]

    assert len(counts) == len(right)

    for a, b in zip(counts, right):
        assert all(str(u) == v for u, v in zip(a, b))


# -------------
# Test find_runs


left = ("2C", "3D", "3H", "4C", "TS")
right = (
    ("2C", "3D", "4C"),
    ("2C", "3H", "4C"),
)

data = [(left, right)]


@pytest.mark.parametrize("data", data)
def test_find_runs(data):

    left, right = data

    cards = [Card(*c) for c in left]

    counts = [c for c in find_runs(cards)]

    print(counts)

    assert len(counts) == len(right)

    for a, b in zip(counts, right):
        assert all(str(u) == v for u, v in zip(a, b))


RUNS_ACROSS_9_AND_10 = [
    pytest.param(
        ("7S", "8D", "9H", "TH"), id="provided-7-8-9-T"
    ),  # Case provided as example
    pytest.param(("8S", "9D", "TH", "JC"), id="confirmation-8-9-T-J"),
    pytest.param(("9S", "TD", "JH", "QC"), id="confirmation-9-T-J-Q"),
]


@pytest.mark.parametrize("hand", RUNS_ACROSS_9_AND_10)
def test_find_runs_across_9_and_10(hand):
    """Is a run of four that crosses 9 and 10 one run of four cards?

    Bug found on 2026-12-05. Card.sort_value gave T the rank value 11, so find_runs saw a
    gap between 9 and T, and split each of these runs. The bug report provided the
    7-8-9-T case. The other two cases confirm the same gap.
    """

    cards = [Card(*c) for c in hand]

    runs = find_runs(cards)

    assert [[str(c) for c in run] for run in runs] == [list(hand)]


# -------------
# Test find_flushes

left = (("2C", "3C", "4C", "8C"), ("QS"))
right = ("2C", "3C", "4C", "8C")

data = [(left, right)]

left = (("2C", "3S", "4C", "8C"), ("TD"))
right = ()

data.append((left, right))


# NOTE: The bug report of 2026-12-05 found this case. Three hand cards and the cut card
# are not a flush. This case expected ("2C", "4C", "8C", "TC") before the fix.

left = (("2C", "3S", "4C", "8C"), ("TC"))
right = ()

data.append((left, right))


@pytest.mark.parametrize("data", data)
def test_find_flushes(data):

    left, right = data

    hand_left, cut_left = left

    cards = [Card(*c) for c in hand_left]
    hand = [c for c in find_flushes(cards, Card(*cut_left))]

    assert len(hand) == len(right)

    assert all(str(u) == v for u, v in zip(hand, right))


# NOTE: Bug 2 of the report of 2026-12-05. Each hand scores only its flush. The hands
# hold no fifteens, pairs, runs or nobs, so the score is the flush points alone.

FLUSH_SCORES = [
    pytest.param(("2C", "4C", "8C", "QC"), "KS", False, 4, id="hand-four-card"),
    pytest.param(("2C", "4C", "8C", "QC"), "KC", False, 5, id="hand-five-card"),
    pytest.param(("2C", "4S", "8C", "QC"), "KC", False, 0, id="hand-three-and-cut"),
    pytest.param(("2C", "4C", "8C", "QC"), "KS", True, 0, id="crib-four-card"),
    pytest.param(("2C", "4C", "8C", "QC"), "KC", True, 5, id="crib-five-card"),
]


@pytest.mark.parametrize("hand, cut, crib, expected", FLUSH_SCORES)
def test_score_hand_flush(hand, cut, crib, expected):
    """Does a flush score by the standard rules for a hand and for a crib?

    A hand scores 4 for four hand cards of one suit, and 5 when the cut card matches.
    A crib scores 5 for a flush of all five cards, and nothing for a flush of four.
    """

    cards = [Card(*c) for c in hand]

    assert score_hand(cards, Card(*cut), five_card_flush=crib) == expected


# -------------
# Test find_combinations


left = (("4C", "5C", "6D", "5S"), ("QS"))  # 16 point hand
right = {
    "fifteen": [
        (Card(rank="5", suit="C"), Card(rank="Q", suit="S")),
        (Card(rank="5", suit="S"), Card(rank="Q", suit="S")),
        (Card(rank="4", suit="C"), Card(rank="5", suit="C"), Card(rank="6", suit="D")),
        (Card(rank="4", suit="C"), Card(rank="6", suit="D"), Card(rank="5", suit="S")),
    ],
    "pair": [(Card(rank="5", suit="C"), Card(rank="5", suit="S"))],
    "run": [
        [Card(rank="4", suit="C"), Card(rank="5", suit="C"), Card(rank="6", suit="D")],
        [Card(rank="4", suit="C"), Card(rank="5", suit="S"), Card(rank="6", suit="D")],
    ],
    "flush": [],
    "nobs": [],
    "nibs": [],
}

data = [(left, right)]

left = (("3C", "2S", "6D", "8H"), ("3S"))  # 2 point hand
right = {
    "fifteen": [],
    "pair": [(Card(rank="3", suit="C"), Card(rank="3", suit="S"))],
    "run": [],
    "flush": [],
    "nobs": [],
    "nibs": [],
}

data.append((left, right))


@pytest.mark.parametrize("data", data)
def test_find_combinations(data):

    left, right = data

    hand_left, cut_left = left

    cards = [Card(*c) for c in hand_left]
    results = find_combinations(cards, Card(*cut_left))

    assert results == right


# -------------
# Test score

left = (("4C", "5C", "6D", "5S"), ("QS"))  # 16 point hand
right = {
    "fifteen": 8,
    "pair": 2,
    "run": 6,
    "flush": 0,
    "nobs": 0,
    "nibs": 0,
}

data = [(left, right)]

left = (("3C", "2S", "6D", "8H"), ("3S"))  # 2 point hand
right = {
    "fifteen": 0,
    "pair": 2,
    "run": 0,
    "flush": 0,
    "nobs": 0,
    "nibs": 0,
}

data.append((left, right))

left = (("3C", "2S", "TD", "8H"), ("6S"))
right = {
    "fifteen": 2,
    "pair": 0,
    "run": 0,
    "flush": 0,
    "nobs": 0,
    "nibs": 0,
}

data.append((left, right))

left = (("3C", "2S", "AS", "7H"), ("9S"))
right = {
    "fifteen": 2,
    "pair": 0,
    "run": 3,
    "flush": 0,
    "nobs": 0,
    "nibs": 0,
}

data.append((left, right))


left = (("3C", "TC", "AC", "8C"), ("KS"))
right = {
    "fifteen": 0,
    "pair": 0,
    "run": 0,
    "flush": 4,
    "nobs": 0,
    "nibs": 0,
}

data.append((left, right))

left = (("3C", "TC", "JS", "8C"), ("6S"))
right = {
    "fifteen": 0,
    "pair": 0,
    "run": 0,
    "flush": 0,
    "nobs": 1,
    "nibs": 0,
}

data.append((left, right))

left = (("3C", "TC", "KS", "8C"), ("JS"))
right = {
    "fifteen": 0,
    "pair": 0,
    "run": 0,
    "flush": 0,
    "nobs": 0,
    "nibs": 2,
}

data.append((left, right))


@pytest.mark.parametrize("data", data)
def test_score(data):

    left, right = data

    hand_left, cut_left = left

    cards = [Card(*c) for c in hand_left]
    results = score(find_combinations(cards, Card(*cut_left)))

    assert results == right


# ------------
# expected_average

# NOTE: The bug report of 2026-12-05 provided these hands. Each value is the standard
# expected average, a total over the 46 possible cut cards divided by 46.

BUG_REPORT_HAND_AVERAGES = [
    pytest.param(("5H", "5D", "JC", "KS"), ("4S", "9H"), 572 / 46, id="5-5-J-K"),
    pytest.param(("2C", "3C", "8C", "9C"), ("4H", "KD"), 348 / 46, id="2-3-8-9"),
    pytest.param(("7S", "8D", "9H", "TH"), ("2C", "KD"), 384 / 46, id="7-8-9-T"),
]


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


# ------------
# expected_average_crib

# NOTE: The bug report of 2026-12-05 provided these hands. Each value is the standard
# expected crib average, given to 4 decimals.

BUG_REPORT_CRIB_AVERAGES = [
    pytest.param(("5H", "5D", "JC", "KS"), ("4S", "9H"), 4.1862, id="5-5-J-K"),
    pytest.param(("2C", "3C", "8C", "9C"), ("4H", "KD"), 4.0974, id="2-3-8-9"),
    pytest.param(("7S", "8D", "9H", "TH"), ("2C", "KD"), 4.1112, id="7-8-9-T"),
]


@pytest.mark.parametrize("hand, discard, expected", BUG_REPORT_CRIB_AVERAGES)
def test_expected_average_crib_bug_report(hand, discard, expected):
    """Does the expected crib average of each hand from the bug report match the standard?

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


# ------------
# discard_candidates


def test_discard_candidates():
    """Does each of the 15 splits of six cards keep four different cards and throw the rest?"""

    hand = [Card(*c) for c in ("5H", "5D", "JC", "KS", "4S", "9H")]

    splits = discard_candidates(hand)

    assert len(splits) == 15
    assert len({frozenset(keep) for keep, _ in splits}) == 15
    assert all(len(keep) == 4 and len(discard) == 2 for keep, discard in splits)
    assert all(sorted(keep + discard) == sorted(hand) for keep, discard in splits)
    assert (hand[:4], hand[4:]) in splits


# ------------
# evaluate_discard


def test_evaluate_discard():
    """Does keeping 5-5-J-K and throwing 4-9 give the right score, averages and deltas?

    The hand count of 5H 5D JC KS with no cut is 10: four fifteens (8) and a pair (2).
    The expected average (572 / 46) and the crib average (4.1862) are the bug report
    values for the 5-5-J-K hand. The pone subtracts the crib average, and the dealer
    adds it.
    """

    keep = [Card(*c) for c in ("5H", "5D", "JC", "KS")]
    discard = [Card(*c) for c in ("4S", "9H")]

    values = evaluate_discard(keep, discard)

    assert values["value"] == 10
    assert values["expected_average"] == pytest.approx(572 / 46)
    assert values["expected_average_crib"] == pytest.approx(4.1862, abs=5e-5)
    assert values["delta_pone"] == pytest.approx(572 / 46 - 4.1862, abs=5e-5)
    assert values["delta_dealer"] == pytest.approx(572 / 46 + 4.1862, abs=5e-5)


# ------------
# score_ranks

# NOTE: Each score is a hand count of the fifteens, pairs and runs.

SCORE_RANKS = [
    # Eight fifteens (16) and six pairs (12).
    pytest.param(("5", "5", "5", "5", "J"), 28, id="5-5-5-5-J"),
    # Fifteens 3+3+9 and 3+3+4+5 (4), a pair (2) and a double run of three (6).
    pytest.param(("3", "3", "4", "5", "9"), 12, id="3-3-4-5-9"),
    # No fifteens, a pair (2) and a double run of four (8).
    pytest.param(("4", "4", "A", "2", "3"), 10, id="4-4-A-2-3"),
    # Every face value is even, so no fifteen. No pair and no run.
    pytest.param(("2", "4", "6", "8", "K"), 0, id="2-4-6-8-K"),
]


@pytest.mark.parametrize("ranks, expected", SCORE_RANKS)
def test_score_ranks(ranks, expected):
    """Do the fifteens, pairs and runs of each set of ranks match the hand count?"""

    cards = [Card(r, "H") for r in ranks]

    assert score_ranks(rank_key(cards)) == expected


# ------------
# rank_key

# NOTE: Each key is a hand calculation. A rank at place i in A, 2, ..., K adds 5**i.

RANK_KEYS = [
    pytest.param(("A",), 1, id="A"),
    pytest.param(("K",), 5**12, id="K"),
    # Four fives (4 * 5**4 = 2500) and a jack (5**10 = 9765625).
    pytest.param(("5", "5", "5", "5", "J"), 9768125, id="5-5-5-5-J"),
    pytest.param(("J", "5", "5", "5", "5"), 9768125, id="J-5-5-5-5"),
]


@pytest.mark.parametrize("ranks, expected", RANK_KEYS)
def test_rank_key(ranks, expected):
    """Does each set of ranks give its hand-calculated key, in any order?"""

    cards = [Card(r, "H") for r in ranks]

    assert rank_key(cards) == expected


# ------------
# score_cuts

# NOTE: Each score is a hand count.

SCORE_CUTS = [
    # J-5-6-7 with a five: two fifteens (4), a pair (2) and a double run of three (6),
    # 12. The cut of hearts adds nobs for the jack of hearts (1).
    pytest.param(
        ("JH", "5D", "6S", "7C"), ("5H", "5S"), False, False, [13, 12], id="nobs"
    ),
    # 2-3-4-9 with a jack: fifteens 2+3+J and 2+4+9 (4) and a run of three (3), 7.
    # The dealer adds nibs for the jack cut (2).
    pytest.param(
        ("2H", "3D", "4S", "9C"), ("JD",), False, False, [7], id="pone-no-nibs"
    ),
    pytest.param(("2H", "3D", "4S", "9C"), ("JD",), True, False, [9], id="dealer-nibs"),
    # No cut: the hand alone, 5-5-J-K, four fifteens (8) and a pair (2).
    pytest.param(("5H", "5D", "JC", "KS"), (None,), False, False, [10], id="no-cut"),
]


@pytest.mark.parametrize("hand, cuts, nibs, crib, expected", SCORE_CUTS)
def test_score_cuts(hand, cuts, nibs, crib, expected):
    """Does the hand score its hand count with each cut, in the order of the cuts?"""

    cards = [Card(*c) for c in hand]
    cut_cards = [Card(*c) if c else None for c in cuts]

    scores = score_cuts(cards, cut_cards, include_nibs=nibs, five_card_flush=crib)

    assert scores == expected


# ------------
# find_nobs and find_nibs

FIND_NOBS = [
    pytest.param(("JH", "5D", "6S", "7C"), "5H", ["JH"], id="jack-of-cut-suit"),
    pytest.param(("JH", "5D", "6S", "7C"), "5S", [], id="jack-of-other-suit"),
    pytest.param(("2H", "5D", "6S", "7C"), "5H", [], id="no-jack"),
    pytest.param(("JH", "5D", "6S", "7C"), None, [], id="no-cut"),
]


@pytest.mark.parametrize("hand, cut, expected", FIND_NOBS)
def test_find_nobs(hand, cut, expected):
    """Is the jack of the suit of the cut found, and only that jack?"""

    cards = [Card(*c) for c in hand]
    cut_card = Card(*cut) if cut else None

    assert find_nobs(cards, cut_card) == [Card(*c) for c in expected]


FIND_NIBS = [
    pytest.param("JD", ["JD"], id="jack"),
    pytest.param("5D", [], id="not-jack"),
    pytest.param(None, [], id="no-cut"),
]


@pytest.mark.parametrize("cut, expected", FIND_NIBS)
def test_find_nibs(cut, expected):
    """Is a cut card that is a jack found?"""

    cut_card = Card(*cut) if cut else None

    assert find_nibs(cut_card) == [Card(*c) for c in expected]


# ------------
# score_breakdown

# NOTE: Each row of points is a hand count, keyed fifteen, pair, run, flush, nobs, nibs.

SCORE_BREAKDOWNS = [
    # Four fifteens (8), a pair (2) and a double run of three (6).
    pytest.param(
        ("4H", "5D", "5C", "6S"), "JD", False, False, (8, 2, 6, 0, 0, 0), id="pone"
    ),
    # A five-card flush in the crib.
    pytest.param(
        ("2C", "4C", "8C", "QC"), "KC", False, True, (0, 0, 0, 5, 0, 0), id="crib-flush"
    ),
    # A four-card flush does not count in the crib.
    pytest.param(
        ("2C", "4C", "8C", "QC"),
        "KS",
        False,
        True,
        (0, 0, 0, 0, 0, 0),
        id="crib-no-flush",
    ),
    # The jack of spades with a cut of spades.
    pytest.param(
        ("3C", "8C", "TC", "JS"), "6S", False, False, (0, 0, 0, 0, 1, 0), id="nobs"
    ),
    # A jack cut, for the dealer.
    pytest.param(
        ("3C", "8C", "TC", "KS"),
        "JS",
        True,
        False,
        (0, 0, 0, 0, 0, 2),
        id="dealer-nibs",
    ),
    # A jack cut, for the pone, who does not score nibs.
    pytest.param(
        ("3C", "8C", "TC", "KS"), "JS", False, False, (0, 0, 0, 0, 0, 0), id="pone-nibs"
    ),
    # The dealer, with a cut that is not a jack. 3-8-T-K-6 has no fifteen, pair or run.
    pytest.param(
        ("3C", "8C", "TC", "KS"),
        "6S",
        True,
        False,
        (0, 0, 0, 0, 0, 0),
        id="dealer-no-nibs",
    ),
]


@pytest.mark.parametrize("hand, cut, nibs, crib, expected", SCORE_BREAKDOWNS)
def test_score_breakdown(hand, cut, nibs, crib, expected):
    """Do the points of each category match the hand count, and add up to the score?"""

    cards = [Card(*c) for c in hand]
    cut_card = Card(*cut)

    _, points = score_breakdown(
        cards, cut_card, include_nibs=nibs, five_card_flush=crib
    )

    keys = ("fifteen", "pair", "run", "flush", "nobs", "nibs")
    assert tuple(points[k] for k in keys) == expected
    assert sum(points.values()) == score_hand(
        cards,
        cut_card,
        include_nibs=nibs,
        five_card_flush=crib,
    )


# ---
# read_cards

BAD_CARDS = [
    pytest.param("1H", id="no-rank-1"),
    pytest.param("10H", id="three-letters"),
    pytest.param("5X", id="no-suit-X"),
    pytest.param("H", id="one-letter"),
]


def test_read_cards():
    """Does read_cards read upper and lower case text as cards, in order?"""

    assert read_cards(["5H", "as", "tD"]) == [
        Card("5", "H"),
        Card("A", "S"),
        Card("T", "D"),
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

    lines = format_breakdown(hand, cut, combinations, points, basic=True)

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


# ---
# format_discard_row


def test_format_discard_row():
    """Does a row sort the cards kept and thrown, and show the chosen delta?"""

    result = {
        "hand": [Card(*c) for c in ("5S", "3H", "5D", "4D")],
        "value": 8,
        "discard": [Card(*c) for c in ("JS", "2C")],
        "expected_average": 12.478,
        "expected_average_crib": 3.898,
        "delta_pone": 8.58,
        "delta_dealer": 16.376,
    }

    row = format_discard_row(1, result, "delta_dealer")

    assert row == (
        " 1 3♥, 4♦, 5♦, 5♠ (8); 2♣, J♠, EA = 12.478, CEA =  3.898, Δ = 16.376"
    )
