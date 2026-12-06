"""Define the playing card, and score a cribbage hand by the rules of the game.

The rules: <https://en.wikipedia.org/wiki/Rules_of_cribbage>
"""

from dataclasses import dataclass
from enum import StrEnum
from functools import cache
from typing import TYPE_CHECKING, Literal, ReadOnly, TypedDict, assert_never

from itertools import (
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

type Cards = list[Card]
type CardCombinations = list[tuple[Card, ...]]
type CardPairs = list[tuple[Card, Card]]
type Runs = list[Cards]
type Scores = list[int]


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

SUITS: tuple[Suit, ...] = ("H", "D", "S", "C")

RANK_SORT: dict[Rank, int] = {rank: i for i, rank in enumerate(RANKS)}

SUIT_SORT: dict[Suit, int] = {suit: i for i, suit in enumerate(SUITS)}

# Each rank's part of a cache key, a unique value that identifies the ranks of a hand
# for _score_ranks. The ranks of a hand add up to the cache key, in any order and any
# suits. The parts are powers of 5. A hand holds at most 4 cards of one rank, so no two
# sets of ranks give the same cache key.
RANK_CODE: dict[Rank, int] = {rank: 5**i for i, rank in enumerate(RANKS)}

SUIT_SYMBOLS: dict[Suit, str] = {
    "C": "♣",
    "D": "♦",
    "H": "♥",
    "S": "♠",
}

CARD_SYMBOLS: dict[tuple[Rank, Suit], str] = {
    # Spades
    ("A", "S"): "🂡",  # "\U0001F0A1" - Ace of Spades
    ("2", "S"): "🂢",  # "\U0001F0A2" - Two of Spades
    ("3", "S"): "🂣",  # "\U0001F0A3" - Three of Spades
    ("4", "S"): "🂤",  # "\U0001F0A4" - Four of Spades
    ("5", "S"): "🂥",  # "\U0001F0A5" - Five of Spades
    ("6", "S"): "🂦",  # "\U0001F0A6" - Six of Spades
    ("7", "S"): "🂧",  # "\U0001F0A7" - Seven of Spades
    ("8", "S"): "🂨",  # "\U0001F0A8" - Eight of Spades
    ("9", "S"): "🂩",  # "\U0001F0A9" - Nine of Spades
    ("T", "S"): "🂪",  # "\U0001F0AA" - Ten of Spades
    ("J", "S"): "🂫",  # "\U0001F0AB" - Jack of Spades
    ("Q", "S"): "🂭",  # "\U0001F0AD" - Queen of Spades
    ("K", "S"): "🂮",  # "\U0001F0AE" - King of Spades
    # Hearts
    ("A", "H"): "🂱",  # "\U0001F0B1" - Ace of Hearts
    ("2", "H"): "🂲",  # "\U0001F0B2" - Two of Hearts
    ("3", "H"): "🂳",  # "\U0001F0B3" - Three of Hearts
    ("4", "H"): "🂴",  # "\U0001F0B4" - Four of Hearts
    ("5", "H"): "🂵",  # "\U0001F0B5" - Five of Hearts
    ("6", "H"): "🂶",  # "\U0001F0B6" - Six of Hearts
    ("7", "H"): "🂷",  # "\U0001F0B7" - Seven of Hearts
    ("8", "H"): "🂸",  # "\U0001F0B8" - Eight of Hearts
    ("9", "H"): "🂹",  # "\U0001F0B9" - Nine of Hearts
    ("T", "H"): "🂺",  # "\U0001F0BA" - Ten of Hearts
    ("J", "H"): "🂻",  # "\U0001F0BB" - Jack of Hearts
    ("Q", "H"): "🂽",  # "\U0001F0BD" - Queen of Hearts
    ("K", "H"): "🂾",  # "\U0001F0BE" - King of Hearts
    # Diamonds
    ("A", "D"): "🃁",  # "\U0001F0C1" - Ace of Diamonds
    ("2", "D"): "🃂",  # "\U0001F0C2" - Two of Diamonds
    ("3", "D"): "🃃",  # "\U0001F0C3" - Three of Diamonds
    ("4", "D"): "🃄",  # "\U0001F0C4" - Four of Diamonds
    ("5", "D"): "🃅",  # "\U0001F0C5" - Five of Diamonds
    ("6", "D"): "🃆",  # "\U0001F0C6" - Six of Diamonds
    ("7", "D"): "🃇",  # "\U0001F0C7" - Seven of Diamonds
    ("8", "D"): "🃈",  # "\U0001F0C8" - Eight of Diamonds
    ("9", "D"): "🃉",  # "\U0001F0C9" - Nine of Diamonds
    ("T", "D"): "🃊",  # "\U0001F0CA" - Ten of Diamonds
    ("J", "D"): "🃋",  # "\U0001F0CB" - Jack of Diamonds
    ("Q", "D"): "🃍",  # "\U0001F0CD" - Queen of Diamonds
    ("K", "D"): "🃎",  # "\U0001F0CE" - King of Diamonds
    # Clubs
    ("A", "C"): "🃑",  # "\U0001F0D1" - Ace of Clubs
    ("2", "C"): "🃒",  # "\U0001F0D2" - Two of Clubs
    ("3", "C"): "🃓",  # "\U0001F0D3" - Three of Clubs
    ("4", "C"): "🃔",  # "\U0001F0D4" - Four of Clubs
    ("5", "C"): "🃕",  # "\U0001F0D5" - Five of Clubs
    ("6", "C"): "🃖",  # "\U0001F0D6" - Six of Clubs
    ("7", "C"): "🃗",  # "\U0001F0D7" - Seven of Clubs
    ("8", "C"): "🃘",  # "\U0001F0D8" - Eight of Clubs
    ("9", "C"): "🃙",  # "\U0001F0D9" - Nine of Clubs
    ("T", "C"): "🃚",  # "\U0001F0DA" - Ten of Clubs
    ("J", "C"): "🃛",  # "\U0001F0DB" - Jack of Clubs
    ("Q", "C"): "🃝",  # "\U0001F0DD" - Queen of Clubs
    ("K", "C"): "🃞",  # "\U0001F0DE" - King of Clubs
}


# ---
# Classes


class Style(StrEnum):
    """The text of a card: letters, as 2H, symbols, as 2♥, or cards, as 🂲."""

    LETTERS = "letters"
    SYMBOLS = "symbols"
    CARDS = "cards"


@dataclass(frozen=True)
class Card:
    """A playing card, as a rank and a suit.

    Card("5", "H") is the five of hearts. Card.parse("5h") reads the same card from its
    text. Cards sort by rank, and then in the order of SUITS, as AH AD AS AC 2H.

    Args:
        rank: The rank, one of RANKS.
        suit: The suit, one of SUITS.
    """

    rank: Rank
    suit: Suit

    def __post_init__(self) -> None:
        """Check the rank and the suit.

        A Literal type is not checked at run time, so this checks the values.

        Raises:
            ValueError: If the rank or the suit is not valid.
        """

        if self.rank not in RANKS:
            raise ValueError(f"{self.rank} is not a rank in RANKS.")

        if self.suit not in SUITS:
            raise ValueError(f"{self.suit} is not a suit in SUITS.")

    @classmethod
    def parse(cls, text: str) -> Card:
        """Read a card from its text.

        The text is a rank and a suit (5H or 5h).

        Raises:
            ValueError: If the text is not a card.
        """

        if len(text) != 2:
            raise ValueError(f"{text} is not two letters.")

        rank, suit = text.upper()

        # These checks also tell the type checker that rank is a Rank and suit a Suit.
        if rank not in RANKS:
            raise ValueError(f"{text} has no rank in RANKS.")

        if suit not in SUITS:
            raise ValueError(f"{text} has no suit in SUITS.")

        return cls(rank, suit)

    def display(self, style: Style) -> str:
        """Form the text of the card in a style.

        The style decides the text:

        - Style.LETTERS, as 2H
        - Style.SYMBOLS, as 2♥
        - Style.CARDS, as the playing card symbol 🂲
        """

        match style:
            case Style.LETTERS:
                return self.rank + self.suit

            case Style.SYMBOLS:
                return self.rank + SUIT_SYMBOLS[self.suit]

            case Style.CARDS:
                return CARD_SYMBOLS[self.rank, self.suit]

            case _:
                assert_never(style)

    def __str__(self) -> str:
        """Form the text of the card, as 2H."""

        return self.display(Style.LETTERS)

    def face_value(self) -> int:
        """Return the face value of the card.

        The rank decides the value:

        - A gives 1
        - 2 to 9 give their number
        - T, J, Q and K give 10
        """

        if self.rank == "A":
            return 1

        if self.rank in ("T", "J", "Q", "K"):
            return 10

        return int(self.rank)

    def __lt__(self, other: Card) -> bool:
        """Is the card before other, by rank and then by suit?"""

        left = (RANK_SORT[self.rank], SUIT_SORT[self.suit])
        right = (RANK_SORT[other.rank], SUIT_SORT[other.suit])

        return left < right


class Combinations(TypedDict, closed=True):
    """The scoring combinations of a hand divided into the cribbage categories.

    A companion return type for _find_combinations. For the hand 5H 5D JC 6S with the
    cut 4C, one instance holds:

    - fifteen: 5H JC, 5D JC, 5H 6S 4C and 5D 6S 4C
    - pair: 5H 5D
    - run: 4C 5H 6S and 4C 5D 6S
    - nobs: JC

    Args:
        fifteen: Each combination of cards that adds to 15.
        pair: Each pair of cards of one rank.
        run: Each run of three or more cards.
        nobs: The jack in the hand of the suit of the cut, if the hand holds it.

    Note:
        A TypedDict, not a dataclass, for speed. A dataclass took 2.1 times as long to
        build. Build each instance as a dict literal.
    """

    fifteen: ReadOnly[CardCombinations]
    pair: ReadOnly[CardPairs]
    run: ReadOnly[Runs]
    nobs: ReadOnly[Cards]


class Points(TypedDict, closed=True):
    """The points of a hand divided into the cribbage categories.

    A companion return type for score_breakdown. For the hand 5H 5D JC 6S with the cut
    4C, one instance holds:

    - fifteen: 8, for four fifteens
    - pair: 2, for one pair
    - run: 6, for two runs of 3
    - flush: 0
    - nobs: 1, for JC
    - nibs: 0

    total adds them to 17, the score of the hand.

    Args:
        fifteen: 2 for each fifteen.
        pair: 2 for each pair.
        run: 1 for each card of each run.
        flush: 4 for a hand of one suit, 5 with a cut of that suit too. A crib scores
            only the 5.
        nobs: 1 for a jack in the hand of the suit of the cut.
        nibs: 2 for a cut that is a jack, for the dealer only.

    Note:
        A TypedDict, not a dataclass, for speed. A dataclass took 2.1 times as long to
        build. Build each instance as a dict literal.
    """

    fifteen: ReadOnly[int]
    pair: ReadOnly[int]
    run: ReadOnly[int]
    flush: ReadOnly[int]
    nobs: ReadOnly[int]
    nibs: ReadOnly[int]


# ---
# Functions


def display_hand(hand: Iterable[Card], style: Style) -> str:
    """Form the text of a hand in a style.

    For Style.LETTERS, the hand 2H 3C 4S gives "2H, 3C, 4S".
    """

    return ", ".join(card.display(style) for card in hand)


def hand_combinations(
    hand: Sequence[Card],
    combination_length: int | None = None,
) -> Iterator[tuple[Card, ...]]:
    """Form each combination of the cards in a hand.

    For 5H 5D JC, the combinations of 2 cards are 5H 5D, 5H JC and 5D JC.

    Args:
        hand: The cards to combine.
        combination_length: The number of cards in each combination. None or 0 for
            each length from 0 to the number of cards, shortest first.

    Yields:
        One combination, as a tuple of cards in the order of hand.
    """

    lengths = [combination_length] if combination_length else range(len(hand) + 1)

    for length in lengths:
        yield from combinations(hand, length)


def _find_fifteens(hand: Sequence[Card]) -> CardCombinations:
    """Find each combination of cards in a hand that adds to 15.

    For 4H 5D 6S JD, the fifteens are 5D JD and 4H 5D 6S.
    """

    return [
        combo
        for combo in hand_combinations(hand)
        if sum(card.face_value() for card in combo) == 15
    ]


def _find_pairs(hand: Sequence[Card]) -> CardPairs:
    """Find each pair of cards of the same rank in a hand.

    Three of a kind gives three pairs. Four of a kind gives six.
    """

    return [
        (left, right)
        for left, right in hand_combinations(hand, combination_length=2)
        if left.rank == right.rank
    ]


def _find_runs(hand: Sequence[Card]) -> Runs:
    """Find the runs of three or more cards in a hand.

    A run takes one card of each rank in a stretch of 3 or more consecutive ranks. A run
    inside a longer run does not count. A repeated rank gives more runs:

    - 2C 3D 4H 5C TS gives one run, 2C 3D 4H 5C
    - 2C 3D 3H 4C TS gives two runs, 2C 3D 4C and 2C 3H 4C
    - 2H 2D 3H 3S 4S gives four runs

    Returns:
        A list of the runs, each with its cards in rank order.
    """

    # Group the cards by rank.
    by_rank: dict[int, Cards] = {}
    for card in hand:
        by_rank.setdefault(RANK_SORT[card.rank], []).append(card)

    # Find each stretch of 3 or more consecutive ranks. In a stretch, each rank less its
    # place in the sorted ranks is the same.
    stretches = []
    for _, group in groupby(enumerate(sorted(by_rank)), lambda x: x[1] - x[0]):
        ranks = [rank for _, rank in group]
        if len(ranks) >= 3:
            stretches.append(ranks)

    # Each run takes one card of each rank in a stretch.
    return [
        list(run)
        for ranks in stretches
        for run in product(*(by_rank[rank] for rank in ranks))
    ]


def _rank_key(cards: Iterable[Card]) -> int:
    """Encode the ranks of the cards as a cache key for _score_ranks.

    Each rank adds its part in RANK_CODE, so each base-5 digit counts one rank. The
    order of the cards does not change the cache key. For 5H 5D JC, the cache key is
    2 * 5**4 + 5**10 = 9766875.
    """

    return sum(RANK_CODE[c.rank] for c in cards)


def _fifteen_points(fifteens: CardCombinations) -> int:
    """Count the points of the fifteens: 2 for each."""

    return 2 * len(fifteens)


def _pair_points(pairs: CardPairs) -> int:
    """Count the points of the pairs: 2 for each."""

    return 2 * len(pairs)


def _run_points(runs: Runs) -> int:
    """Count the points of the runs: 1 for each card of each run."""

    return sum(len(run) for run in runs)


@cache
def _score_ranks(key: int) -> int:
    """Score the fifteens, pairs and runs of the ranks in a cache key.

    These points depend on the ranks alone, not on the suits. For the cache key of 4, 5,
    5, 6 and J, the four fifteens give 8, the pair gives 2 and the two runs give 6, for
    16.

    Args:
        key: The cache key of the ranks, from _rank_key.
    """

    # Stand-in cards. Each base-5 digit of the cache key counts the cards of one rank.
    # Each copy of a rank takes another suit, so that no two cards are equal.
    cards = [
        Card(rank, SUITS[copy])
        for place, rank in enumerate(RANKS)
        for copy in range(key // 5**place % 5)
    ]

    fifteens = _find_fifteens(cards)
    pairs = _find_pairs(cards)
    runs = _find_runs(cards)

    return _fifteen_points(fifteens) + _pair_points(pairs) + _run_points(runs)


def _find_flush(hand: Cards, cut: Card | None) -> Cards:
    """Find the flush of a hand with a cut card.

    All four cards of the hand must share a suit. A cut of that suit adds a fifth card.
    Three cards of the hand and the cut do not make a flush. The suits decide the flush:

    - 2C 3C 4C 8C with the cut QS gives 2C 3C 4C 8C
    - 2C 3C 4C 8C with the cut TC gives 2C 3C 4C 8C TC
    - 2C 3S 4C 8C with the cut TC gives no cards

    Args:
        hand: The four cards of the hand.
        cut: The cut card. None for no cut.
    """

    suits = {card.suit for card in hand}

    # Is every card of the hand of one suit?
    if len(suits) != 1:
        return []

    flush = list(hand)
    if cut and cut.suit in suits:
        flush.append(cut)

    return flush


def _flush_points(hand: Cards, cut: Card | None, *, five_card_flush: bool) -> int:
    """Count the flush points of a hand with a cut card.

    Args:
        hand: The four cards of the hand.
        cut: The cut card, or None.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.
    """

    flush = len(_find_flush(hand, cut))

    # The crib scores a flush only when the 4 crib cards and the cut share a suit.
    if five_card_flush and flush != 5:
        return 0

    return flush


def _find_nobs(hand: Cards, cut: Card | None) -> Cards:
    """Find the jack in the hand of the same suit as the cut card.

    Returns:
        A list of the jack, or an empty list. A cut of None gives an empty list.
    """

    if not cut:
        return []

    return [c for c in hand if c.suit == cut.suit and c.rank == "J"]


def _nobs_points(hand: Cards, cut: Card | None) -> int:
    """Count the nobs points of a hand with a cut card: 1 for a jack of its suit."""

    return len(_find_nobs(hand, cut))


def _find_nibs(cut: Card | None) -> Cards:
    """Find a cut card that is a jack.

    Returns:
        A list of the cut card, or an empty list.
    """

    return [cut] if cut and cut.rank == "J" else []


def _nibs_points(cut: Card | None, *, include_nibs: bool) -> int:
    """Count the nibs points of a cut card.

    A jack scores 2, for the dealer only.

    Args:
        cut: The cut card, or None.
        include_nibs: Score nibs. Only the dealer scores it.
    """

    if not include_nibs:
        return 0

    return 2 * len(_find_nibs(cut))


def _rank_points(hand_key: int, cut: Card | None, *, include_nibs: bool) -> int:
    """Count the points a cut adds by its rank: fifteens, pairs, runs and nibs.

    Args:
        hand_key: The cache key of the hand, from _rank_key.
        cut: The cut card. None for no cut.
        include_nibs: Add 2 for a cut that is a jack. Only the dealer scores it.
    """

    key = hand_key + RANK_CODE[cut.rank] if cut else hand_key

    return _score_ranks(key) + _nibs_points(cut, include_nibs=include_nibs)


def _suit_points(hand: Cards, cut: Card | None, *, five_card_flush: bool) -> int:
    """Count the points a cut adds by its suit: flush and nobs.

    Args:
        hand: The four cards of the hand.
        cut: The cut card. None for no cut.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.
    """

    flush = _flush_points(hand, cut, five_card_flush=five_card_flush)

    return flush + _nobs_points(hand, cut)


def score_cuts(
    hand: Cards,
    cuts: Iterable[Card],
    *,
    include_nibs: bool,
    five_card_flush: bool,
) -> Scores:
    """Score a hand with each cut card in cuts.

    A cut adds points in two parts:

    - by its rank, for fifteens, pairs, runs and nibs
    - by its suit, for flush and nobs

    So each rank and each suit of the cuts is scored once. The score with a cut is its
    rank part plus its suit part. For the hand 5H 5D JC KS:

    - 5S gives 20 for its rank and 0 for its suit, so 20
    - 2C gives 10 for its rank and 1 for its suit, nobs for JC, so 11

    Args:
        hand: The four cards of the hand.
        cuts: The cut cards.
        include_nibs: Add 2 for a cut that is a jack. Only the dealer scores it.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.

    Returns:
        A list of the scores, one for each cut, in the order of cuts.
    """

    cuts = list(cuts)
    hand_key = _rank_key(hand)

    # One cut of each rank, and one of each suit.
    by_rank = {cut.rank: cut for cut in cuts}
    by_suit = {cut.suit: cut for cut in cuts}

    rank_points = {
        rank: _rank_points(hand_key, cut, include_nibs=include_nibs)
        for rank, cut in by_rank.items()
    }
    suit_points = {
        suit: _suit_points(hand, cut, five_card_flush=five_card_flush)
        for suit, cut in by_suit.items()
    }

    return [rank_points[cut.rank] + suit_points[cut.suit] for cut in cuts]


def score_hand(
    hand: Cards,
    cut: Card | None,
    *,
    include_nibs: bool = False,
    five_card_flush: bool = False,
) -> int:
    """Score a hand with a cut card.

    Two hand counts:

    - 4H 5D 5C 6S with the cut JD scores 16
    - 5H 5D JC KS with no cut scores 10

    score_breakdown gives the same score by category.

    Args:
        hand: The four cards of the hand.
        cut: The cut card. None for no cut, to score the hand alone.
        include_nibs: Add 2 for a cut that is a jack. Only the dealer scores it.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.
    """

    ranks = _rank_points(_rank_key(hand), cut, include_nibs=include_nibs)
    suits = _suit_points(hand, cut, five_card_flush=five_card_flush)

    return ranks + suits


def _find_combinations(hand: Cards, cut: Card | None) -> Combinations:
    """Find the scoring combinations of a hand with a cut card.

    Flush and nibs are not here. Their points depend on a rule of the hand, not only on
    the cards.

    Args:
        hand: The four cards of the hand.
        cut: The cut card. None for no cut.
    """

    # Fifteens, pairs and runs use the cut as a fifth card.
    full_hand = hand + [cut] if cut else hand

    return {
        "fifteen": _find_fifteens(full_hand),
        "pair": _find_pairs(full_hand),
        "run": _find_runs(full_hand),
        "nobs": _find_nobs(hand, cut),
    }


def score_breakdown(
    hand: Cards,
    cut: Card | None,
    *,
    include_nibs: bool,
    five_card_flush: bool,
) -> tuple[Combinations, Points]:
    """Score a hand with a cut card, by category.

    The points add up to the score from score_hand.

    Args:
        hand: The four cards of the hand.
        cut: The cut card. None for no cut.
        include_nibs: Add 2 for a cut that is a jack. Only the dealer scores it.
        five_card_flush: Score a flush only when all five cards share a suit, as for a
            crib.

    Returns:
        The combinations that score, and the points of each category.
    """

    combinations = _find_combinations(hand, cut)

    points: Points = {
        "fifteen": _fifteen_points(combinations["fifteen"]),
        "pair": _pair_points(combinations["pair"]),
        "run": _run_points(combinations["run"]),
        "flush": _flush_points(hand, cut, five_card_flush=five_card_flush),
        "nobs": _nobs_points(hand, cut),
        "nibs": _nibs_points(cut, include_nibs=include_nibs),
    }

    return combinations, points


def total(points: Points) -> int:
    """Add the points of all six categories (points)."""

    return sum(points.values())


def _make_deck() -> Cards:
    """Build the 52 cards of a deck.

    The cards run by rank, and then in the order of SUITS: AH AD AS AC 2H ... KS KC.
    """

    return [Card(*p) for p in product(RANKS, SUITS)]


# ---
# Constants - Derived

# The 52 cards in the order of _make_deck, built once. A tuple, so no caller can change
# it.
DECK = tuple(_make_deck())
