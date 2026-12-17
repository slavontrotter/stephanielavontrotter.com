"""Shows the site on this computer, answering the way GitHub Pages does."""

from collections.abc import Callable
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock


class _Handler(SimpleHTTPRequestHandler):
    building = Lock()

    def __init__(self, *args, rebuild: Callable[[], None], **kwargs):
        self.rebuild = rebuild
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if "." not in self.path.rsplit("/", 1)[-1]:  # A page, rather than a photo or a stylesheet.
            try:
                with self.building:
                    self.rebuild()
            except Exception as problem:  # Show it in the browser and keep going, so it can be fixed and reloaded.
                return self._answer(500, f"This needs fixing:\n\n{problem}".encode(), "text/plain; charset=utf-8")
        super().do_GET()

    def translate_path(self, path):
        file = super().translate_path(path)
        return f"{file}.html" if Path(f"{file}.html").is_file() else file

    def list_directory(self, path):
        self.send_error(404)

    def send_error(self, code, message=None, explain=None):
        if code == 404:
            self._answer(404, (Path(self.directory) / "404.html").read_bytes(), "text/html; charset=utf-8")
        else:
            super().send_error(code, message, explain)

    def _answer(self, status, body, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def preview_server(folder: Path, rebuild: Callable[[], None], port: int) -> ThreadingHTTPServer:
    """A server for the finished site in folder, only reachable from this computer. Builds again whenever a page is loaded."""
    return ThreadingHTTPServer(("localhost", port), partial(_Handler, directory=str(folder), rebuild=rebuild))
