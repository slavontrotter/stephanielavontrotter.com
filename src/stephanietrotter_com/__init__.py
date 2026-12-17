"""Two commands: build writes the finished site into _site, and preview shows it on this computer."""

import argparse
import os
import sys

from .build import ROOT, build, portland_today
from .preview import preview_server
from .shows import ShowListError

SHOWS = ROOT / "shows.txt"
SITE = ROOT / "_site"


def main(arguments: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="stephanietrotter-com", description="Stephanie Lavon Trotter's website.")
    commands = parser.add_subparsers(dest="command", required=True)
    for_build = commands.add_parser("build", help="write the finished site into _site")
    for_build.add_argument("--address", default="http://localhost:8000", help="where the site will be published")
    for_preview = commands.add_parser("preview", help="show the site on this computer")
    for_preview.add_argument("--port", type=int, default=8000)
    options = parser.parse_args(arguments)

    if options.command == "build":
        _build(options.address)
    else:
        _preview(options.port)


def _build(address: str) -> None:
    try:
        build(address, portland_today(), SITE, SHOWS)
    except ShowListError as error:
        for line, message in error.problems:
            if os.environ.get("GITHUB_ACTIONS"):
                print(f"::error file={SHOWS.name},line={line},title=This show needs fixing::{message.replace('%', '%25')}")
            else:
                print(f"{SHOWS.name}, line {line}: {message}")
        sys.exit(1)
    print(f"The site is in {SITE}")


def _preview(port: int) -> None:
    address = f"http://localhost:{port}"
    server = preview_server(SITE, lambda: build(address, portland_today(), SITE, SHOWS), port)
    print(f"Open {address}. After changing something, reload the page. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
