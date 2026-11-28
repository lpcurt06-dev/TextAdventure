import json
from pathlib import Path

from game.game import Game


class SaveGameRepository:
    def __init__(self):
        self.save_games = {}

    def __str__(self) -> str:
        return f"SaveGameRepository(save_games={self.save_games})"

    def speichern(self, game, pfad: str) -> bool:
        """Speichert den aktuellen Spielstand in der angegebenen Datei."""
        ziel = Path(pfad)
        try:
            if ziel.exists():
                return False
            game_data = {
                "welt": game.welt.to_dict(),
                "spieler": game.spieler.to_dict(),
            }
            # Erst in JSON umwandeln, damit bei ungültigen Daten keine Datei entsteht.
            inhalt = json.dumps(game_data, indent=4, ensure_ascii=False)
            ziel.parent.mkdir(parents=True, exist_ok=True)
            # Der Modus x schützt eine vorhandene Datei auch nach der Pfadprüfung.
            with ziel.open("x", encoding="utf-8") as datei:
                datei.write(inhalt)
        except FileExistsError:
            if ziel.is_file():
                return False
            raise ValueError(f"Spielstand {pfad!r} konnte nicht gespeichert werden.") from None
        except (OSError, TypeError, ValueError) as fehler:
            raise ValueError(f"Spielstand {pfad!r} konnte nicht gespeichert werden: {fehler}") from fehler
        return True

    def laden(self,pfad: str,welt) -> Game:
        """Lädt den Spielstand aus der angegebenen Datei."""
        # TODO: Aus den JSON-Daten und der geladenen Welt ein Game erzeugen.

    def lade_daten(self, pfad: str) -> dict:
        """Liest die JSON-Daten eines Spielstands."""
        try:
            with open(pfad, "r", encoding="utf-8") as datei:
                return json.load(datei)
        except FileNotFoundError as fehler:
            raise ValueError(f"Kein Spielstand unter {pfad!r} gefunden.") from fehler
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as fehler:
            raise ValueError(f"Spielstand {pfad!r} konnte nicht gelesen werden.") from fehler
