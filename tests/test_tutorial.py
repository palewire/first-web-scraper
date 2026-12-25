"""Run the tutorial's scraper code, as written, against a made-up roster page.

Every Python sample in ``docs/web-scraping.md`` is read from the tutorial and
run with the installed ``requests`` and ``bs4``. The county's web address is
swapped for a small server on this computer, so nothing leaves the machine.
"""

import csv
import re
import runpy
import socket
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tomllib import loads
from typing import cast

import pytest

ROOT = Path(__file__).resolve().parent.parent
LESSON = ROOT / "docs" / "web-scraping.md"
SCRIPT = ROOT / "scrapers" / "crime" / "scrape.py"
ROSTER = Path(__file__).parent / "fixtures" / "roster.html"
COUNTY = "https://report.boonecountymo.org"
PAGE = "/mrcjava/servlet/SH01_MP.I00290s"

HEADERS = [
    "Last",
    "First",
    "Middle",
    "Suffix",
    "Gender",
    "Race",
    "Age",
    "City",
    "State",
]
ROWS = [
    ["Testperson", "Alex", "Quill", "JR", "M", "U", "41", "EXAMPLEVILLE", "MO"],
    ["O'Madeup", "Zoë", "", "", "F", "U", "29", "NOWHERE, EAST", "MO"],
    ["Sample-Nobody", "Robin", "V", "", "F", "U", "57", "FICTIONTON", "KS"],
]


def code_samples() -> list[str]:
    """Read the Python samples from the web scraping lesson.

    Args:
        None.

    Returns:
        The code of each sample, in order, without Sphinx options.

    Examples:
        >>> code_samples()[0].startswith("import requests")
        True
    """
    fences = re.findall(
        r"^```(?:\{code-block\} )?python\n(.*?)^```",
        LESSON.read_text(encoding="utf-8"),
        flags=re.MULTILINE | re.DOTALL,
    )
    return [re.sub(r"\A(?::[\w-]+:.*\n)+\n", "", code) for code in fences]


SAMPLES = code_samples()


class RosterServer(ThreadingHTTPServer):
    """Serve the made-up roster and remember what was asked for."""

    def __init__(self) -> None:
        """Listen on a free port on this computer.

        Args:
            None.

        Returns:
            None.

        Examples:
            >>> RosterServer().server_close()
        """
        super().__init__(("127.0.0.1", 0), RosterHandler)
        self.requests: list[tuple[str, str]] = []


class RosterHandler(BaseHTTPRequestHandler):
    """Answer every GET with the roster page."""

    def do_GET(self) -> None:
        """Record the request and send the page.

        Args:
            None.

        Returns:
            None.

        Examples:
            Called by the server for each request.
        """
        server = cast("RosterServer", self.server)
        server.requests.append((self.path, self.headers["User-Agent"]))
        body = ROSTER.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Iterator[RosterServer]:
    """Start the roster server and block connections to anywhere else.

    Args:
        monkeypatch: Pytest's helper for temporary changes.

    Returns:
        The running server.

    Examples:
        Request it by naming ``server`` as a test argument.
    """
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    real_connect = socket.socket.connect

    def local_only(sock: socket.socket, address: tuple) -> None:
        """Refuse any connection that would leave this computer.

        Args:
            sock: The socket that is connecting.
            address: Where it wants to connect.

        Returns:
            None.

        Examples:
            Installed in place of ``socket.socket.connect``.
        """
        assert address[0] == "127.0.0.1", f"test tried to reach {address}"
        real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)
    with RosterServer() as roster:
        thread = threading.Thread(target=roster.serve_forever)
        thread.start()
        yield roster
        roster.shutdown()
        thread.join()


def run(code: str, server: RosterServer, folder: Path) -> None:
    """Save code as ``scrape.py`` and run it, as a student would.

    Args:
        code: The scraper source.
        server: The local stand-in for the county site.
        folder: An empty folder to run in.

    Returns:
        None.

    Examples:
        >>> run(SAMPLES[-1], server, tmp_path)  # doctest: +SKIP
    """
    assert code.count(COUNTY) == 1, "the sample should use the county address once"
    local = f"http://127.0.0.1:{server.server_port}"
    script = folder / "scrape.py"
    script.write_text(code.replace(COUNTY, local), encoding="utf-8")
    result = runpy.run_path(str(script))
    # The lesson leaves the file for Python to close when the script ends.
    if "outfile" in result:
        result["outfile"].close()


def read_csv(folder: Path) -> list[list[str]]:
    """Read the spreadsheet a scraper wrote.

    Args:
        folder: The folder the scraper ran in.

    Returns:
        The rows of ``inmates.csv``.

    Examples:
        >>> read_csv(tmp_path)  # doctest: +SKIP
    """
    with (folder / "inmates.csv").open(newline="") as file:
        return list(csv.reader(file))


def check_stage(stage: int, output: str, folder: Path) -> None:
    r"""Check that one stage of the lesson did what the lesson says it does.

    Args:
        stage: Position of the sample in the lesson, starting at zero.
        output: What the script printed.
        folder: The folder the script ran in.

    Returns:
        None.

    Examples:
        >>> check_stage(5, "Testperson\n...", tmp_path)  # doctest: +SKIP
    """
    lines = output.splitlines()
    cells = [cell for row in ROWS for cell in row]
    match stage:
        case 0:  # the raw page
            assert "resultsTable" in output
            assert "Testperson" in output
        case 1:  # the whole page, tidied
            assert "resultsTable" in output
            assert "Testperson" in output
        case 2:  # only the roster table
            assert lines[0] == '<tbody class="stripe">'
            assert "Testperson" in output
            assert "Page Size" not in output
        case 3:  # one row at a time
            assert lines.count("<tr>") == len(ROWS)
        case 4:  # every cell, including the Details links
            assert [x.strip() for x in lines].count("Details") == len(ROWS)
            assert "Testperson" in lines
        case 5:  # without the Details column
            assert lines == cells
        case 6:  # one list per row
            assert lines == [str(row) for row in ROWS]
        case 7:  # a list of lists
            assert output == f"{ROWS}\n"
        case 8:  # the first spreadsheet, with no headers
            assert read_csv(folder) == ROWS
        case 9 | 10:  # the finished spreadsheet
            assert read_csv(folder) == [HEADERS, *ROWS]
        case _:
            pytest.fail(f"add a check for new sample {stage}")


def test_lesson_has_the_expected_samples() -> None:
    """Fail if samples are added or removed without updating the checks.

    Args:
        None.

    Returns:
        None.

    Examples:
        >>> test_lesson_has_the_expected_samples()
    """
    assert len(SAMPLES) == 11


# The "add headers" sample opens the file with mode "", which Python rejects.
# This marks the known mistake; remove the mark once the lesson is fixed.
BROKEN = pytest.mark.xfail(
    raises=ValueError, strict=True, reason='lesson uses open("inmates.csv", "")'
)


@pytest.mark.parametrize(
    "stage", [pytest.param(i, marks=BROKEN) if i == 9 else i for i in range(11)]
)
def test_lesson_sample(
    stage: int,
    server: RosterServer,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Run one sample from the lesson and check its result.

    Args:
        stage: Position of the sample in the lesson.
        server: The local stand-in for the county site.
        tmp_path: An empty folder to run in.
        monkeypatch: Used to change into that folder.
        capsys: Captures what the script prints.

    Returns:
        None.

    Examples:
        Run by ``make test``.
    """
    monkeypatch.chdir(tmp_path)
    run(SAMPLES[stage], server, tmp_path)
    check_stage(stage, capsys.readouterr().out, tmp_path)
    ((path, agent),) = server.requests
    assert path == (f"{PAGE}?max_rows=500" if stage == 10 else PAGE)
    assert agent == "Mozilla/5.0"


def test_finished_script_matches_the_lesson() -> None:
    """Check ``scrapers/crime/scrape.py`` is the lesson's last sample.

    Args:
        None.

    Returns:
        None.

    Examples:
        >>> test_finished_script_matches_the_lesson()
    """
    assert SCRIPT.read_text(encoding="utf-8").strip() == SAMPLES[-1].strip()


def test_libraries_students_install_are_tested() -> None:
    """Check every ``pip install`` in the lesson is a project dependency.

    Args:
        None.

    Returns:
        None.

    Examples:
        >>> test_libraries_students_install_are_tested()
    """
    installed = set(
        re.findall(r"pip install ([\w-]+)", LESSON.read_text(encoding="utf-8"))
    )
    project = loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    declared = {re.split(r"[<>=~!\[ ]", d)[0] for d in project["dependencies"]}
    assert installed == {"bs4", "requests"}
    assert installed <= declared
