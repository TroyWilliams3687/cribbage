"""Check the expected hand averages against the published values of Myers (2021).

How the book computes its values:

- The average hand is exact. It is the total score of the four cards kept, over the 46
  possible cut cards, divided by 46.
- The average crib is not computed. It is the mean of three published crib tables, by
  Craig Hessel, DeLynn Colvert and George Rasmussen, built from the discards of
  champion players.
- The expected average is the average hand plus the average crib for the dealer, and
  the average hand minus the average crib for the pone.
- The book ignores suits, so no hand in it can score a flush.

The code takes the two opponent cards in the crib as random cards from the rest of the
deck. Its crib averages, and with them the expected averages and the best discards,
differ from the book for that reason, not because of a bug. Only the average hand is
the same calculation in the book and in the code.

Two tests follow from that:

- The introduction prints the average hand of each keep for two hands. These values
  are checked against the code directly, within 0.005.
- The introduction prints the three crib tables for eight tosses. A table row with one
  of these tosses is predicted from the code's average hand, plus the mean of the three
  crib values for the dealer, or minus it for the pone. The prediction is checked
  against the expected average in the book, within 0.01. The table values and the book
  value each carry a rounding error of up to 0.005.

Each case gives the four cards kept with suits chosen so that no flush can form. The
book gives each value to two decimals.

Reference:
    Myers, A. (2021). Cribbage discards (3rd ed.). Blurb.
    ISBN 978-1-389-64589-1
"""

import pytest

from cribbage.analytics import expected_average
from cribbage.cards import Card
from statistics import mean


# ---
# Constants

# NOTE: Hand 01190 (A-A-4-5-Q-Q) is the worked example in the introduction, with all
# eight unique keeps. Hand 00097 (A-A-A-2-3-9) is the example of a low relative
# difference, with the two best keeps. Each row gives the hand number, the six cards of
# the book, the four cards kept, the two tossed, the ranks of the toss and the average
# hand of the book.

# fmt: off
MYERS_AVERAGE_HANDS = [
    ("01190", "A-A-4-5-Q-Q", "4C 5S QH QD", "AH AD", "A-A",  8.17),
    ("01190", "A-A-4-5-Q-Q", "AH 5S QH QD", "AD 4C", "A-4",  7.70),
    ("01190", "A-A-4-5-Q-Q", "AH 4C QH QD", "AD 5S", "A-5",  7.70),
    ("01190", "A-A-4-5-Q-Q", "AH 4C 5S QH", "AD QD", "A-Q",  7.00),
    ("01190", "A-A-4-5-Q-Q", "AH AD QH QD", "4C 5S", "4-5",  5.48),
    ("01190", "A-A-4-5-Q-Q", "AH AD 5S QH", "4C QD", "4-Q",  6.09),
    ("01190", "A-A-4-5-Q-Q", "AH AD 4C QH", "5S QD", "5-Q",  8.43),
    ("01190", "A-A-4-5-Q-Q", "AH AD 4C 5S", "QH QD", "Q-Q",  6.04),
    ("00097", "A-A-A-2-3-9", "AH AD AC 9D", "2S 3H", "2-3",  7.61),
    ("00097", "A-A-A-2-3-9", "AH AD 2S 3H", "AC 9D", "A-9", 11.20),
]
# fmt: on

# NOTE: The crib tables of the introduction, for hand 01190, keyed by the ranks of the
# toss. Each entry holds the average crib of Hessel, Colvert and Rasmussen, in order.

MYERS_CRIB_DEALER = {
    "A-A": (5.26, 5.40, 5.51),
    "A-4": (5.45, 5.40, 5.41),
    "A-5": (5.48, 5.50, 5.38),
    "A-Q": (3.39, 3.40, 3.50),
    "4-5": (6.54, 6.40, 6.53),
    "4-Q": (3.63, 3.50, 3.63),
    "5-Q": (6.71, 6.60, 6.59),
    "Q-Q": (4.66, 4.80, 4.93),
}

MYERS_CRIB_PONE = {
    "A-A": (6.07, 6.20, 5.59),
    "A-4": (5.74, 5.70, 5.62),
    "A-5": (6.06, 6.00, 5.81),
    "A-Q": (4.41, 4.40, 4.24),
    "4-5": (7.46, 7.20, 6.44),
    "4-Q": (4.49, 4.40, 4.50),
    "5-Q": (7.42, 7.30, 7.10),
    "Q-Q": (5.89, 5.80, 5.36),
}

# NOTE: Rows of the book's tables that toss one of the eight tosses above. Each row
# gives the hand number, the role, the six cards of the book, the four cards kept, the
# two tossed, the ranks of the toss and the expected average of the book. Rows that
# keep a jack are left out. The book ignores suits, so it cannot say how it scores nobs.

# fmt: off
MYERS_EXPECTED_AVERAGES = [
    ("01190", "dealer", "A-A-4-5-Q-Q",    "AH AD 4C QH", "5S QD", "5-Q", 15.07),
    ("01190", "pone",   "A-A-4-5-Q-Q",    "AH 4C 5S QH", "AD QD", "A-Q",  2.65),
    ("04172", "dealer", "A-4-4-4-4-5",    "4H 4D 4C 4S", "AH 5D", "A-5", 19.19),
    ("04172", "pone",   "A-4-4-4-4-5",    "4H 4D 4C 4S", "AH 5D", "A-5",  7.78),
    ("04179", "dealer", "A-4-4-4-4-Q",    "4H 4D 4C 4S", "AH QD", "A-Q", 17.17),
    ("04179", "pone",   "A-4-4-4-4-Q",    "4H 4D 4C 4S", "AH QD", "A-Q",  9.39),
    ("04181", "pone",   "A-4-4-4-5-5",    "4H 4D 4C 5S", "AH 5D", "A-5",  4.26),
    ("04182", "dealer", "A-4-4-4-5-6",    "4H 4D 5C 6S", "AS 4C", "A-4", 20.88),
    ("04183", "dealer", "A-4-4-4-5-7",    "4H 4D 4C 7S", "AS 5D", "A-5", 18.58),
    ("04183", "pone",   "A-4-4-4-5-7",    "4H 4D 4C 7S", "AH 5D", "A-5",  7.17),
    ("04188", "dealer", "A-4-4-4-5-Q",    "AH 4D 4C 4S", "5H QD", "5-Q", 16.24),
    ("04188", "pone",   "A-4-4-4-5-Q",    "4H 4D 4C 5S", "AH QD", "A-Q",  5.87),
    ("04203", "dealer", "A-4-4-4-7-Q",    "4H 4D 4C 7S", "AS QD", "A-Q", 16.56),
    ("04203", "pone",   "A-4-4-4-7-Q",    "4H 4D 4C 7S", "AS QD", "A-Q",  8.78),
    ("04223", "dealer", "A-4-4-4-Q-Q",    "AH 4D 4C 4S", "QH QD", "Q-Q", 14.27),
    ("04223", "pone",   "A-4-4-4-Q-Q",    "AH 4D 4C QS", "4H QD", "4-Q",  3.88),
    ("04226", "dealer", "A-4-4-5-5-5",    "4H 5D 5C 5S", "AS 4D", "A-4", 18.34),
    ("04226", "pone",   "A-4-4-5-5-5",    "4H 5D 5C 5S", "AS 4D", "A-4",  7.23),
    ("04227", "dealer", "A-4-4-5-5-6",    "4H 5D 5C 6S", "AS 4D", "A-4", 21.25),
    ("04227", "pone",   "A-4-4-5-5-6",    "4H 5D 5C 6S", "AS 4D", "A-4", 10.14),
    ("04233", "pone",   "A-4-4-5-5-Q",    "4H 4D 5C 5S", "AH QD", "A-Q",  4.95),
    ("04235", "dealer", "A-4-4-5-6-6",    "4H 5D 6C 6S", "AS 4D", "A-4", 20.68),
    ("04241", "dealer", "A-4-4-5-6-Q",    "4H 4D 5C 6S", "AH QD", "A-Q", 19.04),
    ("04241", "pone",   "A-4-4-5-6-Q",    "4H 4D 5C 6S", "AH QD", "A-Q", 11.26),
    ("04243", "dealer", "A-4-4-5-7-7",    "4H 4D 7C 7S", "AS 5D", "A-5", 14.71),
    ("04243", "pone",   "A-4-4-5-7-7",    "4H 4D 7C 7S", "AS 5D", "A-5",  3.30),
    ("04248", "pone",   "A-4-4-5-7-Q",    "4H 4D 5C 7S", "AH QD", "A-Q",  3.13),
    ("07332", "pone",   "2-2-7-7-Q-Q",    "2H 2D 7C 7S", "QH QD", "Q-Q",  0.23),
    ("14273", "dealer", "4-5-5-6-Q-Q",    "4H 5D 5C 6S", "QS QD", "Q-Q", 20.75),
    ("14273", "pone",   "4-5-5-6-Q-Q",    "4H 5D 5C 6S", "QH QD", "Q-Q", 10.27),
    ("14340", "dealer", "4-5-5-10-10-10", "5H TD TC TS", "4S 5D", "4-5", 19.53),
    ("14342", "dealer", "4-5-5-10-10-Q",  "5H 5D TC TS", "4S QD", "4-Q", 17.33),
    ("14342", "pone",   "4-5-5-10-10-Q",  "5H 5D TC TS", "4S QD", "4-Q",  9.28),
]
# fmt: on


# ---
# Functions


@pytest.mark.parametrize(
    "number, six, keep, toss, ranks, book",
    MYERS_AVERAGE_HANDS,
    ids=[f"{row[0]}-toss-{row[4]}" for row in MYERS_AVERAGE_HANDS],
)
def test_expected_average_myers(number, six, keep, toss, ranks, book):
    """Does the expected average of each hand match the book, to two decimals?

    The hand number, the six cards and the ranks of the toss name the row of the book.
    The test does not use them.
    """

    hand = [Card(*c) for c in keep.split()]
    discard = [Card(*c) for c in toss.split()]

    assert expected_average(hand, discard) == pytest.approx(book, abs=0.005)


@pytest.mark.parametrize(
    "number, role, six, keep, toss, ranks, book",
    MYERS_EXPECTED_AVERAGES,
    ids=[f"{row[0]}-{row[1]}" for row in MYERS_EXPECTED_AVERAGES],
)
def test_expected_average_myers_table(number, role, six, keep, toss, ranks, book):
    """Does the code's average hand, with the book's crib, give the book's value?

    The hand number and the six cards name the row of the book. The test does not use
    them.
    """

    hand = [Card(*c) for c in keep.split()]
    discard = [Card(*c) for c in toss.split()]

    average_hand = expected_average(hand, discard)

    # The dealer keeps the crib, so it adds. The pone gives it away, so it subtracts.
    if role == "dealer":
        predicted = average_hand + mean(MYERS_CRIB_DEALER[ranks])

    else:
        predicted = average_hand - mean(MYERS_CRIB_PONE[ranks])

    assert predicted == pytest.approx(book, abs=0.01)
