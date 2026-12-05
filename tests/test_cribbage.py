"""
Test module for testing them the cribbage methods.
"""

# ------------
# System Modules - Included with Python


# ------------
# 3rd Party - From pip

import pytest

# ------------
# Custom Modules

from cribbage.cards import (
    Card,
    make_deck,
    display_hand,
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
    score_hand,
    score_ranks,
)

from cribbage.analytics import (
    # maximum_four_card_score,
    expected_average,
    # discard_max_hand_value,
    expected_average_crib,
    discard_candidates,
    evaluate_discard,
)

# -------------


# -------------
# Test Card - init

# suits = 'D', 'H', 'C', 'S'
# rank  = 'A', '2','3','4','5','6','7','8','9','T','J','Q','K'

data = [
    ("8D", Card(rank="8", suit="D")),
    ("8d", Card(rank="8", suit="D")),
    ("9H", Card(rank="9", suit="H")),
    ("9H", Card("9", "H")),
    ("9H", Card(*"9H")),
    ("TC", Card("T", "C")),
    (("2", "H"), Card(rank="2", suit="H")),
]


@pytest.mark.parametrize("data", data)
def test_card_init(data):

    left, right = data

    c = Card(*left)

    assert c == right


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
# Test Card - str

data = [
    ("8D", "8D"),
    ("9H", "9H"),
    ("TH", "TH"),
    ("AS", "AS"),
    ("KC", "KC"),
    ("JD", "JD"),
    ("QS", "QS"),
    ("2C", "2C"),
]


@pytest.mark.parametrize("data", data)
def test_card_str(data):

    left, right = data

    c = Card(*left)

    assert str(c) == right


# -------------
# Test Card - cool display

data = [
    ("8D", "8" + u"\u2666"),
    ("9H", "9" + u"\u2665"),
    ("TH", "T" + u"\u2665"),
    ("AS", "A" + u"\u2660"),
    ("KC", "K" + u"\u2663"),
    ("JD", "J" + u"\u2666"),
    ("QS", "Q" + u"\u2660"),
    ("2C", "2" + u"\u2663"),
]


@pytest.mark.parametrize("data", data)
def test_card_cool(data):

    left, right = data

    c = Card(*left)

    assert c.cool_display() == right


data = [
    ("8D", "🃈"),
    ("9H", "🂹"),
    ("TH", "🂺"),
    ("AS", "🂡"),
    ("KC", "🃞"),
    ("JD", "🃋"),
    ("QS", "🂭"),
    ("2C", "🃒"),
]


@pytest.mark.parametrize("data", data)
def test_card_cool2(data):

    left, right = data

    c = Card(*left)

    assert c.cool_display(display_card=True) == right


# -------------
# Test Card - add

# data = [
#     (("8D", "9C"), 17),
#     (("AS", "9C", "3H"), 13),
#     (("6C", "9C"), 15),
#     (("TD", "JC", "AS"), 21),
#     (("TD", "JC", "KS"), 30),
# ]


# @pytest.mark.parametrize("data", data)
# def test_card_add(data):

#     left, right = data

#     value = sum([Card(*c) for c in left])

#     assert value == right


# -------------
# Test Card - sort


data = [
    (("TC", "AS", "3H"), ("AS", "3H", "TC")),
    (("TC", "AS", "3H", "6C", "4D"), ("AS", "3H", "4D", "6C", "TC")),
    (("4S", "3H", "5C", "4D"), ("3H", "4D", "4S", "5C")),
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
        c = Card(*data)


# -------------
# Test make_deck


def test_make_deck():

    deck = make_deck()

    assert len(deck) == 52

    assert Card(*"3H") in deck

    assert Card(*"5S") in deck

    assert Card(*"AS") in deck


def test_make_deck_delete():

    deck = make_deck()
    assert len(deck) == 52

    c = Card(*"3H")
    assert c in deck

    deck.remove(c)
    assert len(deck) == 51
    assert c not in deck


# -------------
# Test display_hand

data = [
    (("TC", "AS", "3H"), ("TC", "AS", "3H")),
    (("9C", "AS", "3D"), ("9C", "AS", "3D")),
    (("9C", "AS", "3D", "Ac", "ah"), ("9C", "AS", "3D", "AC", "AH")),
]


@pytest.mark.parametrize("data", data)
def test_hand_display(data):

    left, right = data

    cards = [Card(*c) for c in left]

    items = display_hand(cards)

    # writing the test like this because we don't care (at this point)
    # if it is a list or tuple, just that the elements are the same and
    # in the same order.

    assert len(items) == len(right)
    assert all([a == b for a, b in zip(items, right)])


# # -------------
# # Test count_hand

# data = [
#     (("TC", "AS", "3H"), 14),
#     (("9C", "AS", "3D"), 13),
#     (("9C", "AS", "3D", "Ac", "ah"), 15),
# ]


# @pytest.mark.parametrize("data", data)
# def test_hand_value(data):

#     left, right = data

#     assert count_hand([Card(*c) for c in left]) == right


# -------------
# Test Hand - Sorted

data = [
    (("TC", "AS", "3H"), ("AS", "3H", "TC")),
    (("9C", "AS", "3D"), ("AS", "3D", "9C")),
    (("9C", "AS", "3D", "Ac", "ah"), ("AH", "AS", "AC", "3D", "9C")),
]


@pytest.mark.parametrize("data", data)
def test_hand_sorted(data):

    left, right = data

    cards = [Card(*c) for c in left]

    # Create a new sorted list
    items = display_hand(sorted(cards))

    print(items)

    assert len(items) == len(right)
    assert all([a == b for a, b in zip(items, right)])

    # Sort the Cards inline
    cards.sort()
    items = display_hand(cards)

    assert len(items) == len(right)
    assert all([a == b for a, b in zip(items, right)])


# -------------
# Test hand_combinations


left = ("TC", "AS", "3H")
right = (
    [],
    [Card(rank="T", suit="C")],
    [Card(rank="A", suit="S")],
    [Card(rank="3", suit="H")],
    [Card(rank="T", suit="C"), Card(rank="A", suit="S")],
    [Card(rank="T", suit="C"), Card(rank="3", suit="H")],
    [Card(rank="A", suit="S"), Card(rank="3", suit="H")],
    [Card(rank="T", suit="C"), Card(rank="A", suit="S"), Card(rank="3", suit="H")],
)

data = [(left, right)]

left = ("TC", "AS", "3H", "QD")
right = (
    [],
    [Card(rank="T", suit="C")],
    [Card(rank="A", suit="S")],
    [Card(rank="3", suit="H")],
    [Card(rank="Q", suit="D")],
    [Card(rank="T", suit="C"), Card(rank="A", suit="S")],
    [Card(rank="T", suit="C"), Card(rank="3", suit="H")],
    [Card(rank="T", suit="C"), Card(rank="Q", suit="D")],
    [Card(rank="A", suit="S"), Card(rank="3", suit="H")],
    [Card(rank="A", suit="S"), Card(rank="Q", suit="D")],
    [Card(rank="3", suit="H"), Card(rank="Q", suit="D")],
    [Card(rank="T", suit="C"), Card(rank="A", suit="S"), Card(rank="3", suit="H")],
    [Card(rank="T", suit="C"), Card(rank="A", suit="S"), Card(rank="Q", suit="D")],
    [Card(rank="T", suit="C"), Card(rank="3", suit="H"), Card(rank="Q", suit="D")],
    [Card(rank="A", suit="S"), Card(rank="3", suit="H"), Card(rank="Q", suit="D")],
    [
        Card(rank="T", suit="C"),
        Card(rank="A", suit="S"),
        Card(rank="3", suit="H"),
        Card(rank="Q", suit="D"),
    ],
)

data.append((left, right))


@pytest.mark.parametrize("data", data)
def test_hand_combinations(data):

    left, right = data

    cards = [Card(*c) for c in left]

    combo = [c for c in hand_combinations(cards)]

    assert len(combo) == len(right)

    for a, b in zip(combo, right):
        assert all(u == v for u, v in zip(a, b))


left = ("TC", "AS", "3H")
right = (
    (Card(rank="T", suit="C"), Card(rank="A", suit="S")),
    (Card(rank="T", suit="C"), Card(rank="3", suit="H")),
    (Card(rank="A", suit="S"), Card(rank="3", suit="H")),
)

data = [(left, right)]


@pytest.mark.parametrize("data", data)
def test_hand_combinations2(data):

    left, right = data

    cards = [Card(*c) for c in left]

    combo = [c for c in hand_combinations(cards, combination_length=2)]

    assert len(combo) == len(right)

    for a, b in zip(combo, right):
        assert all(u == v for u, v in zip(a, b))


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
    pytest.param(("7S", "8D", "9H", "TH"), id="provided-7-8-9-T"),    # Case provided as example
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
# average_hand


left = (("3H", "4D", "5D", "5S"), ("JS", "2C"))
right = 12.478

data = [(left, right)]

left = (("4H", "5D", "5C", "6S"), None)
right = 15.958
data.append((left, right))

left = (("6C", "KS", "8S", "5C"), ("4S", "QH"))
right = 4.63
data.append((left, right))

left = (("3C", "4D", "5H", "5C"), ("2C", "JC"))
right = 12.478


@pytest.mark.parametrize("data", data)
def test_maximum_average_hand(data):

    left, right = data

    cards = [Card(*c) for c in left[0]]
    discard = [Card(*c) for c in left[1]] if left[1] else None

    average_value = expected_average(cards, discard)

    assert pytest.approx(average_value, rel=1e-4, abs=1e-12) == right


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


# ------------
# expected_average_crib

# NOTE: These values come from the code after the run and flush fixes of 2026-12-05, not
# from an outside source. They are regression values only.

left = (("4C", "5C", "6D", "5S"), ("QS", 'KS'))
right = 3.6314888010540183

data = [(left, right)]

left = (("3C", "2S", "6D", "8H"), ("3S", '4D'))
right = 5.194729907773386

data.append((left, right))

left = (("3C", "2S", "TD", "8H"), ("6S", '8S'))
right = 5.080895915678525

data.append((left, right))

@pytest.mark.parametrize("data", data)
def test_expected_average_crib(data):

    left, right = data

    hand_left, discard_left = left

    hand = [Card(*c) for c in hand_left]
    discard = cards = [Card(*c) for c in discard_left]

    average_value = expected_average_crib(hand, discard)

    assert pytest.approx(average_value, rel=1e-6, abs=1e-12) == right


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
    """Does keeping 5-5-J-K and throwing 4-9 give the right score and crib average?

    The hand count of 5H 5D JC KS with no cut is 10: four fifteens (8) and a pair (2).
    The crib average is the bug report value for the 5-5-J-K hand.
    """

    keep = [Card(*c) for c in ("5H", "5D", "JC", "KS")]
    discard = [Card(*c) for c in ("4S", "9H")]

    values = evaluate_discard(keep, discard)

    assert values["value"] == 10
    assert values["expected_average_crib"] == pytest.approx(4.1862, abs=5e-5)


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
    # Four-card flush (4). The matching cut makes it five (5). No other points.
    pytest.param(("2C", "4C", "8C", "QC"), ("KS", "KC"), False, False, [4, 5], id="hand-flush"),
    # A crib scores only the five-card flush.
    pytest.param(("2C", "4C", "8C", "QC"), ("KS", "KC"), False, True, [0, 5], id="crib-flush"),
    # J-5-6-7 with a five: two fifteens (4), a pair (2) and a double run of three (6),
    # 12. The cut of hearts adds nobs for the jack of hearts (1).
    pytest.param(("JH", "5D", "6S", "7C"), ("5H", "5S"), False, False, [13, 12], id="nobs"),
    # 2-3-4-9 with a jack: fifteens 2+3+J and 2+4+9 (4) and a run of three (3), 7.
    # The dealer adds nibs for the jack cut (2).
    pytest.param(("2H", "3D", "4S", "9C"), ("JD",), False, False, [7], id="pone-no-nibs"),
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
