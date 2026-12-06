"""Define the playing card, and score a cribbage hand by the rules of the game.

The rules: <https://en.wikipedia.org/wiki/Rules_of_cribbage>
"""

from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Literal, ReadOnly, TypedDict

from itertools import (
    chain,
    combinations,
    groupby,
    product,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence


# ---
# Types

# Literal types, not StrEnum, for speed. A StrEnum member made the scoring loop 14 to
# 28% slower. A Literal is a plain str at run time, and the checker still sees the
# allowed values.
type Rank = Literal["A", "2", "3", "4", "5", "6", "7", "8", "9", "T", "J", "Q", "K"]
type Suit = Literal["D", "H", "C", "S"]


# ---
# Constants

RANKS: tuple[Rank, ...] = (
    "A",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "T",
    "J",
    "Q",
    "K",
)

SUITS: tuple[Suit, ...] = ("D", "H", "C", "S")

# The sort values of the ranks and suits, for sorting cards
RANK_SORT: dict[Rank, int] = {
    "A": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "T": 10,
    "J": 11,
    "Q": 12,
    "K": 13,
}

SUIT_SORT: dict[Suit, int] = {
    "H": 0,
    "D": 100,
    "S": 200,
    "C": 300,
}

# The code of each rank in a rank_key is 5 to the power of its place in RANKS. A hand
# holds at most 4 cards of one rank, so each base-5 digit of a key counts one rank.
RANK_CODE: dict[Rank, int] = {rank: 5**i for i, rank in enumerate(RANKS)}

SUIT_SYMBOLS: dict[Suit, str] = {
    "C": "♣",
    "D": "♦",
    "H": "♥",
    "S": "♠",
}

CARD_SYMBOLS = {
    # Spades
    "AS": "🂡",  # "\U0001F0A1" - Ace of Spades
    "2S": "🂢",  # "\U0001F0A2" - Two of Spades
    "3S": "🂣",  # "\U0001F0A3" - Three of Spades
    "4S": "🂤",  # "\U0001F0A4" - Four of Spades
    "5S": "🂥",  # "\U0001F0A5" - Five of Spades
    "6S": "🂦",  # "\U0001F0A6" - Six of Spades
    "7S": "🂧",  # "\U0001F0A7" - Seven of Spades
    "8S": "🂨",  # "\U0001F0A8" - Eight of Spades
    "9S": "🂩",  # "\U0001F0A9" - Nine of Spades
    "TS": "🂪",  # "\U0001F0AA" - Ten of Spades
    "JS": "🂫",  # "\U0001F0AB" - Jack of Spades
    "QS": "🂭",  # "\U0001F0AD" - Queen of Spades
    "KS": "🂮",  # "\U0001F0AE" - King of Spades
    # Hearts
    "AH": "🂱",  # "\U0001F0B1" - Ace of Hearts
    "2H": "🂲",  # "\U0001F0B2" - Two of Hearts
    "3H": "🂳",  # "\U0001F0B3" - Three of Hearts
    "4H": "🂴",  # "\U0001F0B4" - Four of Hearts
    "5H": "🂵",  # "\U0001F0B5" - Five of Hearts
    "6H": "🂶",  # "\U0001F0B6" - Six of Hearts
    "7H": "🂷",  # "\U0001F0B7" - Seven of Hearts
    "8H": "🂸",  # "\U0001F0B8" - Eight of Hearts
    "9H": "🂹",  # "\U0001F0B9" - Nine of Hearts
    "TH": "🂺",  # "\U0001F0BA" - Ten of Hearts
    "JH": "🂻",  # "\U0001F0BB" - Jack of Hearts
    "QH": "🂽",  # "\U0001F0BD" - Queen of Hearts
    "KH": "🂾",  # "\U0001F0BE" - King of Hearts
    # Diamonds
    "AD": "🃁",  # "\U0001F0C1" - Ace of Diamonds
    "2D": "🃂",  # "\U0001F0C2" - Two of Diamonds
    "3D": "🃃",  # "\U0001F0C3" - Three of Diamonds
    "4D": "🃄",  # "\U0001F0C4" - Four of Diamonds
    "5D": "🃅",  # "\U0001F0C5" - Five of Diamonds
    "6D": "🃆",  # "\U0001F0C6" - Six of Diamonds
    "7D": "🃇",  # "\U0001F0C7" - Seven of Diamonds
    "8D": "🃈",  # "\U0001F0C8" - Eight of Diamonds
    "9D": "🃉",  # "\U0001F0C9" - Nine of Diamonds
    "TD": "🃊",  # "\U0001F0CA" - Ten of Diamonds
    "JD": "🃋",  # "\U0001F0CB" - Jack of Diamonds
    "QD": "🃍",  # "\U0001F0CD" - Queen of Diamonds
    "KD": "🃎",  # "\U0001F0CE" - King of Diamonds
    # Clubs
    "AC": "🃑",  # "\U0001F0D1" - Ace of Clubs
    "2C": "🃒",  # "\U0001F0D2" - Two of Clubs
    "3C": "🃓",  # "\U0001F0D3" - Three of Clubs
    "4C": "🃔",  # "\U0001F0D4" - Four of Clubs
    "5C": "🃕",  # "\U0001F0D5" - Five of Clubs
    "6C": "🃖",  # "\U0001F0D6" - Six of Clubs
    "7C": "🃗",  # "\U0001F0D7" - Seven of Clubs
    "8C": "🃘",  # "\U0001F0D8" - Eight of Clubs
    "9C": "🃙",  # "\U0001F0D9" - Nine of Clubs
    "TC": "🃚",  # "\U0001F0DA" - Ten of Clubs
    "JC": "🃛",  # "\U0001F0DB" - Jack of Clubs
    "QC": "🃝",  # "\U0001F0DD" - Queen of Clubs
    "KC": "🃞",  # "\U0001F0DE" - King of Clubs
}


# ---
# Classes


@dataclass(frozen=True)
class Card:
    """A playing card, as a rank and a suit.

    A card given in lower case holds its rank and suit in upper case.
    Card.parse("6D") reads a card from its text.

    Args:
        rank: The rank, one of RANKS.
        suit: The suit, one of SUITS.
    """

    rank: Rank
    suit: Suit

    def __post_init__(self) -> None:
        """Check the rank and the suit, and store them in upper case.

        A Literal type is not checked at run time, so this checks the values.

        Raises:
            ValueError: If the rank is not in RANKS, or the suit is not in SUITS.
        """

        # The class is frozen, so the upper case values go in by object.__setattr__.
        object.__setattr__(self, "rank", self.rank.upper())
        object.__setattr__(self, "suit", self.suit.upper())

        if self.rank not in RANKS:
            raise ValueError(f"INVALID Rank ({self.rank})! Must be one of: {RANKS}!")

        if self.suit not in SUITS:
            raise ValueError(f"INVALID Suit ({self.suit})! Must be one of: {SUITS}!")

    @classmethod
    def parse(cls, text: str) -> Card:
        """Read a card from its text, a rank and a suit, as 5H.

        Raises:
            ValueError: If the text is not two letters.
        """

        if len(text) != 2:
            raise ValueError(f"{text} is not two letters.")

        return cls(text[0], text[1])

    def cool_display(self, display_card: bool = False, *, basic: bool = False) -> str:
        """Form the text of the card with its suit as a symbol, as 2♥ for 2H.

        Args:
            display_card: Show the card as one playing card symbol, as 🂲 for 2H.
            basic: Show the card as letters, as 2H. This overrides display_card.
        """

        if basic:
            return str(self)

        if display_card:
            return CARD_SYMBOLS[self.rank + self.suit]

        else:
            return self.rank + SUIT_SYMBOLS[self.suit]

    def face_value(self) -> int:
        """Return the value of the card in a fifteen.

        A is 1. T, J, Q and K are 10. Each other rank is its number.
        """

        if self.rank == "A":
            return 1

        elif self.rank in ("T", "J", "Q", "K"):
            return 10

        else:
            return int(self.rank)

    def __lt__(self, other: Card) -> bool:
        """Is the card before other, by rank and then by suit?"""

        return (RANK_SORT[self.rank], SUIT_SORT[self.suit]) < (
            RANK_SORT[other.rank],
            SUIT_SORT[other.suit],
        )

    def __str__(self) -> str:
        """Form the text of the card, as 2H."""

        return self.rank + self.suit


class Combinations(TypedDict, closed=True):
    """The combinations of cards that score in a hand, by category.

    A plain dict at run time. Build it as a dict literal, not by a call of the class,
    which is slower.
    """

    fifteen: ReadOnly[list[tuple[Card, ...]]]
    pair: ReadOnly[list[tuple[Card, Card]]]
    run: ReadOnly[list[list[Card]]]
    nobs: ReadOnly[list[Card]]


class Points(TypedDict, closed=True):
    """The points of a hand in each category.

    A plain dict at run time. Build it as a dict literal, not by a call of the class,
    which is slower.
    """

    fifteen: ReadOnly[int]
    pair: ReadOnly[int]
    run: ReadOnly[int]
    flush: ReadOnly[int]
    nobs: ReadOnly[int]
    nibs: ReadOnly[int]


# ---
# Functions


def make_deck() -> list[Card]:
    """Build the 52 cards of a deck, by rank and then by suit."""

    return [Card(*p) for p in product(RANKS, SUITS)]


def display_hand(
    hand: Iterable[Card],
    cool: bool = False,
    super_cool: bool = False,
    *,
    as_string: bool = False,
) -> list[str] | str:
    """Form the text of each card in a hand (hand).

    Args:
        hand: The cards to show.
        cool: Show each suit as a symbol, as 2♥ for 2H.
        super_cool: Show each card as one playing card symbol, as 🂲 for 2H. It applies
            only with cool.
        as_string: Join the text of the cards into one string, with ", " between them.

    Returns:
        A list of the text of each card, or one string with as_string.
    """

    if cool:
        result = [card.cool_display(display_card=super_cool) for card in hand]

    else:
        result = [str(card) for card in hand]

    return ", ".join(result) if as_string else result


def hand_combinations(
    hand: Sequence[Card],
    combination_length: int | None = None,
) -> Iterator[tuple[Card, ...]]:
    """Form each combination of the cards in a hand (hand).

    Args:
        hand: The cards to combine.
        combination_length: The number of cards in each combination. None or 0 for
            each length from 0 to the number of cards, shortest first.

    Yields:
        One combination, as a tuple of cards in the order of hand.
    """

    if combination_length:
        for combo in combinations(hand, combination_length):
            yield combo

    else:
        for combo in chain.from_iterable(
            combinations(hand, r) for r in range(len(hand) + 1)
        ):
            yield combo


def find_fifteens(hand: Sequence[Card]) -> Iterator[tuple[Card, ...]]:
    """Find each combination of cards in a hand (hand) that adds to 15.

    Yields:
        One combination whose face values add to 15.
    """

    for combo in hand_combinations(hand):
        if sum([card.face_value() for card in combo]) == 15:
            yield combo


def find_pairs(hand: Sequence[Card]) -> Iterator[tuple[Card, Card]]:
    """Find each pair of cards of the same rank in a hand (hand).

    Three of a kind gives three pairs, and four of a kind gives six.

    Yields:
        One pair, as a tuple of two cards.
    """

    for left, right in hand_combinations(hand, combination_length=2):
        if left.rank == right.rank:
            yield left, right


def find_runs(hand: Sequence[Card]) -> list[list[Card]]:
    """Find the runs of three or more cards in a hand (hand).

    A run is a set of cards of consecutive ranks, as 9, T, J. A run inside a longer run
    does not count. A double run, as 2, 3, 3, 4, gives two runs.

    Returns:
        A list of the runs, each a list of cards sorted by rank.
    """

    # Search each combination of 3 or more cards. Keep only the longest runs.
    runs = []

    for combo in chain.from_iterable(
        combinations(hand, r) for r in range(3, len(hand) + 1)
    ):
        # Split the combo, sorted by rank, into runs of consecutive ranks. In a run, the
        # place of each card in the sorted combo less its rank is the same, so groupby
        # on that difference gives one group for each run.
        for _, g in groupby(
            enumerate(sorted(combo)),
            lambda x: x[0] - RANK_SORT[x[1].rank],
        ):
            values = list(g)

            # We need at least 3 cards to make a run
            if len(values) < 3:
                continue

            cards = [c[1] for c in values]
            candidate = set(cards)

            # Is this run a subset of an existing run
            if any(candidate.issubset(s) for s in runs):
                continue

            # Remove the runs already found that this run holds.
            held = [candidate.issuperset(s) for s in runs]
            if any(held):
                runs = [r for r, h in zip(runs, held, strict=True) if not h]

            # A candidate equal to a run already found is a subset of it, and was
            # skipped above.
            runs.append(candidate)

    # Sort each run by rank, so we can see the runs
    return [sorted(r) for r in runs]


def find_flushes(hand: list[Card], cut: Card | None) -> list[Card]:
    """Find the flush of a hand (hand) with a cut card (cut).

    All four cards of the hand must share a suit. Three cards of the hand and the cut do
    not make a flush. The suits decide the flush:

    - 2C 3C 4C 8C with the cut QS gives 2C 3C 4C 8C
    - 2C 3C 4C 8C with the cut TC gives 2C 3C 4C 8C TC
    - 2C 3S 4C 8C with the cut TC gives no cards

    Args:
        hand: The four cards of the hand.
        cut: The cut card, or None.

    Returns:
        A list of the four cards of the hand, the five with the cut, or no cards.
    """

    # A flush needs every card in the hand to share one suit.
    if len({c.suit for c in hand}) != 1:
        return []

    # The cut card makes it a flush of 5 when it matches.
    if cut and cut.suit == hand[0].suit:
        return hand + [cut]

    return list(hand)


def find_nobs(hand: list[Card], cut: Card | None) -> list[Card]:
    """Find the jack in the hand (hand) of the same suit as the cut card (cut).

    Returns:
        A list of the jack, or an empty list. A cut of None gives an empty list.
    """

    if not cut:
        return []

    return [c for c in hand if c.suit == cut.suit and c.rank == "J"]


def find_nibs(cut: Card | None) -> list[Card]:
    """Find a cut card (cut) that is a jack.

    Returns:
        A list of the cut card, or an empty list.
    """

    return [cut] if cut and cut.rank == "J" else []


def rank_key(cards: Iterable[Card]) -> int:
    """Encode the ranks of the cards (cards) as one integer, for score_ranks.

    Each rank adds its value in RANK_CODE, so each base-5 digit counts one rank. The
    order of the cards does not change the key.
    """

    return sum(RANK_CODE[c.rank] for c in cards)


@cache
def score_ranks(key: int) -> int:
    """Score the fifteens, pairs and runs of cards with the ranks in a key (key).

    These points depend on the ranks alone, not on the suits.

    Args:
        key: The ranks of the cards, as rank_key encodes them.
    """

    # Read each base-5 digit of the key as the count of one rank.
    ranks = [r for i, r in enumerate(RANKS) for _ in range(key // 5**i % 5)]

    # Stand-in cards. Each copy of a rank takes a different suit, so that no two cards
    # are equal.
    cards = [Card(rank, SUITS[ranks[:i].count(rank)]) for i, rank in enumerate(ranks)]

    fifteens = sum(1 for _ in find_fifteens(cards))
    pairs = sum(1 for _ in find_pairs(cards))
    runs = sum(len(r) for r in find_runs(cards))

    return 2 * fifteens + 2 * pairs + runs


def find_combinations(hand: list[Card], cut: Card | None) -> Combinations:
    """Find the combinations of cards that score in a hand (hand) with a cut (cut).

    The fifteens, pairs and runs use the hand and the cut together. The nobs follow
    find_nobs. flush_points and nibs_points score the flush and nibs, because their
    points depend on the rules of the hand, not only on the cards.

    Args:
        hand: The four cards of the hand.
        cut: The cut card, or None.
    """

    full_hand = hand + [cut] if cut else hand

    combinations: Combinations = {
        "fifteen": list(find_fifteens(full_hand)),
        "pair": list(find_pairs(full_hand)),
        "run": list(find_runs(full_hand)),
        "nobs": find_nobs(hand, cut),
    }

    return combinations


def score_hand(
    hand: list[Card],
    cut: Card | None,
    include_nibs: bool = False,
    five_card_flush: bool = False,
) -> int:
    """Score a hand (hand) with a cut card (cut).

    score_breakdown gives the same score by category.

    Args:
        hand: The four cards of the hand.
        cut: The cut card, or None to score the hand alone.
        include_nibs: Add 2 for a cut that is a jack. Only the dealer scores it.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.
    """

    return score_cuts(
        hand,
        [cut],
        include_nibs=include_nibs,
        five_card_flush=five_card_flush,
    )[0]


def score_cuts(
    hand: list[Card],
    cuts: Iterable[Card | None],
    *,
    include_nibs: bool,
    five_card_flush: bool,
) -> list[int]:
    """Score a hand (hand) with each cut card in cuts.

    Args:
        hand: The four cards of the hand.
        cuts: The cut cards. A cut of None scores the hand alone.
        include_nibs: Add 2 for a cut that is a jack. Only the dealer scores it.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.

    Returns:
        A list of the scores, one for each cut, in the order of cuts.
    """

    # Fifteens, pairs and runs depend only on the ranks, so score_ranks caches them.
    # The key of the hand is found once, and each cut adds its own code.
    hand_key = rank_key(hand)

    scores = []
    for cut in cuts:
        total = score_ranks(hand_key + RANK_CODE[cut.rank] if cut else hand_key)
        total += flush_points(hand, cut, five_card_flush=five_card_flush)
        total += len(find_nobs(hand, cut))
        total += nibs_points(cut, include_nibs=include_nibs)

        scores.append(total)

    return scores


def flush_points(hand: list[Card], cut: Card | None, *, five_card_flush: bool) -> int:
    """Count the flush points of a hand (hand) with a cut card (cut).

    Args:
        hand: The four cards of the hand.
        cut: The cut card, or None.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.
    """

    flush = len(find_flushes(hand, cut))

    # The crib scores a flush only when all 5 cards share a suit (4 crib cards and the
    # cut).
    if five_card_flush and flush != 5:
        return 0

    return flush


def nibs_points(cut: Card | None, *, include_nibs: bool) -> int:
    """Count the nibs points of a cut card (cut).

    A jack scores 2, for the dealer only.

    Args:
        cut: The cut card, or None.
        include_nibs: Score nibs. Only the dealer scores it.
    """

    if not include_nibs:
        return 0

    return 2 * len(find_nibs(cut))


def score_breakdown(
    hand: list[Card],
    cut: Card | None,
    *,
    include_nibs: bool,
    five_card_flush: bool,
) -> tuple[Combinations, Points]:
    """Score a hand (hand) with a cut card (cut), by category.

    Args:
        hand: The four cards of the hand.
        cut: The cut card.
        include_nibs: Score nibs. Only the dealer scores it.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.

    Returns:
        A tuple of the combinations, as find_combinations returns them, and the points
        of each category. The points add up to the score of the hand.
    """

    combinations = find_combinations(hand, cut)

    points: Points = {
        "fifteen": 2 * len(combinations["fifteen"]),
        "pair": 2 * len(combinations["pair"]),
        "run": sum(len(r) for r in combinations["run"]),
        "flush": flush_points(hand, cut, five_card_flush=five_card_flush),
        "nobs": len(combinations["nobs"]),
        "nibs": nibs_points(cut, include_nibs=include_nibs),
    }

    return combinations, points


def total(points: Points) -> int:
    """Add the points of all six categories (points)."""

    return sum(points.values())


# ---
# Constants - Derived

# The 52 cards in the order of make_deck, built once. A tuple, so no caller can change
# it.
DECK = tuple(make_deck())
