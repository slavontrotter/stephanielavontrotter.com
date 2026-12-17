"""The show list: reads shows.txt, writes out the dates, and separates upcoming from past."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, timedelta
from html import unescape

from markdown_it import MarkdownIt

# With any kind of dash, because some programs swap them for longer ones.
DATE = re.compile(r"(\d{4})[-\u2010-\u2015](\d{1,2})[-\u2010-\u2015](\d{1,2})")

CLOCK = r"\d{1,2}(?::\d{2})?\s*"
AM_PM = r"[ap]\.?m\.?"
LEADING_TIME = re.compile(rf"((?:{CLOCK}(?:{AM_PM})?\s*[-–]\s*)?{CLOCK}{AM_PM})\s*•\s*", re.IGNORECASE)

LINK_ADDRESS = re.compile(r"https?://(?!https?:)|mailto:")
BROKEN_LINK = re.compile(r"https?://|www\.|\]\s?\(\S+\.\w", re.IGNORECASE)  # An address on its own, or ](address.com


class ShowListError(ValueError):
    """Everything wrong with the show list, as (line number, what to do about it)."""

    def __init__(self, problems: list[tuple[int, str]]):
        self.problems = problems
        super().__init__("\n".join(f"line {number}: {message}" for number, message in problems))


@dataclass(frozen=True)
class Show:
    days: tuple[date, ...]  # In order. For a run, only its first and last day.
    is_run: bool
    time: str  # "7:30pm", shown only while the show is upcoming.
    html: str

    @property
    def first_day(self) -> date:
        return self.days[0]

    @property
    def last_day(self) -> date:
        return self.days[-1]

    def upcoming_date(self) -> str:
        """Saturday, January 23rd"""
        if len(self.days) == 1:
            return f"{self.first_day:%A}, {_month_and_day(self.first_day)}"
        return self._write_days(with_year=False)

    def past_date(self) -> str:
        """January 23rd, 2027"""
        return self._write_days(with_year=True)

    def _write_days(self, *, with_year: bool) -> str:
        spans_years = self.first_day.year != self.last_day.year
        words, previous = [], None
        for day in self.days:
            same_month = previous is not None and (previous.year, previous.month) == (day.year, day.month)
            word = _ordinal(day.day) if same_month else _month_and_day(day)
            words.append(f"{word}, {day.year}" if with_year and spans_years else word)
            previous = day

        if self.is_run:
            joiner = "–" if (self.first_day.year, self.first_day.month) == (self.last_day.year, self.last_day.month) else " – "
            written = joiner.join(words)
        elif len(words) > 1:
            written = f"{', '.join(words[:-1])} + {words[-1]}"
        else:
            written = words[0]
        return f"{written}, {self.last_day.year}" if with_year and not spans_years else written


def read_shows(text: str, today: date) -> list[Show]:
    """Read the whole list, or raise ShowListError naming every line that needs fixing."""
    shows, problems = [], []
    for number, raw in enumerate(text.split("\n"), start=1):
        line = " ".join(raw.replace("\ufeff", "").replace("\u200b", "").split())
        if not line or line.startswith("#"):
            continue
        try:
            shows.append(_read_line(line, today))
        except ValueError as problem:
            problems.append((number, str(problem)))
    if problems:
        raise ShowListError(problems)
    return shows


def split_shows(shows: Iterable[Show], today: date) -> tuple[list[Show], list[Show]]:
    """Upcoming shows soonest first, then past shows newest first."""
    shows = list(shows)
    upcoming = sorted((show for show in shows if show.last_day >= today), key=lambda show: show.first_day)
    past = sorted((show for show in shows if show.last_day < today), key=lambda show: show.last_day, reverse=True)
    return upcoming, past


def _read_line(line: str, today: date) -> Show:
    written_days, bar, text = (part.strip() for part in line.partition("|"))
    if not bar:
        raise ValueError("This line needs a | between the date and the rest, like this: 2027-01-23 | Leaven Community • Portland, OR")
    if not written_days:
        raise ValueError("This line needs a date before the |, like this: 2027-01-23")
    if not text:
        raise ValueError("There's nothing after the |. Add what the show is and where.")

    days, is_run = _read_days(written_days, today)
    time = ""
    if found := LEADING_TIME.match(text):
        time, text = found[1], text[found.end() :]
    return Show(days=days, is_run=is_run, time=time, html=_to_html(text))


def _read_days(written: str, today: date) -> tuple[tuple[date, ...], bool]:
    if " to " in written:
        first, last = _read_day(written.partition(" to ")[0]), _read_day(written.partition(" to ")[2])
        if last < first:
            raise ValueError(f"The run “{written}” ends before it starts.")
        days, is_run = ((first, last), True) if first != last else ((first,), False)
    else:
        days, is_run = tuple(sorted({_read_day(part) for part in written.split(",")})), False

    if days[-1] > today + timedelta(days=3 * 366):
        raise ValueError(f"“{written}” is more than three years away. Is the year right?")
    return days, is_run


def _read_day(written: str) -> date:
    written = written.strip()
    try:
        return date(*map(int, DATE.fullmatch(written).groups()))
    except (AttributeError, ValueError):
        raise ValueError(
            f"I can't read the date “{written}”. "
            "Write one day as 2027-01-23, days in a row as 2027-01-23 to 2027-01-25, and separate days as 2027-01-23, 2027-01-30."
        ) from None


# Links, _italics_ and **bold**. Anything else is shown as typed.
_markdown = MarkdownIt("zero").enable(["link", "emphasis"])


def _to_html(text: str) -> str:
    html = _markdown.renderInline(text)
    for address in re.findall(r'<a href="(.*?)"', html):
        if not LINK_ADDRESS.match(address):
            raise ValueError(f"The link address “{unescape(address)}” should start with https:// (just once), or mailto: for an email address.")
    if BROKEN_LINK.search(re.sub(r"<a .*?</a>", "", html)):
        raise ValueError("A link isn't written correctly. Links look like this, with no space in the middle: [words to click](https://address)")
    return html


def _month_and_day(day: date) -> str:
    return f"{day:%B} {_ordinal(day.day)}"


def _ordinal(number: int) -> str:
    ending = "th" if 11 <= number <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{ending}"
