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
the same calculation in the book and in the code, so only the average hand is tested.

Each case gives the four cards kept with suits chosen so that no flush can form. The
book gives each value to two decimals.

Reference:
    Myers, A. (2021). Cribbage discards (3rd ed.). Blurb.
    ISBN 978-1-389-64589-1
"""

import pytest

from cribbage.analytics import expected_average
from cribbage.cards import Card


# ---
# Constants

# NOTE: Hand 01190 (A-A-4-5-Q-Q) is the worked example in the introduction, with all
# eight unique keeps. Hand 00097 (A-A-A-2-3-9) is the example of a low relative
# difference, with the two best keeps.

MYERS_AVERAGE_HANDS = [
    pytest.param("4C 5S QH QD", "AH AD", 8.17, id="01190-toss-A-A"),
    pytest.param("AH 5S QH QD", "AD 4C", 7.70, id="01190-toss-A-4"),
    pytest.param("AH 4C QH QD", "AD 5S", 7.70, id="01190-toss-A-5"),
    pytest.param("AH 4C 5S QH", "AD QD", 7.00, id="01190-toss-A-Q"),
    pytest.param("AH AD QH QD", "4C 5S", 5.48, id="01190-toss-4-5"),
    pytest.param("AH AD 5S QH", "4C QD", 6.09, id="01190-toss-4-Q"),
    pytest.param("AH AD 4C QH", "5S QD", 8.43, id="01190-toss-5-Q"),
    pytest.param("AH AD 4C 5S", "QH QD", 6.04, id="01190-toss-Q-Q"),
    pytest.param("AH AD AC 9D", "2S 3H", 7.61, id="00097-toss-2-3"),
    pytest.param("AH AD 2S 3H", "AC 9D", 11.20, id="00097-toss-A-9"),
]


# ---
# Functions


@pytest.mark.parametrize("keep, toss, book", MYERS_AVERAGE_HANDS)
def test_expected_average_myers(keep, toss, book):
    """Does the expected average of each hand match the book, to two decimals?"""

    hand = [Card(*c) for c in keep.split()]
    discard = [Card(*c) for c in toss.split()]

    assert expected_average(hand, discard) == pytest.approx(book, abs=0.005)
