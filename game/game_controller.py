from pathlib import Path


STANDARD_SPEICHERORDNER = Path(__file__).resolve().parents[1] / "savegames"


class GameController:

    def __init__(self, game, save_repository, speicherordner: str | Path = STANDARD_SPEICHERORDNER):
        self.game = game
        self.save_repository = save_repository
        self.speicherordner = Path(speicherordner)

    @property
    def game(self):
        return self._game

    @game.setter
    def game(self, value):
        self._game = value

    @property
    def save_repository(self):
        return self._save_repository

    @save_repository.setter
    def save_repository(self, value):   
        self._save_repository = value

    def __str__(self) -> str:
        return f"GameController(game={self.game}, save_repository={self.save_repository})"

    def start_game(self) -> None:
        self.spiel_laeuft = True

        try:
            self._pruefe_spielende()
            while self.spiel_laeuft:
                befehl = self.lese_befehle()
                self.verarbeite_befehl(befehl)
                if self.spiel_laeuft:
                    self._pruefe_spielende()
        except EOFError:
            self.zeige_ausgabe("Eingabe beendet. Das Spiel wird beendet.")
        finally:
            # Den Status auch dann zurücksetzen, wenn die Eingabe endet.
            self.spiel_laeuft = False

    def _pruefe_spielende(self) -> None:
        if self.game.spieler.ist_besiegt():
            self.spiel_laeuft = False
        elif self.game.pruefe_spielziel():
            self.zeige_ausgabe("Herzlichen Glückwunsch! Du hast das Spielziel erreicht!")
            self.spiel_laeuft = False

    def lese_befehle(self) -> str:
        """Liest den Befehl des Spielers ein und gibt ihn zurück."""
        befehl = input("Geben Sie einen Befehl ein: ")  # Eingabeaufforderung für den Spieler
        return befehl.strip()                           # Entfernt führende und nachgestellte Leerzeichen  

    def verarbeite_befehl(self, befehl: str) -> None:
        """Verarbeitet den eingegebenen Befehl und führt die entsprechende Aktion aus.
        Verarbeitet einen eingegebenen Befehl.

    >>> from unittest.mock import Mock, patch

    >>> controller = GameController(None, None)
    >>> controller.spiel_laeuft = True
    >>> controller.verarbeite_befehl("quit")
    >>> controller.spiel_laeuft
    False

    >>> controller = GameController(None, None)
    >>> controller.game = Mock()
    >>> controller.game.gehe.return_value = "Du gehst norden."
    >>> controller.verarbeite_befehl("n")
    Du gehst norden.
    >>> controller.game.gehe.assert_called_once_with("norden")

    >>> controller = GameController(None, None)
    >>> controller.game = Mock()
    >>> controller.game.inventar_anzeigen.return_value = "Dein Inventar ist leer."
    >>> controller.verarbeite_befehl("inventar")
    Dein Inventar ist leer.
    >>> controller.game.inventar_anzeigen.assert_called_once()

    >>> controller = GameController(None, None)
    >>> controller.game = Mock()
    >>> controller.game.nehmen.return_value = "Schlüssel aufgenommen."
    >>> with patch("builtins.input", return_value="Schluessel"):
    ...     controller.verarbeite_befehl("nehmen")
    Schlüssel aufgenommen.
    >>> controller.game.nehmen.assert_called_once_with("Schluessel")

    >>> controller = GameController(None, None)
    >>> controller.verarbeite_befehl("xyz")
    Unbekannter Befehl. Bitte versuchen Sie es erneut.
    """
        match befehl.strip().lower():
            case "n": 
                self.zeige_ausgabe(self.game.gehe("norden"))
            case "s":
                self.zeige_ausgabe(self.game.gehe("sueden"))
            case "o":
                self.zeige_ausgabe(self.game.gehe("osten"))
            case "w":
                self.zeige_ausgabe(self.game.gehe("westen"))
            case "umsehen":
                self.zeige_ausgabe(self.game.umsehen())
            case "nehmen":
                item_id = input("Geben Sie die ID des Items ein, das Sie nehmen möchten: ").strip()
                if not item_id:
                    self.zeige_ausgabe("Bitte geben Sie eine Item-ID ein.")
                    return
                self.zeige_ausgabe(self.game.nehmen(item_id))
            case "ablegen":
                item_id = input("Geben Sie die ID des Items ein, das Sie ablegen möchten: ").strip()
                if not item_id:
                    self.zeige_ausgabe("Bitte geben Sie eine Item-ID ein.")
                    return
                self.zeige_ausgabe(self.game.ablegen(item_id))
            case "benutzen":
                item_id = input("Geben Sie die ID des Items ein, das Sie benutzen möchten: ").strip()
                if not item_id:
                    self.zeige_ausgabe("Bitte geben Sie eine Item-ID ein.")
                    return
                self.zeige_ausgabe(self.game.benutzen(item_id))
            case "inventar":
                self.zeige_ausgabe(self.game.inventar_anzeigen())
            case "angreifen":
                self.zeige_ausgabe(self.game.angreifen())
            case "speichern":
                self.speichern()
            case "laden":
                self.laden()
            case "hilfe":
                self.zeige_ausgabe("Verfügbare Befehle:\n"
                                   "n - Gehe nach Norden\n"
                                   "s - Gehe nach Süden\n"
                                   "o - Gehe nach Osten\n"
                                   "w - Gehe nach Westen\n"
                                   "umsehen - Umsehen\n"
                                   "nehmen - Item nehmen\n"
                                   "ablegen - Item ablegen\n"
                                   "benutzen - Item benutzen\n"
                                   "inventar - Inventar anzeigen\n"
                                   "angreifen - Angreifen\n"
                                   "speichern - Spielstand speichern\n"
                                   "laden - Spielstand laden\n"
                                   "hilfe - Hilfe anzeigen\n"
                                   "quit - Spiel beenden")
            case "quit":
                self.spiel_laeuft = False
            # Der Platzhalter _ greift, wenn kein anderer Befehl passt.
            case _:
                print("Unbekannter Befehl. Bitte versuchen Sie es erneut.")

    def zeige_ausgabe(self, ausgabe: str) -> None:
        print(ausgabe)  # Gibt die Ausgabe an den Spieler aus
        

    def speichern(self) -> None:
        name = input("Name des Spielstands (Enter zum Abbrechen): ").strip()
        if not name:
            self.zeige_ausgabe("Speichern abgebrochen.")
            return
        try:
            pfad = self.save_repository.spielstand_pfad(self.speicherordner, name)
            if not self.save_repository.speichern(self.game, pfad):
                antwort = input(f"Spielstand '{pfad.stem}' existiert bereits. Überschreiben? (j/n): ").strip().lower()
                if antwort not in {"j", "ja"}:
                    self.zeige_ausgabe("Speichern abgebrochen.")
                    return
                self.save_repository.speichern(self.game, pfad, ueberschreiben=True)
            self.zeige_ausgabe(f"Spielstand '{pfad.stem}' erfolgreich gespeichert.")
        except ValueError as fehler:
            self.zeige_ausgabe(str(fehler))

    def laden(self) -> None:
        """Zeigt die vorhandenen Spielstände an und lädt die gewählte Nummer.

        >>> from unittest.mock import patch
        >>> from tempfile import TemporaryDirectory
        >>> from main import erstelle_testspiel
        >>> from save_game_repository import SaveGameRepository
        >>> with TemporaryDirectory() as ordner:
        ...     controller = GameController(erstelle_testspiel(), SaveGameRepository(), ordner)
        ...     with patch("builtins.input", return_value="Anfang"):
        ...         controller.verarbeite_befehl("speichern")
        ...     controller.game.spieler.hp = 3
        ...     with patch("builtins.input", return_value="Zwischenstand"):
        ...         controller.verarbeite_befehl("speichern")
        ...     with patch("builtins.input", return_value="1"):
        ...         controller.verarbeite_befehl("laden")
        ...     print(controller.game.spieler.hp)
        Spielstand 'Anfang' erfolgreich gespeichert.
        Spielstand 'Zwischenstand' erfolgreich gespeichert.
        Verfügbare Spielstände:
        1. Anfang
        2. Zwischenstand
        Spielstand 'Anfang' erfolgreich geladen.
        6
        """
        try:
            spielstaende = self.save_repository.liste_spielstaende(self.speicherordner)
            if not spielstaende:
                self.zeige_ausgabe("Es sind noch keine Spielstände vorhanden.")
                return
            self.zeige_ausgabe("Verfügbare Spielstände:")
            for nummer, pfad in enumerate(spielstaende, start=1):
                self.zeige_ausgabe(f"{nummer}. {pfad.stem}")

            auswahl = input("Nummer des Spielstands (Enter zum Abbrechen): ").strip()
            if not auswahl:
                self.zeige_ausgabe("Laden abgebrochen.")
                return
            try:
                nummer = int(auswahl)
            except ValueError:
                raise ValueError("Bitte gib eine gültige Nummer ein.") from None
            if not 1 <= nummer <= len(spielstaende):
                raise ValueError("Bitte gib eine gültige Nummer ein.")

            pfad = spielstaende[nummer - 1]
            self.game = self.save_repository.laden(pfad)
            self.zeige_ausgabe(f"Spielstand '{pfad.stem}' erfolgreich geladen.")
        except ValueError as fehler:
            self.zeige_ausgabe(str(fehler))


if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=True)
