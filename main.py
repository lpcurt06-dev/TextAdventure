from game.characters import Player, Enemy
from game.items import Key, HealingPotion, Weapon, Armor
from game.world import GameWorld, Room, Exit
from game.game import Game
from game.game_controller import GameController
from save_game_repository import SaveGameRepository


def erstelle_testspiel() -> Game:

    # Gegenstände erstellen
    schluessel = Key(
        "schluessel", "Torschlüssel", "Öffnet das Gitter.", "gitter"
    )

    heiltrank = HealingPotion(
        "trank", "Heiltrank", "Heilt 4 HP.", 4
    )

    schwert = Weapon(
        "schwert", "Schwert", "Eine einfache Klinge.", 4
    )

    ruestung = Armor(
        "ruestung", "Rüstung", "Schützt vor Schaden.", 2
    )

    axt = Weapon(
        "axt", "Axt", "Eine schwere Axt.", 6
    )

    # Gegner erstellen
    waechter = Enemy("Wächter", max_hp=8, schaden=3)

    # Räume erstellen
    zelle = Room(
        raum_id="zelle",
        name="Zelle",
        beschreibung="Eine dunkle Gefängniszelle.",
        ausgaenge={
            "osten": Exit("gitter", "flur", verschlossen=True)
        },
        items=[schluessel, heiltrank, schwert, ruestung],
        enemy=None
    )

    flur = Room(
        raum_id="flur",
        name="Flur",
        beschreibung="Ein schmaler Gang mit einem Wächter.",
        ausgaenge={
            "westen": Exit("gitter", "zelle", verschlossen=True),
            "norden": Exit("hoftor", "hof")
        },
        items=[axt],
        enemy=waechter
    )

    hof = Room(
        raum_id="hof",
        name="Innenhof",
        beschreibung="Du hast den Ausgang erreicht.",
        ausgaenge={
            "sueden": Exit("hoftor", "flur")
        },
        items=[],
        enemy=None
    )

    # Spielwelt erstellen
    welt = GameWorld(
        raeume={
            "zelle": zelle,
            "flur": flur,
            "hof": hof
        },
        start_raum_id="zelle",
        spielziel_raum_id="hof"
    )

    # Spieler mit 6 von 10 Lebenspunkten erstellen
    spieler = Player(
        name="Testspieler",
        max_hp=10,
        aktueller_raum_id="zelle",
        hp=6
    )

    return Game(welt, spieler)


if __name__ == "__main__":
    spiel = erstelle_testspiel()
    controller = GameController(spiel, SaveGameRepository())

    print(spiel.spieler)
    print(spiel.umsehen())

    controller.start_game()