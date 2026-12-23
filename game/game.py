from game.characters import Player
from game.world import GameWorld


class Game:

    def __init__(self, welt,spieler):
        self.welt = welt
        self.spieler = spieler

    @property
    def welt(self):
        return self._welt

    @welt.setter
    def welt(self, value):
        if not isinstance(value, GameWorld):
            raise ValueError("welt muss eine GameWorld sein.")
        if hasattr(self, "_spieler"):
            self._pruefe_spielzustand(value, self._spieler)
        self._welt = value

    @property
    def spieler(self):
        return self._spieler

    @spieler.setter
    def spieler(self, value):
        if not isinstance(value, Player):
            raise ValueError("spieler muss ein Player sein.")
        self._pruefe_spielzustand(self.welt, value)
        self._spieler = value

    @staticmethod
    def _pruefe_spielzustand(welt: GameWorld, spieler: Player) -> None:
        if welt.get_room(spieler.aktueller_raum_id) is None:
            raise ValueError("Der Spielerraum muss in der Spielwelt existieren.")
        inventar_ids = {item.item_id for item in spieler.inventar}
        for raum in welt.raeume.values():
            for item in raum.items:
                if item.item_id in inventar_ids:
                    raise ValueError(f"Item {item.item_id!r} liegt gleichzeitig im Raum und Inventar.")

    def __str__(self) -> str:
        return f"Game(welt={self.welt}, spieler={self.spieler})"

    def gehe(self, richtung: str) -> str:
        """Bewegt den Spieler in die angegebene Richtung, wenn ein Ausgang vorhanden ist.
        >>> from game.world import Exit, Room
        >>> ausgang = Exit("tor", "raum2", verschlossen=True)
        >>> raum = Room("raum1", "Start", "", {"norden": ausgang}, [], None)
        >>> ziel = Room("raum2", "Flur", "", {}, [], None)
        >>> welt = GameWorld({"raum1": raum, "raum2": ziel}, "raum1")
        >>> game = Game(welt, Player("Ada", 10, "raum1"))
        >>> game.gehe("norden")
        'Der Ausgang in Richtung norden ist verschlossen.'
        >>> game.spieler.aktueller_raum_id
        'raum1'
        >>> ausgang.verschlossen = False
        >>> game.gehe("norden")
        'Du gehst norden und befindest dich nun in Raum raum2.'
        >>> game.spieler.aktueller_raum_id
        'raum2'
        >>> Game(welt, Player("Ada", 10, "unbekannt"))
        Traceback (most recent call last):
        ...
        ValueError: Der Spielerraum muss in der Spielwelt existieren.
        """
        if self.spieler.ist_besiegt():
            return "Du bist besiegt und kannst dich nicht mehr bewegen."

        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        ausgang = raum.get_ausgang(richtung)

        if ausgang is None:
            return f"Es gibt keinen Ausgang in Richtung {richtung}."
        if not ausgang.ist_passierbar():
            return f"Der Ausgang in Richtung {richtung} ist verschlossen."
        if not self.spieler.bewegen(richtung, self.welt):
            return f"Du kannst nicht in Richtung {richtung} gehen."
        # Erst nach der Bewegung steht der Spieler im Zielraum.
        if self.pruefe_spielziel():
            return f"Du hast Raum {ausgang.ziel_raum_id} erreicht und gewonnen!"
        return f"Du gehst {richtung} und befindest dich nun in Raum {ausgang.ziel_raum_id}."

    def umsehen(self) -> str:
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        entdeckungen = []
        for richtung, ausgang in raum.ausgaenge.items():
            if ausgang.versteckt:
                for tuerseite in self.welt.finde_ausgaenge(ausgang.exit_id):
                    tuerseite.versteckt = False
                entdeckungen.append(f"Du entdeckst eine versteckte Tür in Richtung {richtung}!")
        return "\n".join([*entdeckungen, raum.gebe_beschreibung()])
        

    def nehmen(self,item_id: str) -> str:
        if self.spieler.ist_besiegt():
            return "Du bist besiegt und kannst nicht mehr handeln."
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        item = raum.item_finden(item_id)
        if item is None:
            return "Dieses Item ist nicht im Raum vorhanden."
        # Wenn das Inventar die Aufnahme ablehnt, bleibt das Item im Raum.
        if not self.spieler.item_nehmen(item):
            return "Das Item konnte nicht aufgenommen werden."

        raum.item_entfernen(item_id)
        return self._beende_zug(f"Du hast {item.name} aufgenommen.")

    def ablegen(self,item_id: str) -> str:
        if self.spieler.ist_besiegt():
            return "Du bist besiegt und kannst nicht mehr handeln."
        if self.spieler.item_finden(item_id) is None:
            return "Du besitzt dieses Item nicht."
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        if raum.item_finden(item_id) is not None:
            return "Ein Item mit dieser ID liegt bereits im Raum."
        # Das Item erst aus dem Inventar entfernen, wenn der Raum feststeht.
        item = self.spieler.item_ablegen(item_id)
        if item is None:
            return "Das Item konnte nicht abgelegt werden."
        raum.item_hinzufuegen(item)
        return self._beende_zug(f"Du hast {item.name} abgelegt.")

    def benutzen(self,item_id: str) -> str:
        if self.spieler.ist_besiegt():
            return "Du bist besiegt und kannst nicht mehr handeln."
        item = self.spieler.item_finden(item_id)
        if item is None:
            return "Du besitzt dieses Item nicht."
        # Jedes Item bestimmt über seine eigene benutze-Methode, was passiert.
        return self._beende_zug(item.benutze(self.spieler, self.welt))


    def inventar_anzeigen(self) -> str:
        return self.spieler.inventar_zeigen()  # Gibt das Inventar des Spielers zurück
        

    def pruefe_spielziel(self) -> bool:
        """Das Ziel ist erreicht, wenn der Spieler lebt und der Zielraum frei ist."""
        raum_id = self.spieler.get_aktueller_raum_id()
        ziel = self.welt.spielziel_raum_id
        if self.spieler.ist_besiegt() or ziel is None or raum_id != ziel:
            return False
        raum = self.welt.get_room(raum_id)
        return raum is not None and raum.enemy is None


    def angreifen(self) -> str:
        """Greift den Gegner an und lässt ihn zurückschlagen, solange er lebt.

        >>> from game.characters import Player, Enemy
        >>> from game.world import GameWorld, Room
        >>> gegner = Enemy("Wächter", 5, 2)
        >>> raum = Room("raum", "Raum", "Ein Raum.", {}, [], gegner)
        >>> welt = GameWorld({"raum": raum}, "raum")
        >>> spieler = Player("Ada", 10, "raum", schadens_wert=3)
        >>> game = Game(welt, spieler)
        >>> print(game.angreifen())
        Du hast Wächter angegriffen und 3 Schaden verursacht.
        Wächter greift zurück und verursacht 2 Schaden. Du hast noch 8 HP.
        >>> gegner.hp
        2
        >>> game.angreifen()
        'Du hast Wächter besiegt!'
        >>> raum.enemy is None and spieler.hp == 8
        True
        >>> game.angreifen()
        'Es gibt hier keinen Gegner.'
        """
        if self.spieler.ist_besiegt():
            return "Du bist besiegt und kannst nicht mehr angreifen."

        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."

        gegner = raum.enemy
        if gegner is None:
            return "Es gibt hier keinen Gegner."

        schaden = self.spieler.get_schaden_wert()
        gegner.schaden_erhalten(schaden)

        if gegner.ist_besiegt():
            raum.enemy = None
            return f"Du hast {gegner.name} besiegt!"

        return self._beende_zug(
            f"Du hast {gegner.name} angegriffen und {schaden} Schaden verursacht."
        )

    def _beende_zug(self, meldung: str) -> str:
        """Lässt einen lebenden Gegner nach der Aktion des Spielers einmal angreifen.

        Ein Raumwechsel ruft diese Methode bewusst nicht auf. Der Spieler hat
        dadurch nach dem Betreten eines Raums zuerst selbst einen Zug.

        >>> from game.characters import Player, Enemy
        >>> from game.items import Weapon
        >>> from game.world import GameWorld, Room, Exit
        >>> boss = Enemy("Boss", 4, 2, ist_boss=True)
        >>> schwert = Weapon("schwert", "Schwert", "Eine Klinge.", 3)
        >>> start = Room("start", "Start", "", {"osten": Exit("tor", "ziel")}, [], None)
        >>> ziel = Room("ziel", "Ziel", "", {"westen": Exit("tor", "start")}, [schwert], boss)
        >>> game = Game(GameWorld({"start": start, "ziel": ziel}, "start", "ziel"),
        ...             Player("Ada", 10, "start"))
        >>> game.gehe("osten")
        'Du gehst osten und befindest dich nun in Raum ziel.'
        >>> (game.spieler.hp, game.pruefe_spielziel())
        (10, False)
        >>> print(game.nehmen("schwert"))
        Du hast Schwert aufgenommen.
        Boss greift zurück und verursacht 2 Schaden. Du hast noch 8 HP.
        >>> _ = game.umsehen()
        >>> _ = game.inventar_anzeigen()
        >>> game.spieler.hp
        8
        >>> print(game.benutzen("schwert"))
        Du rüstest Schwert aus.
        Boss greift zurück und verursacht 2 Schaden. Du hast noch 6 HP.
        >>> game.angreifen()
        'Du hast Boss besiegt!'
        >>> (game.spieler.hp, game.pruefe_spielziel(), ziel.enemy is None)
        (6, True, True)
        >>> game.spieler.hp = 0
        >>> game.pruefe_spielziel()
        False
        >>> game.gehe("westen")
        'Du bist besiegt und kannst dich nicht mehr bewegen.'
        """
        raum = self.welt.get_room(self.spieler.get_aktueller_raum_id())
        if raum is None or raum.enemy is None:
            return meldung
        gegner = raum.enemy
        if gegner.ist_besiegt() or self.spieler.ist_besiegt():
            return meldung

        gegner_schaden = gegner.angreifen(self.spieler)
        meldung += (
            f"\n{gegner.name} greift zurück und verursacht {gegner_schaden} Schaden. "
            f"Du hast noch {self.spieler.hp} HP."
        )
        if self.spieler.ist_besiegt():
            meldung += "\nDu wurdest besiegt!"
        return meldung

if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=True)
