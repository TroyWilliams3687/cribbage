"""Compute the expected averages of hands and cribs, and evaluate each discard."""

import os

from multiprocessing import Pool
from typing import TYPE_CHECKING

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
# Functions


def cut_cards(hand: list[Card], known: list[Card] | None) -> list[Card]:
    """Form the cards of the deck that are not in hand or known, in deck order."""

    excluded = set(hand) | set(known or [])

    return [c for c in DECK if c not in excluded]


def cut_scores(
    hand: list[Card],
    known: list[Card] | None = None,
    five_card_flush: bool = False,
) -> list[tuple[Card, int]]:
    """Score four cards (hand) with each card not in hand or known as the cut.

    Nibs does not count.

    Args:
        hand: The four cards to score.
        known: The cards known to be out of the deck, other than hand. None for no
            cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.

    Returns:
        A list of tuples of the cut card and the score, in deck order.
    """

    deck = cut_cards(hand, known)
    scores = score_cuts(
        hand,
        deck,
        include_nibs=False,
        five_card_flush=five_card_flush,
    )

    return list(zip(deck, scores, strict=True))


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
    # score. expected_average_crib calls it 1,035 times for each discard.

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

    excluded = set(hand) | set(discard)
    deck = [c for c in DECK if c not in excluded]

    crib_averages = [
        crib_average(discard + list(pair), known=hand)
        for pair in hand_combinations(deck, combination_length=2)
    ]

    return sum(crib_averages) / len(crib_averages)


def evaluate_discards(hand: list[Card]) -> Iterator[dict]:
    """Evaluate each of the 15 discards of six cards (hand) with evaluate_discard.

    Each discard runs in a worker process of its own.

    Args:
        hand: The six cards dealt.

    Yields:
        The dict that evaluate_discard returns, for each discard in the order of
        discard_candidates, as its worker finishes.
    """

    candidates = discard_candidates(hand)

    # One pool for all the candidates, with no more workers than candidates. imap gives
    # the results in the order of the candidates.
    workers = min(len(candidates), os.process_cpu_count() or 1)

    with Pool(processes=workers) as p:
        yield from p.imap(evaluate_split, candidates)


def discard_candidates(hand: list[Card]) -> list[tuple[list[Card], list[Card]]]:
    """Split six cards (hand) into each four to keep and the two to discard.

    Returns:
        A list of the 15 splits, each a tuple of the four cards kept and the two
        discarded, in the order of hand.
    """

    return [
        (list(keep), [c for c in hand if c not in keep])
        for keep in hand_combinations(hand, combination_length=4)
    ]


def evaluate_split(split: tuple[list[Card], list[Card]]) -> dict:
    """Evaluate a split, as discard_candidates returns, with evaluate_discard.

    Pool.imap passes one argument, so this unpacks the split.
    """

    return evaluate_discard(*split)


def evaluate_discard(keep: list[Card], discard: list[Card]) -> dict:
    """Score the four cards kept (keep) and the two discarded to the crib (discard).

    Returns:
        A dict with the keys hand (the cards kept), value, discard, expected_average,
        expected_average_crib, delta_pone and delta_dealer.
    """

    values = {
        "hand": keep,
        "value": score_hand(keep, None),
        "discard": discard,
        "expected_average": expected_average(keep, discard),
        "expected_average_crib": expected_average_crib(keep, discard),
    }

    values["delta_pone"] = values["expected_average"] - values["expected_average_crib"]
    values["delta_dealer"] = (
        values["expected_average"] + values["expected_average_crib"]
    )

    return values
