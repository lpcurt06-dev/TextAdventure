import sys
from pathlib import Path

from game.characters import Player
from game.world import WorldRepository
from game.game import Game
from game.game_controller import GameController
from save_game_repository import SaveGameRepository


def erstelle_hauptspiel() -> Game:
    welt_pfad = Path(__file__).resolve().parent / "savegames" / "welten" / "hauptwelt.json"
    welt = WorldRepository(welt_pfad).lade_welt()
    spieler = Player("Gefangener", 20, welt.start_raum_id, hp=14)
    return Game(welt, spieler)


if __name__ == "__main__":
    # Die Rahmen und Runen benötigen auch bei umgeleiteter Windows-Ausgabe UTF-8.
    for datenstrom in (sys.stdin, sys.stdout):
        if hasattr(datenstrom, "reconfigure"):
            datenstrom.reconfigure(encoding="utf-8")
    controller = GameController(None, SaveGameRepository())
    controller.hauptmenue(erstelle_hauptspiel)
