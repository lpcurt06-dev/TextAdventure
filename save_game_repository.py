import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from game.characters import Player
from game.game import Game
from game.world import GameWorld


class SaveGameRepository:
    def __init__(self):
        self.save_games = {}

    def __str__(self) -> str:
        return f"SaveGameRepository(save_games={self.save_games})"

    def spielstand_pfad(self, ordner: str | Path, name: str) -> Path:
        """Erstellt aus einem gültigen Spielstandnamen einen Dateipfad."""
        name = name.strip()
        if name.lower().endswith(".json"):
            name = name[:-5].strip()
        if not name or any(not zeichen.isalnum() and zeichen not in " _-" for zeichen in name):
            raise ValueError("Der Name darf nur Buchstaben, Zahlen, Leerzeichen, '-' und '_' enthalten.")
        reserviert = {"CON", "PRN", "AUX", "NUL"}
        reserviert.update(
            f"{praefix}{ziffer}" for praefix in ("COM", "LPT") for ziffer in "123456789¹²³"
        )
        if name.upper() in reserviert:
            raise ValueError("Dieser Dateiname ist reserviert. Bitte wähle einen anderen Namen.")
        return Path(ordner) / f"{name}.json"

    def liste_spielstaende(self, ordner: str | Path) -> list[Path]:
        """Gibt die gespeicherten JSON-Dateien in alphabetischer Reihenfolge zurück."""
        try:
            return sorted(
                (pfad for pfad in Path(ordner).iterdir() if pfad.is_file() and pfad.suffix.lower() == ".json"),
                key=lambda pfad: pfad.name.casefold(),
            )
        except FileNotFoundError:
            return []
        except OSError as fehler:
            raise ValueError(f"Spielstände konnten nicht angezeigt werden: {fehler}") from fehler

    def speichern(self, game: Game, pfad: str | Path, *, ueberschreiben: bool = False) -> bool:
        """Speichert den Spielstand; eine vorhandene Datei nur mit ueberschreiben=True ersetzen."""
        ziel = Path(pfad)
        try:
            if ziel.is_file() and not ueberschreiben:
                return False
            game_data = {
                "welt": game.welt.to_dict(),
                "spieler": game.spieler.to_dict(),
            }
            # Erst in JSON umwandeln, damit bei ungültigen Daten keine Datei entsteht.
            inhalt = json.dumps(game_data, indent=4, ensure_ascii=False)
            ziel.parent.mkdir(parents=True, exist_ok=True)
            if ueberschreiben:
                # Erst die neue Datei vollständig schreiben, dann den alten Stand ersetzen.
                temporaer = None
                try:
                    with NamedTemporaryFile(
                        mode="w", encoding="utf-8", dir=ziel.parent, delete=False
                    ) as datei:
                        temporaer = Path(datei.name)
                        datei.write(inhalt)
                    temporaer.replace(ziel)
                finally:
                    if temporaer is not None:
                        temporaer.unlink(missing_ok=True)
            else:
                # Der Modus x schützt eine vorhandene Datei auch nach der Pfadprüfung.
                datei = ziel.open("x", encoding="utf-8")
                try:
                    with datei:
                        datei.write(inhalt)
                except (OSError, ValueError):
                    ziel.unlink(missing_ok=True)
                    raise
        except FileExistsError:
            if not ueberschreiben and ziel.is_file():
                return False
            raise ValueError(f"Spielstand {pfad!r} konnte nicht gespeichert werden.") from None
        except (OSError, TypeError, ValueError) as fehler:
            raise ValueError(f"Spielstand {pfad!r} konnte nicht gespeichert werden: {fehler}") from fehler
        return True

    def laden(self, pfad: str | Path) -> Game:
        """Stellt Spieler und Welt aus demselben gespeicherten Zustand wieder her.

        >>> from tempfile import TemporaryDirectory
        >>> from main import erstelle_testspiel
        >>> spiel = erstelle_testspiel()
        >>> for item_id in ("schluessel", "trank", "schwert", "ruestung"):
        ...     _ = spiel.nehmen(item_id)
        ...     _ = spiel.benutzen(item_id)
        >>> _ = spiel.gehe("osten")
        >>> _ = spiel.angreifen()
        >>> repo = SaveGameRepository()
        >>> with TemporaryDirectory() as ordner:
        ...     pfad = Path(ordner) / "savegame.json"
        ...     assert repo.speichern(spiel, pfad)
        ...     _ = spiel.angreifen()
        ...     assert not repo.speichern(spiel, pfad)
        ...     kopie = repo.laden(pfad)
        ...     assert repo.speichern(spiel, pfad, ueberschreiben=True)
        ...     neuer_stand = repo.laden(pfad)
        >>> (kopie.spieler.aktueller_raum_id, kopie.spieler.hp)
        ('flur', 9)
        >>> kopie.spieler.waffe is kopie.spieler.item_finden("schwert")
        True
        >>> kopie.spieler.item_finden("trank") is None
        True
        >>> kopie.welt.get_room("zelle").get_ausgang("osten").ist_passierbar()
        True
        >>> kopie.welt.get_room("flur").enemy.hp
        3
        >>> neuer_stand.welt.get_room("flur").enemy is None
        True
        """
        daten = self.lade_daten(pfad)
        try:
            welt = GameWorld.from_dict(daten.get("welt"))
            spieler = Player.from_dict(daten.get("spieler"))
            if welt.get_room(spieler.aktueller_raum_id) is None:
                raise ValueError(f"Der gespeicherte Spielerraum {spieler.aktueller_raum_id!r} existiert nicht.")

            inventar_ids = {item.item_id for item in spieler.inventar}
            for raum in welt.raeume.values():
                for item in raum.items:
                    if item.item_id in inventar_ids:
                        raise ValueError(f"Item {item.item_id!r} liegt gleichzeitig im Raum und Inventar.")
        except ValueError as fehler:
            raise ValueError(f"Spielstand {pfad!r} ist ungültig: {fehler}") from fehler
        return Game(welt, spieler)

    def lade_daten(self, pfad: str | Path) -> dict:
        """Liest die JSON-Daten eines Spielstands."""
        try:
            with open(pfad, "r", encoding="utf-8") as datei:
                daten = json.load(datei)
        except FileNotFoundError as fehler:
            raise ValueError(f"Kein Spielstand unter {pfad!r} gefunden.") from fehler
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as fehler:
            raise ValueError(f"Spielstand {pfad!r} konnte nicht gelesen werden.") from fehler
        if not isinstance(daten, dict):
            raise ValueError(f"Spielstand {pfad!r} muss ein JSON-Objekt sein.")
        return daten


if __name__ == "__main__":
    import doctest

    raise SystemExit(bool(doctest.testmod(verbose=True).failed))
