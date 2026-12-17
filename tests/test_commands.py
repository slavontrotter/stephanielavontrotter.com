import threading
from http.client import HTTPConnection

import pytest

import stephanietrotter_com
from stephanietrotter_com.preview import preview_server

MISTAKES = "# notes\n2027-01-23 Extradition Plays Byrd\n2027-02-30 | Leaven Community\n"


@pytest.fixture
def get(tmp_path):
    """Ask a preview of a tiny site for an address. Returns the status and the text."""
    (tmp_path / "static").mkdir()
    (tmp_path / "index.html").write_text("the front")
    (tmp_path / "about.html").write_text("about her")
    (tmp_path / "404.html").write_text("page not found")
    (tmp_path / "static/style.css").write_text("body {}")
    problem = []

    def rebuild():
        if problem:
            raise problem[0]

    server = preview_server(tmp_path, rebuild, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def ask(address):
        connection = HTTPConnection("localhost", server.server_port)
        connection.request("GET", address)
        answer = connection.getresponse()
        return answer.status, answer.read().decode()

    ask.problem = problem
    yield ask
    server.shutdown()
    server.server_close()


def test_the_preview_answers_like_github(get):
    assert get("/") == (200, "the front")
    assert get("/about") == (200, "about her")
    assert get("/static/style.css") == (200, "body {}")
    assert get("/nothing-here") == (404, "page not found")
    assert get("/about/") == (404, "page not found")
    assert get("/static/") == (404, "page not found")


def test_the_preview_shows_what_needs_fixing(get):
    get.problem.append(LookupError("There's no photo called “sprin”"))
    status, text = get("/")
    assert status == 500
    assert "There's no photo called “sprin”" in text


@pytest.fixture
def project(tmp_path, monkeypatch):
    """Run commands against a temporary show list and output folder."""
    monkeypatch.setattr(stephanietrotter_com, "SHOWS", tmp_path / "shows.txt")
    monkeypatch.setattr(stephanietrotter_com, "SITE", tmp_path / "_site")
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    return tmp_path


def test_mistakes_stop_the_build_and_are_listed(project, capsys):
    (project / "shows.txt").write_text(MISTAKES, encoding="utf-8")

    with pytest.raises(SystemExit) as stopped:
        stephanietrotter_com.main(["build"])

    assert stopped.value.code == 1
    assert not (project / "_site").exists()
    said = capsys.readouterr().out
    assert "shows.txt, line 2: This line needs a | between the date and the rest" in said
    assert "shows.txt, line 3: I can't read the date “2027-02-30”" in said


def test_github_marks_the_lines_with_mistakes(project, capsys, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    (project / "shows.txt").write_text(MISTAKES, encoding="utf-8")

    with pytest.raises(SystemExit):
        stephanietrotter_com.main(["build"])

    assert "::error file=shows.txt,line=2,title=This show needs fixing::This line needs a |" in capsys.readouterr().out


def test_build_writes_the_site_for_the_address_it_is_given(project, capsys):
    (project / "shows.txt").write_text("2027-01-23 | Leaven Community\n", encoding="utf-8")
    stephanietrotter_com.main(["build", "--address", "https://cabalist.github.io/stephanielavontrotter.com"])
    page = (project / "_site/404.html").read_text(encoding="utf-8")
    assert '<base href="https://cabalist.github.io/stephanielavontrotter.com/">' in page
