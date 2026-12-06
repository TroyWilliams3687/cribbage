"""Compute the expected averages of hands and cribs, and evaluate each discard."""

import os

from multiprocessing import Pool
from typing import TYPE_CHECKING, Literal, ReadOnly, TypedDict

from cribbage.cards import (
    DECK,
    hand_combinations,
    score_cuts,
    score_hand,
)

if TYPE_CHECKING:
    from collections.abc import Iterator
    from cribbage.cards import Card, Cards, Scores


# ---
# Types

type DeltaKey = Literal["delta_pone", "delta_dealer"]
type CutScores = list[CutScore]
type Splits = list[Split]


# ---
# Classes


class CutScore(TypedDict, closed=True):
    """A cut card, and the points a hand of four cards scores with it.

    A companion return type for cut_scores. It gives one instance for each card that can
    be cut, all for the same hand. For the hand 5H 5D JC KS, with 4S 9H known, three of
    its 46 instances are:

    - {"cut": 5S, "score": 20}: seven fifteens (14) and three pairs of fives (6)
    - {"cut": 2C, "score": 11}: four fifteens (8), the pair of fives (2) and nobs (1)
    - {"cut": 2H, "score": 10}: the same, with no nobs

    Args:
        cut: A card that can be cut.
        score: The points of the four cards and the cut, counted as one hand of five.
            This is not the face value of the cut.

    Note:
        A TypedDict, not a dataclass, for speed. A dataclass took 2.1 times as long to
        build. Build each instance as a dict literal.
    """

    cut: ReadOnly[Card]
    score: ReadOnly[int]


class ScoredCuts(TypedDict, closed=True):
    """The cards left in the deck, and the score of a hand with each as the cut.

    A companion return type for _score_each_cut. For the hand 5H 5D JC KS, with 4S 9H
    known, one instance holds the 46 cards left in the deck and their 46 scores.

    Args:
        cuts: The cards left in the deck.
        scores: The score of the hand with each cut, in the order of cuts.

    Note:
        A TypedDict, not a dataclass, for speed. A dataclass took 2.1 times as long to
        build. Build each instance as a dict literal.
    """

    cuts: ReadOnly[Cards]
    scores: ReadOnly[Scores]


class Split(TypedDict, closed=True):
    """Four cards to keep, and the two to discard to the crib.

    A companion return type for _discard_candidates. One instance is one way to choose
    4 of the 6 cards to keep. _evaluate_discard takes one instance. For the six cards
    5H 5D JC KS 4S 9H, three of the 15 instances are:

    - {"keep": [5H, 5D, JC, KS], "discard": [4S, 9H]}
    - {"keep": [5H, 5D, JC, 4S], "discard": [KS, 9H]}
    - {"keep": [JC, KS, 4S, 9H], "discard": [5H, 5D]}

    Args:
        keep: The four cards to keep.
        discard: The two cards to discard to the crib.

    Note:
        A TypedDict, not a dataclass, for speed. A dataclass took 2.1 times as long to
        build. Build each instance as a dict literal.
    """

    keep: ReadOnly[Cards]
    discard: ReadOnly[Cards]


class DiscardOption(TypedDict, closed=True):
    """The expected scores of one way to choose 4 of the 6 cards to keep.

    A companion return type for _evaluate_discard. One instance holds the expected
    scores of one way to choose 4 of the 6 cards to keep. For the six cards 3H 4D 5D 5S
    JS 2C, three of the 15 instances are:

    keep         discard  value  EA      CEA    delta_pone  delta_dealer
    3H 4D 5D 5S  JS 2C    8      12.478  3.898   8.580      16.376
    3H 4D JS 2C  5D 5S    5       8.174  9.027  -0.853      17.201
    4D 5D 5S 2C  3H JS    2       6.304  3.908   2.396      10.213

    Args:
        keep: The four cards kept.
        discard: The two cards discarded to the crib.
        value: The score of the cards kept, with no cut.
        expected_average: The expected average of the cards kept (EA).
        expected_average_crib: The expected average of the crib (CEA).
        delta_pone: EA - CEA. The crib scores for the dealer, so the pone subtracts it.
        delta_dealer: EA + CEA.

    Note:
        A TypedDict, not a dataclass, for speed. A dataclass took 2.1 times as long to
        build. Build each instance as a dict literal.
    """

    keep: ReadOnly[Cards]
    discard: ReadOnly[Cards]
    value: ReadOnly[int]
    expected_average: ReadOnly[float]
    expected_average_crib: ReadOnly[float]
    delta_pone: ReadOnly[float]
    delta_dealer: ReadOnly[float]


# ---
# Functions


def _cards_left_in_deck(hand: Cards, known: Cards | None) -> Cards:
    """List the cards left in the deck.

    We have 52 cards in a deck. Remove the cards that are known and in the hand. This
    leaves us with the cards left in the deck. For the hand 5H 5D JC KS, with 4S 9H
    known, there are 46 of them, AD AH AC AS 2D ... KD KH KC.

    Args:
        hand: The cards held.
        known: Other cards known to be out of the deck. None for no cards.
    """

    excluded = set(hand) | set(known or [])

    return [c for c in DECK if c not in excluded]


def _score_each_cut(
    hand: Cards,
    known: Cards | None,
    five_card_flush: bool,
) -> ScoredCuts:
    """Score four cards (hand) with each card left in the deck as the cut.

    Nibs does not count, because it scores at the cut, not in the hand.

    Args:
        hand: The four cards to score.
        known: Other cards known to be out of the deck. None for no cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.
    """

    cuts = _cards_left_in_deck(hand, known)

    scores = score_cuts(
        hand,
        cuts,
        include_nibs=False,
        five_card_flush=five_card_flush,
    )

    return {"cuts": cuts, "scores": scores}


def cut_scores(
    hand: Cards,
    known: Cards | None = None,
    five_card_flush: bool = False,
) -> CutScores:
    """Score four cards (hand) with each card that can be cut.

    Nibs does not count, because it scores at the cut, not in the hand. For the hand
    5H 5D JC KS, with 4S 9H known, there are 46 cards that can be cut. Three of them
    give:

    - 5S gives 20: seven fifteens (14) and three pairs of fives (6)
    - 2C gives 11: four fifteens (8), the pair of fives (2) and nobs (1)
    - 2H gives 10: the same, with no nobs

    Args:
        hand: The four cards to score.
        known: Other cards known to be out of the deck. None for no cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.

    Returns:
        One CutScore for each card that can be cut.
    """

    scored = _score_each_cut(hand, known, five_card_flush)

    return [
        {"cut": cut, "score": score}
        for cut, score in zip(scored["cuts"], scored["scores"], strict=True)
    ]


def expected_average(
    hand: Cards,
    known: Cards | None = None,
    five_card_flush: bool = False,
) -> float:
    """Compute the expected average score of four cards (hand) over all cuts.

    Each card left in the deck is a cut. The average is the total score of the hand
    with each cut, divided by the number of cuts. Nibs does not count, because it scores
    at the cut, not in the hand. For the hand 5H 5D JC KS, with 4S 9H known, the 46
    cuts score 572 in all, so the average is 572 / 46 = 12.435.

    Args:
        hand: The four cards to score.
        known: Other cards known to be out of the deck. None for no cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.
    """

    scores = _score_each_cut(hand, known, five_card_flush)["scores"]

    return sum(scores) / len(scores)


def _expected_average_crib(hand: Cards, discard: Cards) -> float:
    """Compute the expected average score of the crib that two cards (discard) start.

    The opponent adds two of the 46 cards left in the deck, so there are 1,035 possible
    cribs. Each crib is scored over the 44 cards then left to cut, and scores a flush
    only when all five cards share a suit. The result is the mean over the 1,035 cribs.
    For JS 2C discarded, with 3H 4D 5D 5S kept, it is 3.898.

    Args:
        hand: The four cards kept.
        discard: The two cards discarded to the crib.
    """

    # Form each crib the opponent's two cards can make.
    deck = _cards_left_in_deck(hand, discard)
    cribs = [
        discard + list(pair) for pair in hand_combinations(deck, combination_length=2)
    ]

    averages = [expected_average(crib, hand, five_card_flush=True) for crib in cribs]

    return sum(averages) / len(averages)


def _evaluate_discard(split: Split) -> DiscardOption:
    """Score one way to choose 4 of the 6 cards to keep (split).

    For 3H 4D 5D 5S kept and JS 2C discarded:

    - value, the score of the four cards with no cut: 8
    - expected_average, of the hand (EA): 12.478
    - expected_average_crib, of the crib (CEA): 3.898
    - delta_pone, EA - CEA: 8.580
    - delta_dealer, EA + CEA: 16.376
    """

    keep = split["keep"]
    discard = split["discard"]

    average_hand = expected_average(keep, discard)
    average_crib = _expected_average_crib(keep, discard)

    return {
        "keep": keep,
        "discard": discard,
        "value": score_hand(keep, None),
        "expected_average": average_hand,
        "expected_average_crib": average_crib,
        "delta_pone": average_hand - average_crib,
        "delta_dealer": average_hand + average_crib,
    }


def _discard_candidates(hand: Cards) -> Splits:
    """List each way to choose 4 of the 6 cards (hand) to keep.

    For the six cards 5H 5D JC KS 4S 9H, two of the 15 ways are:

    - keep 5H 5D JC KS, discard 4S 9H
    - keep 5H 5D JC 4S, discard KS 9H

    Returns:
        One Split for each of the 15 ways.
    """

    return [
        {"keep": list(keep), "discard": [c for c in hand if c not in keep]}
        for keep in hand_combinations(hand, combination_length=4)
    ]


def evaluate_discards(hand: Cards) -> Iterator[DiscardOption]:
    """Score each way to choose 4 of the 6 cards (hand) to keep.

    The 15 ways are scored in parallel, in up to one process for each CPU. Each result
    comes as soon as it, and every result before it, is done, so a caller can show
    progress.

    Args:
        hand: The six cards dealt.

    Yields:
        A DiscardOption for one of the 15 ways.
    """

    splits = _discard_candidates(hand)

    # No more processes than splits. imap yields in the order of the splits.
    workers = min(len(splits), os.process_cpu_count() or 1)

    with Pool(processes=workers) as pool:
        yield from pool.imap(_evaluate_discard, splits)
