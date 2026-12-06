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

    from cribbage.cards import Card


# ---
# Types

# The key of the delta that a player ranks the discards by.
type DeltaKey = Literal["delta_pone", "delta_dealer"]


# ---
# Classes


class CutScore(TypedDict, closed=True):
    """The score of a hand with one cut card.

    A plain dict at run time. Build it as a dict literal. A call of the class is
    slower.
    """

    cut: ReadOnly[Card]
    score: ReadOnly[int]


class Split(TypedDict, closed=True):
    """Four cards to keep, and the two to discard to the crib.

    A plain dict at run time. Build it as a dict literal. A call of the class is
    slower.
    """

    keep: ReadOnly[list[Card]]
    discard: ReadOnly[list[Card]]


class DiscardOption(TypedDict, closed=True):
    """The scores of one way to keep four cards and discard two to the crib.

    A plain dict at run time. Build it as a dict literal. A call of the class is
    slower.

    Args:
        keep: The four cards kept.
        discard: The two cards discarded to the crib.
        value: The score of the cards kept, with no cut.
        expected_average: The expected average of the cards kept (EA).
        expected_average_crib: The expected average of the crib (CEA).
        delta_pone: EA - CEA. The crib scores for the dealer, so the pone subtracts it.
        delta_dealer: EA + CEA.
    """

    keep: ReadOnly[list[Card]]
    discard: ReadOnly[list[Card]]
    value: ReadOnly[int]
    expected_average: ReadOnly[float]
    expected_average_crib: ReadOnly[float]
    delta_pone: ReadOnly[float]
    delta_dealer: ReadOnly[float]


# ---
# Functions


def cut_cards(hand: list[Card], known: list[Card] | None) -> list[Card]:
    """Form the cards of the deck that are not in hand or known.

    The cards keep the order of the deck.
    """

    excluded = set(hand) | set(known or [])

    return [c for c in DECK if c not in excluded]


def cut_scores(
    hand: list[Card],
    known: list[Card] | None = None,
    five_card_flush: bool = False,
) -> list[CutScore]:
    """Score four cards (hand) with each card not in hand or known as the cut.

    Nibs does not count.

    Args:
        hand: The four cards to score.
        known: The cards known to be out of the deck, other than hand. None for no
            cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.

    Returns:
        The score with each cut, in deck order.
    """

    deck = cut_cards(hand, known)
    scores = score_cuts(
        hand,
        deck,
        include_nibs=False,
        five_card_flush=five_card_flush,
    )

    rows: list[CutScore] = [
        {"cut": cut, "score": score} for cut, score in zip(deck, scores, strict=True)
    ]

    return rows


def expected_average(
    hand: list[Card],
    known: list[Card] | None = None,
    five_card_flush: bool = False,
) -> float:
    """Compute the expected average score of four cards (hand) over all cuts.

    Each card of the deck that is not in hand or known is a possible cut. The average is
    the total score over these cuts, divided by the number of cuts. Nibs does not count.

    Args:
        hand: The four cards to score.
        known: The cards known to be out of the deck, other than hand. None for no
            cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.
    """

    scores = score_cuts(
        hand,
        cut_cards(hand, known),
        include_nibs=False,
        five_card_flush=five_card_flush,
    )

    # NOTE: This calls score_cuts, not cut_scores, so it forms no tuples of cut and
    # score. crib_average calls it 1,035 times for each discard.

    return sum(scores) / len(scores)


def crib_average(crib: list[Card], known: list[Card]) -> float:
    """Compute the expected average score of four cards (crib) as a crib.

    Only a flush of five cards counts. The cards of known are out of the deck, so none
    of them is a cut.
    """

    return expected_average(crib, known, five_card_flush=True)


def expected_average_crib(hand: list[Card], discard: list[Card]) -> float:
    """Compute the expected average score of the crib that two cards (discard) start.

    The other two cards of the crib are each pair of cards not in hand or discard. The
    result is the mean, over these pairs, of the expected average of each crib.

    Args:
        hand: The four cards kept. None of them is in the crib or the cut.
        discard: The two cards discarded to the crib.
    """

    deck = cut_cards(hand, discard)

    crib_averages = [
        crib_average(discard + list(pair), known=hand)
        for pair in hand_combinations(deck, combination_length=2)
    ]

    return sum(crib_averages) / len(crib_averages)


def evaluate_discards(hand: list[Card]) -> Iterator[DiscardOption]:
    """Evaluate each of the 15 discards of six cards (hand) with evaluate_discard.

    The discards run in a pool of worker processes, at most one for each CPU.

    Args:
        hand: The six cards dealt.

    Yields:
        The option that evaluate_discard returns, for each discard in the order of
        discard_candidates, as its worker finishes.
    """

    candidates = discard_candidates(hand)

    # One pool for all the candidates, with no more workers than candidates. imap gives
    # the results in the order of the candidates.
    workers = min(len(candidates), os.process_cpu_count() or 1)

    with Pool(processes=workers) as p:
        yield from p.imap(evaluate_split, candidates)


def discard_candidates(hand: list[Card]) -> list[Split]:
    """Split six cards (hand) into each four to keep and the two to discard.

    Returns:
        The 15 splits, in the order of hand_combinations.
    """

    splits: list[Split] = [
        {"keep": list(keep), "discard": [c for c in hand if c not in keep]}
        for keep in hand_combinations(hand, combination_length=4)
    ]

    return splits


def evaluate_split(split: Split) -> DiscardOption:
    """Evaluate a split, as discard_candidates returns, with evaluate_discard.

    Pool.imap passes one argument, so this reads the fields of the split.
    """

    return evaluate_discard(split["keep"], split["discard"])


def evaluate_discard(keep: list[Card], discard: list[Card]) -> DiscardOption:
    """Score the four cards kept (keep) and the two discarded to the crib (discard)."""

    average_hand = expected_average(keep, discard)
    average_crib = expected_average_crib(keep, discard)

    option: DiscardOption = {
        "keep": keep,
        "discard": discard,
        "value": score_hand(keep, None),
        "expected_average": average_hand,
        "expected_average_crib": average_crib,
        "delta_pone": average_hand - average_crib,
        "delta_dealer": average_hand + average_crib,
    }

    return option
