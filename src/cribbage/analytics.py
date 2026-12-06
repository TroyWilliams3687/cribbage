"""Compute the expected averages of hands and cribs, and evaluate each discard."""

import os

from multiprocessing import Pool
from typing import TYPE_CHECKING

from cribbage.cards import (
    hand_combinations,
    score_hand,
    score_cuts,
    DECK,
    display_hand,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from cribbage.cards import Card


# ---
# Functions


def expected_average(
    hand: list[Card],
    discard: list[Card] | None = None,
    five_card_flush: bool = False,
    *,
    callback: Callable[[str], None] | None = None,
) -> float:
    """Compute the expected average score of four cards (hand) over all cuts.

    Each card of the deck that is not in hand or discard is a possible cut. The average
    is the total score over these cuts, divided by the number of cuts. Nibs does not
    count.

    Args:
        hand: The four cards to score.
        discard: The cards known to be out of the deck, other than hand. None for no
            cards.
        five_card_flush: Score as a crib, where only a flush of five cards counts.
        callback: A function that receives one line of text for each cut, with the
            cards and the score. None for no text.
    """

    assert len(hand) == 4

    # The deck without the cards of the hand and the discard
    excluded = set(hand) | set(discard or [])
    deck = [c for c in DECK if c not in excluded]

    scores = score_cuts(
        hand,
        deck,
        include_nibs=False,
        five_card_flush=five_card_flush,
    )
    total = sum(scores)

    if callback:
        for i, (cut, value) in enumerate(zip(deck, scores)):
            cards = display_hand(sorted(hand) + [cut], cool=True, as_string=True)
            callback(f"{i:>2}: {cards} = {value:>2}")

    return total / len(deck)


def _calc_crib_average(pair, discard=None, base_cards=None):
    """Compute the expected average score of a crib of base_cards and pair.

    The cards of discard are out of the deck, so none of them is a cut.
    """

    assert len(base_cards) == 2
    assert len(pair) == 2

    crib = base_cards + list(pair)
    hand_average = expected_average(crib, discard, five_card_flush=True)

    return hand_average


def expected_average_crib(hand: list[Card], discard: list[Card]) -> float:
    """Compute the expected average score of the crib that two cards (discard) start.

    The other two cards of the crib are each pair of cards not in hand or discard. The
    result is the mean, over these pairs, of the expected average of each crib.

    Args:
        hand: The four cards kept. None of them is in the crib or the cut.
        discard: The two cards discarded to the crib.
    """

    assert len(hand) == 4
    assert len(discard) == 2

    excluded = set(hand) | set(discard)
    deck = [c for c in DECK if c not in excluded]

    crib_averages = [
        _calc_crib_average(pair, discard=hand, base_cards=discard)
        for pair in hand_combinations(deck, combination_length=2)
    ]

    # NOTE: The cards of hand go to _calc_crib_average as its discard, so none of them
    # is a cut.

    return sum(crib_averages) / len(crib_averages)


def discard_consider_all_combos(
    hand: list[Card],
    *,
    callback: Callable[[str], None] | None = None,
) -> list[dict]:
    """Evaluate each of the 15 discards of six cards (hand) with evaluate_discard.

    Args:
        hand: The six cards dealt.
        callback: A function that receives one line of text for each discard, with the
            cards kept and the cards discarded. None for no text.

    Returns:
        A list of the dicts that evaluate_discard returns, in the order of
        discard_candidates.
    """

    assert len(hand) == 6

    candidates = discard_candidates(hand)

    # One pool for all the candidates, with no more workers than candidates. imap gives
    # the results in the order of the candidates, so the callback runs in this process
    # as each one finishes.
    workers = min(len(candidates), os.process_cpu_count() or 1)

    combos = []
    with Pool(processes=workers) as p:
        for i, values in enumerate(p.imap(evaluate_split, candidates), start=1):
            if callback:
                kept = display_hand(sorted(values["hand"]), cool=True)
                thrown = display_hand(sorted(values["discard"]), cool=True)
                callback(f"{i:>2} H = {kept} D = {thrown}")

            combos.append(values)

    return combos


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
