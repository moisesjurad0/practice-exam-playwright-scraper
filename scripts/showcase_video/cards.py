"""Cards are text scenes; their numbers come from ``run.json``, written by the recording."""

from typing import Any

from showcase_video.cutlist import Card, CutListError


def run_values(run: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for number, attempt in enumerate(run["attempts"], start=1):
        values[f"a{number}_correct"] = attempt["correct"]
        values[f"a{number}_total"] = attempt["total"]
        values[f"a{number}_percent"] = attempt["percent"]
        values[f"a{number}_new"] = attempt["new_facts"]
    values["stored"] = run["stored"]
    values["stored_correct"] = run["stored_correct"]
    return values


def fill_card(card: Card, values: dict[str, Any]) -> Card:
    try:
        return Card(
            title=card.title.format_map(values),
            lines=tuple(line.format_map(values) for line in card.lines),
            hold=card.hold,
        )
    except KeyError as error:
        msg = (
            f"card {card.title!r} uses {{{error.args[0]}}}, which the run does not have; "
            f"available: {', '.join(sorted(values))}"
        )
        raise CutListError(msg) from error
