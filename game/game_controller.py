
class GameController:

    def __init__(self, game, save_repository):
        self.game = game
        self.save_repository = save_repository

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

        while self.spiel_laeuft:
            befehl = self.lese_befehle()
            self.verarbeite_befehl(befehl)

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
    >>> controller.verarbeite_befehl("n")
    >>> controller.game.gehe.assert_called_once_with("norden")

    >>> controller = GameController(None, None)
    >>> controller.game = Mock()
    >>> controller.verarbeite_befehl("inventar")
    >>> controller.game.inventar_anzeigen.assert_called_once()

    >>> controller = GameController(None, None)
    >>> controller.game = Mock()
    >>> with patch("builtins.input", return_value="Schluessel"):
    ...     controller.verarbeite_befehl("nehmen")
    >>> controller.game.nehmen.assert_called_once_with("Schluessel")

    >>> controller = GameController(None, None)
    >>> controller.verarbeite_befehl("xyz")
    "Unbekannter Befehl. Bitte versuchen Sie es erneut."
    """
        match befehl.lower():
            case "n": 
                self.game.gehe("norden")
            case "s":
                self.game.gehe("sueden")
            case "o":
                self.game.gehe("osten")
            case "w":
                self.game.gehe("westen")
            case "umsehen":
                self.game.umsehen()
            case "nehmen":
                item_id = input("Geben Sie die ID des Items ein, das Sie nehmen möchten: ")
                self.game.nehmen(item_id)
            case "ablegen":
                item_id = input("Geben Sie die ID des Items ein, das Sie ablegen möchten: ")
                self.game.ablegen(item_id)
            case "benutzen":
                item_id = input("Geben Sie die ID des Items ein, das Sie benutzen möchten: ")
                self.game.benutzen(item_id)
            case "inventar":
                self.game.inventar_anzeigen()   
            case "quit":
                self.spiel_laeuft = False
            case "_":
                print("Unbekannter Befehl. Bitte versuchen Sie es erneut.")

    def zeige_ausgabe(self, ausgabe: str) -> None:
        print(ausgabe)  # Gibt die Ausgabe an den Spieler aus
        

    def speichern(self) -> None:
        return self.save_repository.speichern() # Speichert den aktuellen Spielstand in der Datenbank

    def laden(self) -> None:
        return self.save_repository.laden()  # Lädt den Spielstand aus der Datenbank


if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=True)