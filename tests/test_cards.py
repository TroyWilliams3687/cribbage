"""Test the playing card and the scoring of a hand against hand counts."""

import pytest

from math import comb

from cribbage.cards import (
    Card,
    display_hand,
    find_combinations,
    find_fifteens,
    find_flushes,
    find_nibs,
    find_nobs,
    find_pairs,
    find_runs,
    hand_combinations,
    make_deck,
    rank_key,
    score,
    score_breakdown,
    score_cuts,
    score_hand,
    score_ranks,
)


# ---
# Card


def test_card_init_upper_case():
    """Does a card given in lower case hold its rank and suit in upper case?"""

    c = Card("t", "d")

    assert (c.rank, c.suit) == ("T", "D")


BAD_CARDS = [
    pytest.param("H5", id="suit-then-rank"),
    pytest.param("SS", id="suit-as-rank"),
    pytest.param("A ", id="blank-suit"),
    pytest.param("1S", id="rank-1"),
    pytest.param("GH", id="rank-G"),
    pytest.param("5X", id="suit-X"),
]


@pytest.mark.parametrize("text", BAD_CARDS)
def test_card_bad(text):
    """Does a rank not in RANKS, or a suit not in SUITS, raise a ValueError?"""

    with pytest.raises(ValueError):
        Card(*text)


CARD_PARSES = [
    pytest.param("5H", ("5", "H"), id="upper-case"),
    pytest.param("td", ("T", "D"), id="lower-case"),
]


@pytest.mark.parametrize("text, expected", CARD_PARSES)
def test_card_parse(text, expected):
    """Does Card.parse read the rank and the suit of each text, in upper case?"""

    c = Card.parse(text)

    assert (c.rank, c.suit) == expected


CARD_PARSES_BAD = [
    pytest.param("10H", id="three-letters"),
    pytest.param("H", id="one-letter"),
    pytest.param("", id="empty"),
    pytest.param("5X", id="suit-X"),
]


@pytest.mark.parametrize("text", CARD_PARSES_BAD)
def test_card_parse_bad(text):
    """Does Card.parse refuse a text that is not two letters, or not a card?"""

    with pytest.raises(ValueError):
        Card.parse(text)


CARD_FACE_VALUES = [
    pytest.param("AS", 1, id="A"),
    pytest.param("2C", 2, id="2"),
    pytest.param("8D", 8, id="8"),
    pytest.param("9H", 9, id="9"),
    pytest.param("TH", 10, id="T"),
    pytest.param("JD", 10, id="J"),
    pytest.param("QS", 10, id="Q"),
    pytest.param("KC", 10, id="K"),
]


@pytest.mark.parametrize("text, expected", CARD_FACE_VALUES)
def test_card_face_value(text, expected):
    """Does each rank give its value in a fifteen?"""

    assert Card(*text).face_value() == expected


CARD_SORTS = [
    pytest.param(("TC", "AS", "3H"), ("AS", "3H", "TC"), id="three-ranks"),
    pytest.param(
        ("TC", "AS", "3H", "6C", "4D"),
        ("AS", "3H", "4D", "6C", "TC"),
        id="five-ranks",
    ),
    pytest.param(("4S", "3H", "5C", "4D"), ("3H", "4D", "4S", "5C"), id="tie-of-4"),
    pytest.param(
        ("9C", "AS", "3D", "AC", "AH"),
        ("AH", "AS", "AC", "3D", "9C"),
        id="tie-of-A",
    ),
]

# NOTE: Cards of one rank sort by suit, in the order H, D, S, C.


@pytest.mark.parametrize("texts, expected", CARD_SORTS)
def test_card_sort(texts, expected):
    """Do cards sort by rank, and then by suit?"""

    cards = sorted(Card(*c) for c in texts)

    assert tuple(str(c) for c in cards) == expected


def test_card_not_less_than_itself():
    """Is a card not less than an equal card?"""

    assert not Card("5", "H") < Card("5", "H")


# ---
# Card.cool_display

COOL_DISPLAY = [
    pytest.param("2H", {}, "2♥", id="suit-symbol"),
    pytest.param("2H", {"display_card": True}, "\U0001f0b2", id="card-2H"),
    pytest.param("AS", {"display_card": True}, "\U0001f0a1", id="card-AS"),
    pytest.param("KC", {"display_card": True}, "\U0001f0de", id="card-KC"),
    pytest.param("2H", {"basic": True}, "2H", id="basic"),
    pytest.param("2H", {"display_card": True, "basic": True}, "2H", id="basic-wins"),
]

# NOTE: The symbols are from the Unicode charts. The suits are U+2660 to U+2666, and
# the playing cards are U+1F0A1 (ace of spades) to U+1F0DE (king of clubs).


@pytest.mark.parametrize("card, options, expected", COOL_DISPLAY)
def test_cool_display(card, options, expected):
    """Does each option of cool_display give the text of the card in Unicode?"""

    assert Card(*card).cool_display(**options) == expected


# ---
# make_deck


def test_make_deck():
    """Does the deck hold 52 different cards?"""

    deck = make_deck()

    assert len(deck) == 52
    assert len(set(deck)) == 52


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


# ---
# hand_combinations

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


# ---
# find_fifteens

FIFTEENS = [
    pytest.param(
        ("TC", "5D", "3H", "2H", "6S"),
        [("TC", "5D"), ("TC", "3H", "2H")],
        id="T-5-3-2-6",
    ),
    pytest.param(("2C", "4C", "6C", "8C", "KC"), [], id="all-even"),
]

# NOTE: Each list is a hand count. T-5-3-2-6 has 10 + 5 and 10 + 3 + 2. Every face value
# of 2-4-6-8-K is even, so no combination adds to 15.


@pytest.mark.parametrize("texts, expected", FIFTEENS)
def test_find_fifteens(texts, expected):
    """Does each combination that adds to 15 come out once, in the order of the hand?"""

    cards = [Card(*c) for c in texts]

    found = [tuple(str(c) for c in combo) for combo in find_fifteens(cards)]

    assert found == expected


# ---
# find_pairs

PAIRS = [
    pytest.param(
        ("TC", "5D", "5H", "5C", "6S"),
        [("5D", "5H"), ("5D", "5C"), ("5H", "5C")],
        id="three-fives",
    ),
    pytest.param(("TC", "5D", "6H", "7C", "8S"), [], id="none"),
]

# NOTE: Three of a kind gives three pairs. find_pairs does not sort, so each pair keeps
# the order of the hand.


@pytest.mark.parametrize("texts, expected", PAIRS)
def test_find_pairs(texts, expected):
    """Does each pair of cards of one rank come out once, in the order of the hand?"""

    cards = [Card(*c) for c in texts]

    found = [tuple(str(c) for c in pair) for pair in find_pairs(cards)]

    assert found == expected


# ---
# find_runs

RUNS = [
    pytest.param(
        ("2C", "3D", "3H", "4C", "TS"),
        [["2C", "3D", "4C"], ["2C", "3H", "4C"]],
        id="double-run-of-three",
    ),
    pytest.param(("2C", "3D", "4H", "5C", "TS"), [["2C", "3D", "4H", "5C"]], id="four"),
    pytest.param(("2C", "3D", "5H", "6C", "TS"), [], id="none"),
]

# NOTE: A run inside a longer run does not count, so 2-3-4-5 gives one run of four.


@pytest.mark.parametrize("texts, expected", RUNS)
def test_find_runs(texts, expected):
    """Does each longest run come out once, with its cards sorted by rank?"""

    cards = [Card(*c) for c in texts]

    found = [[str(c) for c in run] for run in find_runs(cards)]

    assert found == expected


RUNS_ACROSS_9_AND_10 = [
    pytest.param(("7S", "8D", "9H", "TH"), id="provided-7-8-9-T"),
    pytest.param(("8S", "9D", "TH", "JC"), id="confirmation-8-9-T-J"),
    pytest.param(("9S", "TD", "JH", "QC"), id="confirmation-9-T-J-Q"),
]


@pytest.mark.parametrize("hand", RUNS_ACROSS_9_AND_10)
def test_find_runs_across_9_and_10(hand):
    """Is a run of four that crosses 9 and 10 one run of four cards?

    Bug found on 2026-12-05. Card.sort_value gave T the rank value 11, so find_runs saw
    a gap between 9 and T, and split each of these runs. The bug report provided the
    7-8-9-T case. The other two cases confirm the same gap.
    """

    cards = [Card(*c) for c in hand]

    runs = find_runs(cards)

    assert [[str(c) for c in run] for run in runs] == [list(hand)]


# ---
# find_flushes

FLUSHES = [
    pytest.param(("2C", "3C", "4C", "8C"), "QS", ["2C", "3C", "4C", "8C"], id="four"),
    pytest.param(
        ("2C", "3C", "4C", "8C"),
        "TC",
        ["2C", "3C", "4C", "8C", "TC"],
        id="five",
    ),
    pytest.param(("2C", "3S", "4C", "8C"), "TD", [], id="none"),
    # The bug report of 2026-12-05 found this case. Before the fix, it gave 2C 4C 8C TC.
    pytest.param(("2C", "3S", "4C", "8C"), "TC", [], id="three-and-cut"),
]


@pytest.mark.parametrize("hand, cut, expected", FLUSHES)
def test_find_flushes(hand, cut, expected):
    """Is a flush only four cards of the hand, or those four and the cut card?"""

    cards = [Card(*c) for c in hand]

    found = [str(c) for c in find_flushes(cards, Card(*cut))]

    assert found == expected


FLUSH_SCORES = [
    pytest.param(("2C", "4C", "8C", "QC"), "KS", False, 4, id="hand-four-card"),
    pytest.param(("2C", "4C", "8C", "QC"), "KC", False, 5, id="hand-five-card"),
    pytest.param(("2C", "4S", "8C", "QC"), "KC", False, 0, id="hand-three-and-cut"),
    pytest.param(("2C", "4C", "8C", "QC"), "KS", True, 0, id="crib-four-card"),
    pytest.param(("2C", "4C", "8C", "QC"), "KC", True, 5, id="crib-five-card"),
]

# NOTE: Bug 2 of the report of 2026-12-05. Each hand scores only its flush. The hands
# hold no fifteens, pairs, runs or nobs, so the score is the flush points alone.


@pytest.mark.parametrize("hand, cut, crib, expected", FLUSH_SCORES)
def test_score_hand_flush(hand, cut, crib, expected):
    """Does a flush score by the standard rules for a hand and for a crib?

    A hand scores 4 for four hand cards of one suit, and 5 when the cut card matches.
    A crib scores 5 for a flush of all five cards, and nothing for a flush of four.
    """

    cards = [Card(*c) for c in hand]

    assert score_hand(cards, Card(*cut), five_card_flush=crib) == expected


# ---
# find_combinations and score

COMBINATIONS = [
    pytest.param(
        ("4C", "5C", "6D", "5S"),
        "QS",
        {
            "fifteen": [
                ("5C", "QS"),
                ("5S", "QS"),
                ("4C", "5C", "6D"),
                ("4C", "6D", "5S"),
            ],
            "pair": [("5C", "5S")],
            "run": [("4C", "5C", "6D"), ("4C", "5S", "6D")],
            "nobs": [],
        },
        id="4-5-5-6-Q",
    ),
    pytest.param(
        ("3C", "2S", "6D", "8H"),
        "3S",
        {"fifteen": [], "pair": [("3C", "3S")], "run": [], "nobs": []},
        id="3-2-6-8-3",
    ),
    pytest.param(
        ("3C", "TC", "JS", "8C"),
        "6S",
        {"fifteen": [], "pair": [], "run": [], "nobs": ["JS"]},
        id="nobs",
    ),
    pytest.param(
        ("5H", "5D", "JC", "KS"),
        None,
        {
            "fifteen": [("5H", "JC"), ("5H", "KS"), ("5D", "JC"), ("5D", "KS")],
            "pair": [("5H", "5D")],
            "run": [],
            "nobs": [],
        },
        id="no-cut",
    ),
]

# NOTE: Each dict is a hand count. 4-5-5-6 with a queen has 5 + Q twice and 4 + 5 + 6
# twice, the pair of fives, and the double run 4-5-6. 3-2-6-8-3 has only the pair of
# threes. The jack of spades with a cut of spades is nobs. With no cut, 5-5-J-K has
# each five with the jack and with the king, and the pair of fives.


@pytest.mark.parametrize("hand, cut, expected", COMBINATIONS)
def test_find_combinations(hand, cut, expected):
    """Does each category hold the combinations of the hand count?"""

    cards = [Card(*c) for c in hand]
    cut_card = Card(*cut) if cut else None

    found = find_combinations(cards, cut_card)

    # Each category but nobs holds combinations. nobs holds single cards.
    shown = {
        key: [tuple(str(c) for c in combo) for combo in found[key]]
        for key in ("fifteen", "pair", "run")
    }
    shown["nobs"] = [str(c) for c in found["nobs"]]

    assert found.keys() == expected.keys()
    assert shown == expected


SCORES = [
    pytest.param(("4C", "5C", "6D", "5S"), "QS", (8, 2, 6, 0), id="4-5-5-6-Q"),
    pytest.param(("3C", "2S", "6D", "8H"), "3S", (0, 2, 0, 0), id="3-2-6-8-3"),
    pytest.param(("3C", "2S", "TD", "8H"), "6S", (2, 0, 0, 0), id="3-2-T-8-6"),
    pytest.param(("3C", "2S", "AS", "7H"), "9S", (2, 0, 3, 0), id="3-2-A-7-9"),
    pytest.param(("3C", "TC", "JS", "8C"), "6S", (0, 0, 0, 1), id="nobs"),
]

# NOTE: Each row is a hand count of the points, keyed fifteen, pair, run and nobs:
# - 4-5-5-6-Q scores four fifteens (8), a pair (2) and a double run of three (6)
# - 3-2-6-8-3 scores a pair of threes (2)
# - 3-2-T-8-6 scores one fifteen, T + 3 + 2 (2)
# - 3-2-A-7-9 scores one fifteen, 9 + 3 + 2 + A (2), and the run A-2-3 (3)
# - nobs scores the jack of spades with a cut of spades (1)


@pytest.mark.parametrize("hand, cut, expected", SCORES)
def test_score(hand, cut, expected):
    """Do the points of each category match the hand count?"""

    cards = [Card(*c) for c in hand]

    points = score(find_combinations(cards, Card(*cut)))

    assert tuple(points[k] for k in ("fifteen", "pair", "run", "nobs")) == expected


# ---
# score_ranks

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

# NOTE: Each score is a hand count of the fifteens, pairs and runs.


@pytest.mark.parametrize("ranks, expected", SCORE_RANKS)
def test_score_ranks(ranks, expected):
    """Do the fifteens, pairs and runs of each set of ranks match the hand count?"""

    cards = [Card(r, "H") for r in ranks]

    assert score_ranks(rank_key(cards)) == expected


# ---
# rank_key

RANK_KEYS = [
    pytest.param(("A",), 1, id="A"),
    pytest.param(("K",), 5**12, id="K"),
    # Four fives (4 * 5**4 = 2500) and a jack (5**10 = 9765625).
    pytest.param(("5", "5", "5", "5", "J"), 9768125, id="5-5-5-5-J"),
    pytest.param(("J", "5", "5", "5", "5"), 9768125, id="J-5-5-5-5"),
]

# NOTE: Each key is a hand calculation. A rank at place i in A, 2, ..., K adds 5**i.


@pytest.mark.parametrize("ranks, expected", RANK_KEYS)
def test_rank_key(ranks, expected):
    """Does each set of ranks give its hand-calculated key, in any order?"""

    cards = [Card(r, "H") for r in ranks]

    assert rank_key(cards) == expected


# ---
# score_cuts

SCORE_CUTS = [
    # J-5-6-7 with a five scores two fifteens (4), a pair (2) and a double run of three
    # (6), 12. The cut of hearts adds nobs for the jack of hearts (1).
    pytest.param(
        ("JH", "5D", "6S", "7C"), ("5H", "5S"), False, False, [13, 12], id="nobs"
    ),
    # 2-3-4-9 with a jack scores fifteens 2+3+J and 2+4+9 (4) and a run of three (3), 7.
    # The dealer adds nibs for the jack cut (2).
    pytest.param(
        ("2H", "3D", "4S", "9C"), ("JD",), False, False, [7], id="pone-no-nibs"
    ),
    pytest.param(("2H", "3D", "4S", "9C"), ("JD",), True, False, [9], id="dealer-nibs"),
    # With no cut, the hand 5-5-J-K alone scores four fifteens (8) and a pair (2).
    pytest.param(("5H", "5D", "JC", "KS"), (None,), False, False, [10], id="no-cut"),
]

# NOTE: Each score is a hand count.


@pytest.mark.parametrize("hand, cuts, nibs, crib, expected", SCORE_CUTS)
def test_score_cuts(hand, cuts, nibs, crib, expected):
    """Does the hand score its hand count with each cut, in the order of the cuts?"""

    cards = [Card(*c) for c in hand]
    cut_cards = [Card(*c) if c else None for c in cuts]

    scores = score_cuts(cards, cut_cards, include_nibs=nibs, five_card_flush=crib)

    assert scores == expected


# ---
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


# ---
# score_breakdown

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

# NOTE: Each row of points is a hand count, keyed fifteen, pair, run, flush, nobs, nibs.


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
