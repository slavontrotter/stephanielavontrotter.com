from datetime import date

import pytest

from stephanietrotter_com.shows import ShowListError, read_shows, split_shows

TODAY = date(2026, 12, 16)


def one(line: str):
    """Read a single show line."""
    [show] = read_shows(line, TODAY)
    return show


def problems(text: str) -> list[tuple[int, str]]:
    with pytest.raises(ShowListError) as caught:
        read_shows(text, TODAY)
    return caught.value.problems


# How dates are written


def test_single_day():
    show = one("2027-01-23 | Extradition Plays Byrd")
    assert show.upcoming_date() == "Saturday, January 23rd"
    assert show.past_date() == "January 23rd, 2027"


@pytest.mark.parametrize(
    ("day", "written"),
    [(1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (11, "11th"), (12, "12th"), (13, "13th"), (21, "21st"), (22, "22nd"), (30, "30th"), (31, "31st")],
)
def test_day_endings(day, written):
    assert one(f"2025-01-{day:02} | x").past_date() == f"January {written}, 2025"


@pytest.mark.parametrize(
    ("dates", "past", "upcoming"),
    [
        ("2017-10-27 to 2017-10-29", "October 27th–29th, 2017", "October 27th–29th"),
        ("2025-08-30 to 2025-09-02", "August 30th – September 2nd, 2025", "August 30th – September 2nd"),
        ("2026-12-30 to 2027-01-02", "December 30th, 2026 – January 2nd, 2027", "December 30th – January 2nd"),
        ("2019-12-06, 2019-12-07", "December 6th + 7th, 2019", "December 6th + 7th"),
        ("2023-09-16, 2023-09-17, 2023-09-23, 2023-09-24", "September 16th, 17th, 23rd + 24th, 2023", "September 16th, 17th, 23rd + 24th"),
        ("2027-03-05, 2027-04-02", "March 5th + April 2nd, 2027", "March 5th + April 2nd"),
        ("2026-12-31, 2027-01-01", "December 31st, 2026 + January 1st, 2027", "December 31st + January 1st"),
    ],
)
def test_several_days(dates, past, upcoming):
    show = one(f"{dates} | x")
    assert show.past_date() == past
    assert show.upcoming_date() == upcoming


def test_dates_without_leading_zeros_and_out_of_order():
    assert one("2027-1-5 | x").first_day == date(2027, 1, 5)
    assert one("2027-03-12, 2027-03-05 | x").past_date() == "March 5th + 12th, 2027"


def test_dates_with_longer_dashes_pasted_from_elsewhere():
    assert one("2027–04–08 | x").first_day == date(2027, 4, 8)
    assert one("2027\u201104\u201108 | x").first_day == date(2027, 4, 8)


# How the rest of the line is read


def test_links_and_italics():
    show = one("2026-12-06 | supporting Eric Theise's [_A Synesthete's Atlas_](https://erictheise.com/a-synesthete-s-atlas/) • _Split Chorus_")
    assert show.html == (
        'supporting Eric Theise\'s <a href="https://erictheise.com/a-synesthete-s-atlas/"><em>A Synesthete\'s Atlas</em></a> • <em>Split Chorus</em>'
    )


def test_square_brackets_inside_a_link_and_underscores_in_an_address():
    show = one("2026-07-17 | [noise night quietly presents [ -------] and friends](https://pwnw-pdx.org/2021/__trashed/)")
    assert show.html == '<a href="https://pwnw-pdx.org/2021/__trashed/">noise night quietly presents [ -------] and friends</a>'


def test_the_words_of_a_link_can_be_a_web_address():
    show = one("2026-06-21 | [www.wordvirusbooks.com](https://www.wordvirusbooks.com) • Portland")
    assert show.html == '<a href="https://www.wordvirusbooks.com">www.wordvirusbooks.com</a> • Portland'


def test_square_brackets_that_are_not_a_link_are_shown_as_typed():
    assert one("2026-07-17 | [ -------] (feat. Nick) and friends").html == "[ -------] (feat. Nick) and friends"


def test_angle_brackets_and_ampersands_are_shown_as_typed():
    assert one("2026-07-17 | Corrie <b>Befort</b> & friends").html == "Corrie &lt;b&gt;Befort&lt;/b&gt; &amp; friends"


@pytest.mark.parametrize("time", ["7:30pm", "8pm", "7:30 PM", "7 p.m.", "7-9pm", "7pm – 9:30pm", "11am"])
def test_a_time_at_the_start_is_kept_separately(time):
    show = one(f"2027-01-23 | {time} • Leaven Community • Portland, OR")
    assert show.time == time
    assert show.html == "Leaven Community • Portland, OR"


@pytest.mark.parametrize("text", ["25 Hours! Celebrating 25 Years • Portland", "with Dina Maccabee • 7pm • Portland", "49 brainerd • Middletown"])
def test_other_numbers_are_not_mistaken_for_a_time(text):
    show = one(f"2027-01-23 | {text}")
    assert show.time == ""
    assert show.html == text


def test_notes_blank_lines_and_pasted_spaces_are_ignored():
    text = "\ufeff# how to add a show\r\n\r\n   \r\n  2027-01-23\u00a0|\u00a0Leaven\u00a0Community\u200b  \r\n"
    [show] = read_shows(text, TODAY)
    assert show.html == "Leaven Community"


# Mistakes: say which line, and what to do


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("2027-01-23 Extradition Plays Byrd", "needs a | between the date and the rest"),
        ("2027-01-23 |   ", "nothing after the |"),
        ("January 23rd | Extradition", "can't read the date “January 23rd”"),
        ("2027-02-30 | Extradition", "can't read the date “2027-02-30”"),
        (" | Extradition", "needs a date before the |"),
        ("2027-03-07 to 2027-03-05 | Extradition", "ends before it starts"),
        ("2072-01-23 | Extradition", "more than three years away"),
        ("2027-01-23 | [Byrd] (https://extraditionpdx.com/epb) • Leaven", "link isn't written correctly"),
        ("2027-01-23 | [Byrd](https://extraditionpdx.com/epb • Leaven", "link isn't written correctly"),
        ("2027-01-23 | [Byrd(https://extraditionpdx.com/epb) • Leaven", "link isn't written correctly"),
        ("2027-01-23 | [Byrd] (extraditionpdx.com/epb) • Leaven", "link isn't written correctly"),
        ("2027-01-23 | [Byrd](extra_dition_pdx.com/epb • Leaven", "link isn't written correctly"),
        ("2027-01-23 | [Byrd](www.extraditionpdx.com) • Leaven", "should start with https://"),
        ("2027-01-23 | [Byrd](https://https://extraditionpdx.com) • Leaven", "should start with https:// (just once)"),
        ("2027-01-23 | [RSVP](someone@example.com)", "mailto: for an email address"),
        ("2027-04-07 and 2027-04-14 | Byrd", "separate days as 2027-01-23, 2027-01-30"),
    ],
)
def test_mistakes_are_explained(line, expected):
    [(number, message)] = problems(f"# notes\n\n{line}")
    assert number == 3
    assert expected in message


def test_every_mistake_is_reported_at_once():
    found = problems("oops\n2027-01-23 | fine\n2027-13-01 | bad month")
    assert [number for number, _ in found] == [1, 3]


def test_old_shows_are_never_too_far_away():
    assert one("2011-05-13 | Salon").past_date() == "May 13th, 2011"


# What counts as upcoming


def names(shows):
    return [show.html for show in shows]


def test_a_show_is_upcoming_until_its_day_is_over():
    shows = read_shows("2026-12-15 | yesterday\n2026-12-16 | today\n2026-12-17 | tomorrow", TODAY)
    upcoming, past = split_shows(shows, TODAY)
    assert names(upcoming) == ["today", "tomorrow"]
    assert names(past) == ["yesterday"]


def test_a_run_stays_upcoming_until_its_last_day_is_over():
    shows = read_shows("2026-12-14 to 2026-12-16 | running\n2026-12-13, 2026-12-15 | finished", TODAY)
    upcoming, past = split_shows(shows, TODAY)
    assert names(upcoming) == ["running"]
    assert names(past) == ["finished"]


def test_upcoming_runs_soonest_first_and_past_runs_newest_first():
    shows = read_shows("2027-02-06 | feb\n2014-04-27 | first\n2027-01-23 | jan\n2014-05-03 | may\n2014-04-27 | second", TODAY)
    upcoming, past = split_shows(shows, TODAY)
    assert names(upcoming) == ["jan", "feb"]
    assert names(past) == ["may", "first", "second"]
