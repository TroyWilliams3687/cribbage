"""
A module containing advanced methods for the game of cribbage
"""

# ------------
# System Modules - Included with Python

import os

from multiprocessing import Pool

# ------------
# 3rd Party - From pip

# ------------
# Custom Modules

from cribbage.cards import (
    hand_combinations,
    score_hand,
    make_deck,
    display_hand,
)

# -------------


def expected_average(hand, discard=None, five_card_flush=False, **kwargs):
    """

    Given a four card hand, what is the expected average hand value?

    That is, given the rest of the deck, how much on average is the hand
    worth with any particular cut card left in the deck.

    <https://en.wikipedia.org/wiki/Expected_value>

    We take the 4 cards in the hand and calculate all of the possible
    hands that include the cut cards that are left in the deck.

    Essentially, we are assuming that any of the remaining cards could
    be a cut card. We sum the the individual hand values and divide by
    the number of cards remaining in the deck. This yields the expected
    average value of the hand.

    If you want to look at what your discard options could be when dealt
    the 6 card starting hand, you can specify your hand and your
    discard cards.

    The list of discarded cards is a list of cards that you know are not
    in the deck and cannot possible show up as a cut card. These cards
    will be removed from the expected average calculation.

    # Parameter

    hand:list(Card)
        - The list of 4 cards that are the hand we want to analyze.

    discard:list(Card)
        - The list of cards that we know are not in the deck and are not
          a part of the hand.
        - DEFAULT - None

    five_card_flush:bool
        - Score the cards as a crib: only a flush of 5 cards counts.
        - DEFAULT - False

    # Parameter (kwargs)

    callback:func
        - A message callback function used to communicate strings back
          to the caller for writing to STDOUT (or logging or etc...)
        - DEFAULT - None

    # Return

    The average hand value.

    If verbose mode is activate a tuple will be returned, the average
    hand value and the list of hands and cut cards along with the hand
    value.

    """

    assert len(hand) == 4

    callback = kwargs.get("callback", None)

    # Construct the deck removing the cards from the hand
    deck = [c for c in make_deck() if c not in hand]

    # Remove discards from the deck
    if discard:
        deck = [c for c in deck if c not in discard]

    # total = sum([score_hand(hand, cut) for cut in deck])

    # this to implement a callback so we can have verbose mode :(
    total = 0
    for i, cut in enumerate(deck):

        value = score_hand(hand, cut, five_card_flush=five_card_flush)
        total += value

        if callback:


            callback(
                f"{i:>2}: {display_hand(sorted(hand) + [cut], cool=True, as_string=True)} = {value:>2}"
            )

    return total/len(deck)


def _calc_crib_average(pair, discard=None, base_cards=None):
    """
    Form a crib hand from the two base_cards and the cards in the pair.
    Provide discard cards to get a better estimate of the average.

    Returns the result

    """

    assert len(base_cards) == 2
    assert len(pair) == 2

    crib = base_cards + list(pair)

    # use the hand as the discard i.e. we know about those values
    hand_average = expected_average(crib, discard, five_card_flush=True)

    return hand_average


def expected_average_crib(hand, discard):
    """
    Given the 4 card hand and the 2 card discard, calculate the expected
    crib average value by iterating through rest of the cards in the
    deck forming cribs with the discard. Take the average of all of the
    expected_averages of these cribs. This will yield the expected crib
    average

    1. Creating a deck of cards and removing the 6 cards from the
    initial hand

    2. Iterate through all 2 card combinations left within the deck

    3. Combine the 2 cards with the discarded cards to form the crib

    4. calculated the expected average of the crib combination - use the
    hand of cards that we keep as the discard to the method
    expected_average

    5. accumulate the average crib values and the total number of cribs
    considered

    6. divide the total by the number of crib hands to determine the
    crib average

    # Parameters

    hand:list(Card)
        - The list of 4 cards of the hand we want to keep


    discard:list(Card)
        - A list of 2 cards we are discarding to the crib

    # Return

    The expected average value of the crib formed by the discarded cards.

    """

    assert len(hand) == 4
    assert len(discard) == 2

    deck = [c for c in make_deck() if c not in hand + discard]

    # The discarded cards will form the crib We assign the hand to the
    # discard so that the method knows what other cards to remove from
    # the deck to get an accurate average.
    crib_averages = [
        _calc_crib_average(pair, discard=hand, base_cards=discard)
        for pair in hand_combinations(deck, combination_length=2)
    ]

    return sum(crib_averages) / len(crib_averages)


def discard_consider_all_combos(hand, **kwargs):
    """
    Given a 6 card hand, iterate through every 4 card combination
    (15) and return a list of dicts for each hand combination
    containing:

    - the 4 cards
    - the value
    - the expected average value
    - the crib expected average value

    # Parameters

    hand:list(Card)
        - The list of cards to determine the best discard
        - Expecting 6 cards.

    # Parameters (kwargs)

    callback:func
        - A message callback function used to communicate strings back
          to the caller for writing to STDOUT (or logging or etc...)
        - DEFAULT - None

    # Return

    A generator yielding one dictionary of results at a time.

    - `hand` - This list of 4 cards for the hand.
    - `discard` - The list of 2 cards discarded to the crib.
    - `value` - The value of the hand.
    - `expected_average` - The expected average of the hand considering
      the potential cut card.
    - `expected_average_crib` - The expected average of the crib given
      the 2 discarded cards.

    """

    assert len(hand) == 6

    callback = kwargs.get("callback", None)

    candidates = discard_candidates(hand)

    # One pool for all the candidates, with no more workers than candidates. imap gives
    # the results in the order of the candidates, so the callback runs in this process
    # as each one finishes.
    workers = min(len(candidates), os.process_cpu_count() or 1)

    combos = []
    with Pool(processes=workers) as p:
        for i, values in enumerate(p.imap(evaluate_split, candidates), start=1):
            if callback:
                callback(
                    f"{i:>2} H = {display_hand(sorted(values['hand']), cool=True)} D = {display_hand(sorted(values['discard']), cool=True)}"
                )

            combos.append(values)

    return combos


def discard_candidates(hand):
    """Split six cards (hand) into each four to keep and the two to discard.

    Returns:
        A list of the 15 splits, each a tuple of the four cards kept and the two
        discarded, in the order of hand.
    """

    return [
        (list(keep), [c for c in hand if c not in keep])
        for keep in hand_combinations(hand, combination_length=4)
    ]


def evaluate_split(split):
    """Evaluate a split, as discard_candidates returns, with evaluate_discard.

    Pool.imap passes one argument, so this unpacks the split.
    """

    return evaluate_discard(*split)


def evaluate_discard(keep, discard):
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

    # subtract the expected crib average from the expected hand average of the pone
    values["delta_pone"] = values["expected_average"] - values["expected_average_crib"]

    # add the expected hand average and expected crib average for the dealer
    values["delta_dealer"] = (
        values["expected_average"] + values["expected_average_crib"]
    )

    return values
