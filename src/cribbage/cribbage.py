"""Score cribbage hands and choose discards from the command line."""

import click

from datetime import datetime
from itertools import chain
from operator import itemgetter
from typing import TYPE_CHECKING

from .analytics import (
    cut_scores,
    evaluate_discards,
    expected_average,
)

from .cards import (
    Card,
    Style,
    display_hand,
    score_breakdown,
    score_hand,
    total,
)

if TYPE_CHECKING:
    from .analytics import DeltaKey, DiscardOption
    from .cards import Cards, Combinations, Points
    from collections.abc import Iterable


# ---
# Types

type CardGroups = list[Cards]
type DiscardOptions = list[DiscardOption]


# ---
# Functions


@click.group()
@click.version_option()
def main() -> None:
    """Score cribbage hands and choose the cards to discard.

    Give each card as its rank and its suit, as 5H for the five of hearts. Lower case
    also works, as 5h.

    \b
    Ranks: A, 2 to 9, T for ten, J, Q, K
    Suits: D, H, C, S

    \b
    Examples:
    $ cribbage score 4H 5D 5C 6S JD
    $ cribbage average 4H 5D 5C 6S
    $ cribbage discard 3H 4D 5D 5S JS 2C
    """

    pass


@main.command("score")
@click.option(
    "--crib",
    is_flag=True,
    help="Score the hand as a crib. A flush counts only with all five cards.",
)
@click.option(
    "--dealer",
    is_flag=True,
    help="Score the hand as the dealer's hand. A cut jack adds 2 for nibs.",
)
@click.option(
    "--basic",
    is_flag=True,
    help="Show the suits as letters, not as symbols.",
)
@click.argument(
    "hand",
    nargs=4,
    type=str,
)
@click.argument(
    "cut",
    nargs=1,
    type=str,
)
@click.pass_context
def score(
    ctx: click.Context,
    crib: bool,
    dealer: bool,
    basic: bool,
    hand: tuple[str, ...],
    cut: str,
) -> None:
    """Score a hand of four cards (HAND) with a cut card (CUT).

    With no option, the hand scores as the pone's hand. This is the output of
    `cribbage score --basic 4H 5D 5C 6S JD`:

    \b
    Hand = 4H, 5D, 5C, 6S
    Cut  = JD
    ------------------
    4 Fifteens for 8
    1 Pairs for    2
    2 Runs for     6
    Flush for      0
    Nobs for       0
    Nibs for       0
    ------------------
    Total:         16

    Fifteens:

    \b
    1 - 5D, JD
    2 - 5C, JD
    3 - 4H, 5D, 6S
    4 - 4H, 5C, 6S

    Pairs:

    \b
    1, 5D, 5C

    Runs:

    \b
    1 - 4H, 5D, 6S
    2 - 4H, 5C, 6S

    \b
    Examples:
    $ cribbage score 4H 5D 5C 6S JD
    $ cribbage score --basic 4H 5D 5C 6S JD
    $ cribbage score --crib 2C 4C 8C QC TC
    $ cribbage score --dealer JH 5D 5C 2H JS
    """

    cards, [cut_card] = check_cards(ctx, hand, [cut])
    cards = sorted(cards)

    combinations, points = score_breakdown(
        cards,
        cut_card,
        include_nibs=dealer,
        five_card_flush=crib,
    )

    lines = format_breakdown(
        cards,
        cut_card,
        combinations,
        points,
        style=Style.LETTERS if basic else Style.SYMBOLS,
    )

    click.echo()
    click.echo("\n".join(lines))


@main.command("average")
@click.argument(
    "hand",
    nargs=4,
    type=str,
)
@click.argument(
    "discard",
    nargs=-1,
    type=str,
)
@click.option(
    "--verbose",
    is_flag=True,
    help="Show the score of the hand with each cut card.",
)
@click.pass_context
def average(
    ctx: click.Context,
    hand: tuple[str, ...],
    discard: tuple[str, ...],
    verbose: bool,
) -> None:
    """Find the expected average score of a hand of four cards (HAND).

    DISCARD is any number of cards known to be out of the deck, as the two cards that
    go to the crib. Each card not in HAND or DISCARD is a possible cut card. The
    expected average is the mean score of the hand over these cuts. Nibs does not
    count, because it scores at the cut, not in the hand.

    The hand value is the score of HAND with no cut. This is the output of
    `cribbage average 3H 4D 5D 5S JS 2C`:

    \b
    Hand    = 3♥, 4♦, 5♦, 5♠
    Discard = J♠, 2♣

    \b
    Hand Value       = 8
    Expected Average = 12.478

    \b
    Examples:
    $ cribbage average 4H 5D 5C 6S
    $ cribbage average 3H 4D 5D 5S JS 2C
    $ cribbage average --verbose 4H 5D 5C 6S
    """

    cards, thrown = check_cards(ctx, hand, discard)

    # Show the cards.
    click.echo()
    click.echo(f"Hand    = {display_hand(cards, Style.SYMBOLS)}")
    if thrown:
        click.echo(f"Discard = {display_hand(thrown, Style.SYMBOLS)}")

    # Show the score with each cut, in the order of the deck.
    if verbose:
        by_cut = sorted(cut_scores(cards, thrown), key=itemgetter("cut"))
        for i, row in enumerate(by_cut, start=1):
            click.echo(format_cut_row(i, cards, row["cut"], row["score"]))

    hand_value = score_hand(cards, None)
    hand_average = expected_average(cards, thrown)

    click.echo()
    click.echo(f"Hand Value       = {hand_value}")
    click.echo(f"Expected Average = {hand_average:.3f}")
    click.echo()


@main.command("discard")
@click.argument(
    "hand",
    nargs=6,
    type=str,
)
@click.option(
    "--verbose",
    is_flag=True,
    help="Show each discard as its averages finish.",
)
@click.pass_context
def discard(ctx: click.Context, hand: tuple[str, ...], verbose: bool) -> None:
    """Rank the 15 ways to keep four of six cards (HAND).

    For each way, the command finds the expected average of the hand (EA) and of the
    crib (CEA). Each card not in HAND is a possible cut card. Each pair of the other
    cards can complete the crib.

    The crib scores for the dealer. So the pone wants the largest EA - CEA, and the
    dealer wants the largest EA + CEA. The command lists the 15 ways twice, best first.
    The first list is for the pone, and the second list is for the dealer.

    Each row shows the cards kept, their score with no cut, the cards discarded, EA,
    CEA and the difference or sum (Δ), as in this row for the pone:

    \b
     1 3♥, 4♦, 5♦, 5♠ (8); 2♣, J♠, EA = 12.478, CEA =  3.898, Δ =  8.580

    \b
    Examples:
    $ cribbage discard 3H 4D 5D 5S JS 2C
    $ cribbage discard --verbose KH 7D 9D AD 8C JD
    """

    [cards] = check_cards(ctx, hand)

    start = datetime.now().astimezone()

    # Show each way as it finishes.
    click.echo()
    click.echo("Processing....")
    results = []
    for i, result in enumerate(evaluate_discards(cards), start=1):
        if verbose:
            click.echo(format_progress_row(i, result))

        results.append(result)

    click.echo()

    # The pone subtracts the crib average, and the dealer adds it.
    display_discard_results(results, "Processing Pone Hands....", "delta_pone")
    click.echo()
    display_discard_results(results, "Processing Dealer Hands....", "delta_dealer")

    end = datetime.now().astimezone()

    click.echo()
    click.echo(f"Started  - {start}")
    click.echo(f"Finished - {end}")
    click.echo(f"Elapsed:   {end - start}")
    click.echo()


def check_cards(ctx: click.Context, *groups: Iterable[str]) -> CardGroups:
    """Read each group of texts as cards.

    A group is the texts of one kind of card, as the hand or the cut. A card may appear
    only once over all the groups. On a bad card or a repeat, the command reports the
    problem and exits.

    Returns:
        The cards of each group, in the order of groups.
    """

    try:
        card_groups = [read_cards(group) for group in groups]

    except ValueError as error:
        click.echo(str(error), err=True)
        ctx.exit(0)

    # Is each card given once?
    repeats = find_repeats(chain.from_iterable(card_groups))
    if repeats:
        shown = display_hand(repeats, Style.LETTERS)
        verb = "appears" if len(repeats) == 1 else "appear"
        click.echo(f"{shown} {verb} more than once. Give each card once.", err=True)
        ctx.exit(0)

    return card_groups


def read_cards(texts: Iterable[str]) -> Cards:
    """Read each text as a card.

    The error for a bad text is for the user. It names the text and shows the form of
    a card, as 5H.

    Raises:
        ValueError: If a text is not a card.
    """

    cards = []
    for text in texts:
        try:
            cards.append(Card.parse(text))

        except ValueError:
            raise ValueError(
                f"{text} is not a card. A card is a rank (A, 2 to 9, T, J, Q or K) and "
                "a suit (D, H, C or S), as 5H."
            ) from None

    return cards


def find_repeats(cards: Iterable[Card]) -> Cards:
    """Find each card that appears more than once.

    Each repeat is listed once, in the order of its second appearance. For
    5H 6S 6S 5H 5H, the repeats are 6S 5H.
    """

    seen = set()
    repeats = []
    for card in cards:
        if card in seen and card not in repeats:
            repeats.append(card)

        seen.add(card)

    return repeats


def format_breakdown(
    hand: Cards,
    cut: Card,
    combinations: Combinations,
    points: Points,
    style: Style,
) -> list[str]:
    """Form the lines of the score breakdown of a hand.

    The lines are the output of the score command, as its help shows. Below the totals,
    each fifteen, pair and run lists its cards. A category with none has no list.

    Args:
        hand: The four cards of the hand.
        cut: The cut card.
        combinations: The combinations that score, from score_breakdown.
        points: The points of each category, from score_breakdown.
        style: The style of the card text.
    """

    def show(cards: Iterable[Card]) -> str:
        return display_hand(cards, style)

    lines = [
        f"Hand = {show(hand)}",
        f"Cut  = {cut.display(style)}",
        "------------------",
        f"{len(combinations['fifteen'])} Fifteens for {points['fifteen']}",
        f"{len(combinations['pair'])} Pairs for    {points['pair']}",
        f"{len(combinations['run'])} Runs for     {points['run']}",
        f"Flush for      {points['flush']}",
        f"Nobs for       {points['nobs']}",
        f"Nibs for       {points['nibs']}",
        "------------------",
        f"Total:         {total(points)}",
    ]

    # List the cards of each fifteen, pair and run.
    for key, title, separator in (
        ("fifteen", "Fifteens:", " -"),
        ("pair", "Pairs:", ","),
        ("run", "Runs:", " -"),
    ):
        if combinations[key]:
            lines.extend(["", title, ""])
            lines.extend(
                f"{i}{separator} {show(c)}"
                for i, c in enumerate(combinations[key], start=1)
            )

    lines.append("")

    return lines


def display_discard_results(
    results: DiscardOptions,
    heading: str,
    delta_key: DeltaKey,
) -> None:
    """Show the ranked results under a heading.

    The rows rank by the delta of delta_key, largest first. Each row shows that delta
    as Δ.

    Args:
        results: The results of evaluate_discards, in any order.
        heading: The text above the rows.
        delta_key: The key of the delta to rank by and to show.
    """

    click.echo(heading)

    ranked = sorted(results, key=itemgetter(delta_key), reverse=True)
    for i, result in enumerate(ranked, start=1):
        click.echo(format_discard_row(i, result, delta_key))


def format_discard_row(i: int, result: DiscardOption, delta_key: DeltaKey) -> str:
    """Form the row of one discard option.

    The row shows the cards kept, their score with no cut, the cards discarded, EA, CEA
    and the delta as Δ. The help of the discard command shows a sample row.

    Args:
        i: The number of the row.
        result: One result of evaluate_discards.
        delta_key: The key of the delta to show as Δ.
    """

    kept = display_hand(sorted(result["keep"]), Style.SYMBOLS)
    thrown = display_hand(sorted(result["discard"]), Style.SYMBOLS)

    return ", ".join(
        [
            f"{i:>2} {kept} ({result['value']}); {thrown}",
            f"EA = {result['expected_average']:>6.3f}",
            f"CEA = {result['expected_average_crib']:>6.3f}",
            f"Δ = {result[delta_key]:>6.3f}",
        ]
    )


def format_cut_row(i: int, hand: Cards, cut: Card, cut_score: int) -> str:
    """Form the row of one cut card.

    The row shows the cards of the hand in sort order, then the cut and the score. The
    average command shows these rows with --verbose, as 1: 3♥, 4♦, 5♦, 5♠, A♥ = 10.

    Args:
        i: The number of the row.
        hand: The four cards of the hand.
        cut: The cut card.
        cut_score: The score of the hand with the cut.
    """

    cards = display_hand(sorted(hand) + [cut], Style.SYMBOLS)

    return f"{i:>2}: {cards} = {cut_score:>2}"


def format_progress_row(i: int, result: DiscardOption) -> str:
    """Form the row of one discard option as it finishes.

    The row shows the cards kept, as H, and the cards discarded, as D. The discard
    command shows these rows with --verbose, as 1 H = 3♥, 4♦, 5♦, 5♠ D = 2♣, J♠.

    Args:
        i: The number of the row.
        result: One result of evaluate_discards.
    """

    kept = display_hand(sorted(result["keep"]), Style.SYMBOLS)
    thrown = display_hand(sorted(result["discard"]), Style.SYMBOLS)

    return f"{i:>2} H = {kept} D = {thrown}"
