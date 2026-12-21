from pathlib import Path

from game.characters import Player
from game.world import WorldRepository
from game.game import Game
from game.game_controller import GameController
from save_game_repository import SaveGameRepository


def erstelle_testspiel() -> Game:
    # Die ursprüngliche Welt separat aus der JSON-Datei laden.
    welt_pfad = Path(__file__).resolve().parent / "savegames" / "welten" / "testwelt.json"
    welt = WorldRepository(welt_pfad).lade_welt()

    # Spieler mit 6 von 10 Lebenspunkten erstellen
    spieler = Player(
        name="Testspieler",
        max_hp=10,
        aktueller_raum_id=welt.start_raum_id,
        hp=6
    )

    return Game(welt, spieler)


if __name__ == "__main__":
    try:
        spiel = erstelle_testspiel()
    except ValueError as fehler:
        print(fehler)
    else:
        controller = GameController(spiel, SaveGameRepository())

        print(spiel.spieler)
        print(spiel.umsehen())

        controller.start_game()
        spiel = controller.game
