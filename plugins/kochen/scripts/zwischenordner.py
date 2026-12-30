"""Vom Zwischenordner in die Rezeptsammlung.

Ein Import legt alles, was er holt oder ausschneidet, zuerst in einen
Zwischenordner. In die Rezeptsammlung kommt es erst nach der Freigabe, unter der
Kennung des Rezepts oder der Quelle.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kochdaten import Abbruch  # noqa: E402


def verlange_ausserhalb(wurzel: Path, pfad: Path) -> None:
    if pfad.resolve().is_relative_to(wurzel):
        raise Abbruch(f"{pfad} liegt in der Rezeptsammlung. Vor der Freigabe kommt nichts hinein.")


def verlange_neuen_ordner(wurzel: Path, nach: Path) -> None:
    """Bricht ab, wenn `nach` schon etwas enthält oder in der Rezeptsammlung liegt."""
    if nach.exists() and (not nach.is_dir() or any(nach.iterdir())):
        raise Abbruch(f"{nach} muss ein neuer oder leerer Ordner sein.")
    verlange_ausserhalb(wurzel, nach)


def verlange_freie_kennung(wurzel: Path, kennung: str) -> None:
    """Bricht ab, wenn unter der Kennung eines Rezepts schon etwas liegt."""
    for ordner in ("rezepte", "bilder", "sicherungen"):
        for pfad in sorted((wurzel / ordner).glob(f"{kennung}*")):
            raise Abbruch(f"{kennung} ist schon vergeben, es gibt "
                          f"{pfad.relative_to(wurzel).as_posix()}.")


def lege_ab(wurzel: Path, kopien: list[tuple[Path, str]]) -> None:
    """Kopiert jede Datei an ihren Pfad in der Rezeptsammlung, alle oder keine."""
    try:
        for quelle, ziel in kopien:
            (wurzel / ziel).parent.mkdir(exist_ok=True)
            shutil.copyfile(quelle, wurzel / ziel)
    except OSError:
        for _, ziel in kopien:
            (wurzel / ziel).unlink(missing_ok=True)
        raise
