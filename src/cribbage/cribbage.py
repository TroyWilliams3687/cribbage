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
    display_hand,
    score_breakdown,
    score_hand,
)

if TYPE_CHECKING:
    from collections.abc import Iterable


# ---
# Functions


@click.group()
@click.version_option()
def main() -> None:
    """Score cribbage hands, and find the expected averages of hands and discards.

    Give each card as its rank and its suit, as 5H for the five of hearts. The ranks are
    A, 2 to 9, T, J, Q and K. The suits are D, H, C and S. Lower case is also correct.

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

    The command shows the points of each category, the total, and the cards of each
    fifteen, pair and run. With no option, the hand scores as the pone's hand. This is
    the output of `cribbage score --basic 4H 5D 5C 6S JD`.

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

    cards, cuts = check_cards(ctx, hand, [cut])
    cards = sorted(cards)

    combinations, points = score_breakdown(
        cards,
        cuts[0],
        include_nibs=dealer,
        five_card_flush=crib,
    )

    lines = format_breakdown(
        cards,
        cuts[0],
        combinations,
        points,
        basic=basic,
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

    Each card that is not in HAND or DISCARD is a possible cut card. The expected
    average is the mean score of the hand over all these cuts, with no nibs.

    DISCARD is any number of cards known to be out of the deck, as the two cards that
    go to the crib. This is the output of `cribbage average 3H 4D 5D 5S JS 2C`.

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

    click.echo()
    click.echo(f"Hand    = {display_hand(cards, cool=True, as_string=True)}")

    if thrown:
        click.echo(f"Discard = {display_hand(thrown, cool=True, as_string=True)}")

    if verbose:
        for i, (cut, value) in enumerate(cut_scores(cards, thrown)):
            click.echo(format_cut_row(i, cards, cut, value))

    hand_average = expected_average(cards, thrown)
    hand_value = score_hand(cards, None)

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
    """Rank the 15 ways to keep four of six cards (HAND) and discard two to the crib.

    For each way, the command finds the expected average of the hand (EA) and of the
    crib (CEA). Each card not in HAND is a possible cut card. Each pair of the other
    cards can complete the crib.

    The crib scores for the dealer. So the pone wants the largest EA - CEA, and the
    dealer wants the largest EA + CEA. The command lists the 15 ways twice, best first.
    The first list is for the pone, and the second list is for the dealer.

    Each row shows the cards kept, their score with no cut, the cards discarded, EA,
    CEA and the difference or sum (Δ), as in this row for the pone.

    \b
     1 3♥, 4♦, 5♦, 5♠ (8); 2♣, J♠, EA = 12.478, CEA =  3.898, Δ =  8.580

    \b
    Examples:
    $ cribbage discard 3H 4D 5D 5S JS 2C
    $ cribbage discard --verbose KH 7D 9D AD 8C JD
    """

    build_start_time = datetime.now().astimezone()

    (cards,) = check_cards(ctx, hand)

    click.echo()
    click.echo("Processing....")

    results = []
    for i, result in enumerate(evaluate_discards(cards), start=1):
        if verbose:
            click.echo(format_progress_row(i, result))

        results.append(result)

    click.echo()

    # The pone subtracts the crib average, and the dealer adds it.
    results_pone = sorted(results, key=itemgetter("delta_pone"), reverse=True)
    display_discard_results(results_pone, "Processing Pone Hands....", "delta_pone")
    click.echo()

    results_dealer = sorted(results, key=itemgetter("delta_dealer"), reverse=True)
    display_discard_results(
        results_dealer,
        "Processing Dealer Hands....",
        "delta_dealer",
    )

    build_end_time = datetime.now().astimezone()

    click.echo("")
    click.echo(f"Started  - {build_start_time}")
    click.echo(f"Finished - {build_end_time}")
    click.echo(f"Elapsed:   {build_end_time - build_start_time}")
    click.echo()


def check_cards(ctx: click.Context, *groups: Iterable[str]) -> list[list[Card]]:
    """Read each group of texts (groups) as cards, or report the problem and exit.

    A card may appear only once over all the groups.

    Returns:
        A list of the cards of each group, in the order of groups.
    """

    try:
        cards = [read_cards(group) for group in groups]

    except ValueError as error:
        click.echo(str(error), err=True)
        ctx.exit(0)

    repeats = find_repeats(chain.from_iterable(cards))
    if repeats:
        shown = display_hand(repeats, as_string=True)
        verb = "appears" if len(repeats) == 1 else "appear"
        click.echo(f"{shown} {verb} more than once. Give each card once.", err=True)
        ctx.exit(0)

    return cards


def read_cards(texts: Iterable[str]) -> list[Card]:
    """Read each text (texts) as a card, as 5H for the five of hearts.

    Raises:
        ValueError: If a text is not a rank and a suit. The message names the text.
    """

    cards = []
    for text in texts:
        try:
            cards.append(Card(*text))

        except TypeError, ValueError:
            # A text of other than two letters gives Card the wrong number of
            # arguments, which raises TypeError.
            raise ValueError(
                f"{text} is not a card. A card is a rank (A, 2 to 9, T, J, Q or K) and "
                "a suit (D, H, C or S), as 5H."
            ) from None

    return cards


def find_repeats(cards: Iterable[Card]) -> list[Card]:
    """Find each card that appears more than once in cards, in the order of cards."""

    seen = set()
    repeats = []
    for card in cards:
        if card in seen and card not in repeats:
            repeats.append(card)

        seen.add(card)

    return repeats


def format_breakdown(
    hand: list[Card],
    cut: Card,
    combinations: dict[str, list],
    points: dict[str, int],
    basic: bool = False,
) -> list[str]:
    """Form the lines that show the score of a hand, by category and in total.

    Args:
        hand: The four cards of the hand.
        cut: The cut card.
        combinations: The combinations, as score_breakdown returns them.
        points: The points of each category, as score_breakdown returns them.
        basic: Show the suits as letters, not symbols.
    """

    def show(cards: Iterable[Card]) -> str:
        return display_hand(cards, cool=(not basic), as_string=True)

    lines = [
        f"Hand = {show(hand)}",
        f"Cut  = {cut.cool_display(basic=basic)}",
        "------------------",
        f"{len(combinations['fifteen'])} Fifteens for {points['fifteen']}",
        f"{len(combinations['pair'])} Pairs for    {points['pair']}",
        f"{len(combinations['run'])} Runs for     {points['run']}",
        f"Flush for      {points['flush']}",
        f"Nobs for       {points['nobs']}",
        f"Nibs for       {points['nibs']}",
        "------------------",
        f"Total:         {sum(points.values())}",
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
    results: list[dict],
    processing_message: str,
    delta_key: str,
) -> None:
    """Print a heading (processing_message), then one row for each result.

    Args:
        results: The results of evaluate_discards, in the order to print.
        processing_message: The heading.
        delta_key: The key of the delta to print, delta_pone or delta_dealer.
    """

    click.echo(processing_message)

    for i, result in enumerate(results, start=1):
        click.echo(format_discard_row(i, result, delta_key))


def format_discard_row(i: int, result: dict, delta_key: str) -> str:
    """Form the row of one discard (result), with its number (i) and delta (delta_key).

    Args:
        i: The number of the row.
        result: One result of evaluate_discards.
        delta_key: The key of the delta to show, delta_pone or delta_dealer.
    """

    kept = display_hand(sorted(result["hand"]), cool=True, as_string=True)
    thrown = display_hand(sorted(result["discard"]), cool=True, as_string=True)

    return ", ".join(
        [
            f"{i:>2} {kept} ({result['value']}); {thrown}",
            f"EA = {result['expected_average']:>6.3f}",
            f"CEA = {result['expected_average_crib']:>6.3f}",
            f"Δ = {result[delta_key]:>6.3f}",
        ]
    )


def format_cut_row(i: int, hand: list[Card], cut: Card, value: int) -> str:
    """Form the row of one cut (cut), with its number (i) and the score (value).

    The row shows the cards of hand in sort order, then the cut.
    """

    cards = display_hand(sorted(hand) + [cut], cool=True, as_string=True)

    return f"{i:>2}: {cards} = {value:>2}"


def format_progress_row(i: int, result: dict) -> str:
    """Form the row of one discard (result) as it finishes, with its number (i)."""

    kept = display_hand(sorted(result["hand"]), cool=True, as_string=True)
    thrown = display_hand(sorted(result["discard"]), cool=True, as_string=True)

    return f"{i:>2} H = {kept} D = {thrown}"
