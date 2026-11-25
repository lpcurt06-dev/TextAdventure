import os
import json

from Text_Adventure.game.game import Game


class SaveGameRepository:
    def __init__(self):
        self.save_games = {}

    def __str__(self) -> str:
        return f"SaveGameRepository(save_games={self.save_games})"

def speichern(self, game, pfad: str) -> bool:
    """Speichert den aktuellen Spielstand in der angegebenen Datei."""
    os.makedirs("daten", exist_ok=True) #Erstellt das Verzeichnis "daten", falls es nicht existiert
    if not os.path.exists(pfad):
        game_data = {
            "welt": game.welt.to_dict(),        #Umwandelt die Welt in ein Dictionary, um sie als JSON zu speichern
            "spieler": game.spieler.to_dict()   #Umwandelt den Spieler in ein Dictionary, um ihn als JSON zu speichern
        }
        with open(pfad, "w", encoding="utf-8") as datei:                #Datei im Schreibmodus öffnen und UTF-8-Kodierung verwenden
            json.dump(game_data, datei, indent=4, ensure_ascii=False)   #Inhalt des Spielstands als JSON in die Datei schreiben, mit Einrückung und ohne ASCII-Escape-Zeichen
        return True
    return False

    def laden(self,pfad: str,welt) -> Game:
        """Lädt den Spielstand aus der angegebenen Datei."""
