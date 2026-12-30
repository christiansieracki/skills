"""Eine Webseite auf dem eigenen Rechner, damit die Tests kein Netz brauchen.

`Testseite` liefert auf 127.0.0.1 genau die Antworten aus, die ein Test
einträgt, und merkt sich, was abgerufen wurde. Seiten und Bilder sind erfunden.
"""

from __future__ import annotations

import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HTML = "text/html; charset=utf-8"


def png(nummer: int) -> bytes:
    """Eine Datei, die wie ein PNG beginnt; je Nummer mit anderem Inhalt."""
    return b"\x89PNG\r\n\x1a\n" + bytes([nummer]) * 32


JPEG = b"\xff\xd8\xff\xe0" + b"jpeg" * 8
WEBP = b"RIFF\x20\x00\x00\x00WEBPVP8 " + b"webp" * 4


class Testseite:

    def __init__(self, test: unittest.TestCase):
        self.antworten: dict[str, tuple[int, dict[str, str], bytes]] = {}
        self.abrufe: list[str] = []
        seite = self

        class Antwort(BaseHTTPRequestHandler):
            def do_GET(self):
                seite.abrufe.append(self.path)
                status, kopf, inhalt = seite.antworten.get(
                    self.path, (404, {"Content-Type": HTML}, b"<h1>Nicht gefunden</h1>"))
                self.send_response(status)
                for name, wert in kopf.items():
                    self.send_header(name, wert)
                self.send_header("Content-Length", str(len(inhalt)))
                self.end_headers()
                self.wfile.write(inhalt)

            def log_message(self, *_):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Antwort)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        test.addCleanup(self._server.server_close)
        test.addCleanup(self._server.shutdown)
        self.wurzel = f"http://127.0.0.1:{self._server.server_port}"

    def liefere(self, pfad: str, inhalt: str | bytes, art: str = HTML, status: int = 200,
                **kopf: str) -> str:
        """Trägt eine Antwort ein und gibt die Adresse zurück."""
        if isinstance(inhalt, str):
            inhalt = inhalt.encode("utf-8")
        kopf = {name.replace("_", "-"): wert for name, wert in kopf.items()}
        self.antworten[pfad] = (status, {"Content-Type": art, **kopf}, inhalt)
        return self.wurzel + pfad
