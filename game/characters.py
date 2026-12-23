"""Spielfigur und Gegner des Textadventures."""

from __future__ import annotations

from typing import TYPE_CHECKING

from game.items import (
    Item,
    item_aus_dict,
    pruefe_text,
    pruefe_wahrheitswert,
    pruefe_zahl,
)

if TYPE_CHECKING:
    from game.items import Armor, Equipment, Weapon
    from game.world import GameWorld


class Figur:
    """Gemeinsame Oberklasse für alles, was Lebenspunkte hat.

    ``Player`` und ``Enemy`` erben Name, Lebenspunkte, ``ist_besiegt()`` und
    ``schaden_erhalten()``. Die Werte sind Properties; ungültige Zuweisungen
    werden abgelehnt (A2).

    >>> figur = Figur("Ada", 10)
    >>> figur.schaden_erhalten(4)
    6
    >>> figur.schaden_erhalten(20)
    0
    >>> figur.ist_besiegt()
    True
    >>> figur.hp = -5
    Traceback (most recent call last):
    ...
    ValueError: hp muss eine ganze Zahl ab 0 sein.
    >>> figur.hp = 11
    Traceback (most recent call last):
    ...
    ValueError: hp darf max_hp nicht überschreiten.
    >>> Figur("Ada", 0)
    Traceback (most recent call last):
    ...
    ValueError: max_hp muss eine ganze Zahl ab 1 sein.
    """

    def __init__(self, name: str, max_hp: int, hp: int | None = None) -> None:
        self.name = name
        self._max_hp = pruefe_zahl(max_hp, "max_hp", 1)
        self.hp = self._max_hp if hp is None else hp

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, wert: str) -> None:
        self._name = pruefe_text(wert, "name")

    @property
    def max_hp(self) -> int:
        return self._max_hp

    @property
    def hp(self) -> int:
        return self._hp

    @hp.setter
    def hp(self, wert: int) -> None:
        pruefe_zahl(wert, "hp")
        if wert > self._max_hp:
            raise ValueError("hp darf max_hp nicht überschreiten.")
        self._hp = wert

    def __str__(self) -> str:
        return f"{self.name}: {self.hp}/{self.max_hp} Lebenspunkte"

    def ist_besiegt(self) -> bool:
        """True, sobald die Lebenspunkte auf 0 gefallen sind."""
        return self.hp == 0

    def schaden_erhalten(self, wert: int) -> int:
        """Zieht Schaden ab (nie unter 0) und gibt die verbleibenden HP zurück."""
        pruefe_zahl(wert, "wert")
        self.hp = max(0, self.hp - wert)
        return self.hp


class Player(Figur):
    """Verwaltet Position, Lebenspunkte, Inventar und Ausrüstung.

    >>> figur = Player("Ada", 10, "zelle", hp=6)
    >>> figur.heilen(8)
    4
    >>> figur.schaden_erhalten(3)
    7
    >>> str(figur)
    'Ada: 7/10 Lebenspunkte, Raum zelle'
    >>> figur.aktueller_raum_id = "unbekannt"  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ...
    AttributeError:
    >>> figur.aktueller_raum_id
    'zelle'
    >>> figur.inventar.append("kein Item")
    Traceback (most recent call last):
    ...
    AttributeError: 'tuple' object has no attribute 'append'
    >>> Player("Ada", 10, "zelle", waffe="Schwert")
    Traceback (most recent call last):
    ...
    ValueError: waffe muss eine Waffe sein.
    """

    def __init__(
        self,
        name: str,
        max_hp: int,
        aktueller_raum_id: str,
        hp: int | None = None,
        inventar: list[Item] | None = None,
        *,
        schadens_wert: int = 1,
        waffe: Weapon | None = None,
        ruestung: Armor | None = None,
    ) -> None:
        super().__init__(name, max_hp, hp)
        self._aktueller_raum_id = pruefe_text(aktueller_raum_id, "aktueller_raum_id")
        self.schadens_wert = schadens_wert

        if inventar is not None and not isinstance(inventar, list):
            raise ValueError("inventar muss eine Liste von Gegenständen sein.")
        self._inventar: list[Item] = []
        for item in inventar or []:
            if not self.item_nehmen(item):
                raise ValueError(f"Doppelte item_id im Inventar: {item.item_id!r}.")

        self._waffe: Weapon | None = None
        self._ruestung: Armor | None = None
        if waffe is not None:
            if not isinstance(waffe, Item) or waffe.platz != "waffe":
                raise ValueError("waffe muss eine Waffe sein.")
            self._wieder_ausruesten(waffe.item_id, "waffe")
        if ruestung is not None:
            if not isinstance(ruestung, Item) or ruestung.platz != "ruestung":
                raise ValueError("ruestung muss eine Rüstung sein.")
            self._wieder_ausruesten(ruestung.item_id, "ruestung")

    def __str__(self) -> str:
        return f"{super().__str__()}, Raum {self.aktueller_raum_id}"

    # --- Properties (A2) ---------------------------------------------------

    @property
    def aktueller_raum_id(self) -> str:
        """Die Position kann nur über eine geprüfte Bewegung geändert werden."""
        return self._aktueller_raum_id

    @property
    def schadens_wert(self) -> int:
        """Grundschaden ohne Waffe."""
        return self._schadens_wert

    @schadens_wert.setter
    def schadens_wert(self, wert: int) -> None:
        self._schadens_wert = pruefe_zahl(wert, "schadens_wert", 1)

    @property
    def inventar(self) -> tuple[Item, ...]:
        """Nur lesbar; Änderungen laufen über item_nehmen/item_ablegen."""
        return tuple(self._inventar)

    @property
    def waffe(self) -> Weapon | None:
        return self._waffe

    @waffe.setter
    def waffe(self, item: Weapon | None) -> None:
        self._waffe = self._pruefe_ausruestung(item, "waffe")

    @property
    def ruestung(self) -> Armor | None:
        return self._ruestung

    @ruestung.setter
    def ruestung(self, item: Armor | None) -> None:
        self._ruestung = self._pruefe_ausruestung(item, "ruestung")

    def _pruefe_ausruestung(self, item: Item | None, platz: str) -> Item | None:
        """Ausrüstung muss im Inventar liegen und auf den Platz passen."""
        if item is None:
            return None
        if not isinstance(item, Item) or self.item_finden(item.item_id) is not item:
            raise ValueError("Ausrüstung muss im Inventar liegen.")
        if item.platz != platz:
            raise ValueError(f"{item.name} passt nicht auf den Platz {platz}.")
        return item

    # --- Bewegung -----------------------------------------------------------

    def get_aktueller_raum_id(self) -> str:
        return self.aktueller_raum_id

    def bewegen(self, richtung: str, welt: GameWorld) -> bool:
        """Bewegt die Figur nur durch einen passierbaren Ausgang.

        >>> from game.world import Exit, GameWorld, Room
        >>> gang = Exit("gang", "flur")
        >>> gitter = Exit("gitter", "hof", verschlossen=True)
        >>> zelle = Room("zelle", "Zelle", "Eng.", {"osten": gang, "norden": gitter}, [], None)
        >>> flur = Room("flur", "Flur", "Lang.", {}, [], None)
        >>> hof = Room("hof", "Hof", "Weit.", {}, [], None)
        >>> welt = GameWorld({"zelle": zelle, "flur": flur, "hof": hof}, "zelle")
        >>> figur = Player("Ada", 10, "zelle")
        >>> (figur.bewegen("westen", welt), figur.bewegen("norden", welt))
        (False, False)
        >>> figur.aktueller_raum_id
        'zelle'
        >>> figur.bewegen("osten", welt)
        True
        >>> figur.aktueller_raum_id
        'flur'
        """
        if self.ist_besiegt() or not isinstance(richtung, str) or not richtung.strip():
            return False
        raum = welt.get_room(self.aktueller_raum_id)
        if raum is None:
            return False
        ausgang = raum.get_ausgang(richtung)
        if ausgang is None or not ausgang.ist_passierbar():
            return False
        if welt.get_room(ausgang.ziel_raum_id) is None:
            return False
        self._aktueller_raum_id = ausgang.ziel_raum_id
        return True

    # --- Inventar -----------------------------------------------------------

    def item_finden(self, item_id: str) -> Item | None:
        return next((item for item in self._inventar if item.item_id == item_id), None)

    def item_nehmen(self, item: Item) -> bool:
        """Nimmt ein Item auf; doppelte IDs werden abgelehnt.

        >>> figur = Player("Ada", 10, "zelle")
        >>> from game.items import GenericItem
        >>> stein = GenericItem("stein", "Stein", "Grau.")
        >>> (figur.item_nehmen(stein), figur.item_nehmen(stein))
        (True, False)
        >>> figur.item_nehmen("kein Item")
        Traceback (most recent call last):
        ...
        ValueError: Nur Gegenstände können ins Inventar aufgenommen werden.
        """
        if not isinstance(item, Item):
            raise ValueError("Nur Gegenstände können ins Inventar aufgenommen werden.")
        if self.item_finden(item.item_id) is not None:
            return False
        self._inventar.append(item)
        return True

    def item_ablegen(self, item_id: str) -> Item | None:
        """Entfernt ein Item; war es ausgerüstet, wird der Platz frei."""
        item = self.item_finden(item_id)
        if item is None:
            return None
        if self.waffe is item:
            self.waffe = None
        if self.ruestung is item:
            self.ruestung = None
        self._inventar.remove(item)
        return item

    def inventar_zeigen(self) -> str:
        if not self._inventar:
            return "Dein Inventar ist leer."
        return "Du trägst: " + ", ".join(item.name for item in self._inventar)

    # --- Kampf und Heilung --------------------------------------------------

    def heilen(self, wert: int) -> int:
        """Heilt bis max_hp; eine besiegte Figur wird nicht wiederbelebt.

        >>> figur = Player("Ada", 10, "zelle", hp=0)
        >>> (figur.heilen(5), figur.hp)
        (0, 0)
        """
        pruefe_zahl(wert, "wert", 1)
        if self.ist_besiegt():
            return 0
        vorher = self.hp
        self.hp = min(self.max_hp, self.hp + wert)
        return self.hp - vorher

    def schaden_erhalten(self, wert: int) -> int:
        """Rüstung verringert den Schaden, ein Treffer kostet aber mindestens 1 HP.

        >>> from game.items import Armor
        >>> panzer = Armor("panzer", "Panzer", "Schwer.", 5)
        >>> figur = Player("Ada", 10, "zelle", inventar=[panzer], ruestung=panzer)
        >>> figur.schaden_erhalten(8)
        7
        >>> figur.schaden_erhalten(2)
        6
        >>> figur.schaden_erhalten(0)
        6
        """
        pruefe_zahl(wert, "wert")
        schutz = self.ruestung.schutz_wert if self.ruestung else 0
        if wert > 0:
            wert = max(1, wert - schutz)
        return super().schaden_erhalten(wert)

    def set_schaden(self, wert: int) -> int:
        """Setzt den Grundschaden und gibt den Gesamtschaden zurück."""
        self.schadens_wert = wert
        return self.get_schaden_wert()

    def get_schaden_wert(self) -> int:
        """Grundschaden plus Bonus der ausgerüsteten Waffe."""
        bonus = self.waffe.schadens_wert if self.waffe else 0
        return self.schadens_wert + bonus

    # --- Ausrüstung ---------------------------------------------------------

    def ausruestung_zum_tauschen(self, item: Item) -> Equipment | None:
        """Liefert die bisherige Ausrüstung, für deren Austausch eine Zusage nötig ist."""
        if not isinstance(item, Item) or item.platz is None or self.item_finden(item.item_id) is not item:
            return None
        bisher = getattr(self, item.platz)
        return bisher if bisher is not item else None

    def ausruesten(self, item: Item, *, ersetze: Equipment | None = None) -> bool:
        """Rüstet ein Inventar-Item aus und tauscht nur den bestätigten Gegenstand.

        >>> from game.items import GenericItem
        >>> figur = Player("Ada", 10, "zelle", inventar=[GenericItem("stein", "Stein", "Grau.")])
        >>> figur.ausruesten(figur.item_finden("stein"))
        False
        """
        if not isinstance(item, Item) or item.platz is None or self.item_finden(item.item_id) is not item:
            return False
        bisher = getattr(self, item.platz)
        if bisher is item:
            return True
        if bisher is not ersetze:
            return False
        setattr(self, item.platz, item)
        return True

    def _wieder_ausruesten(self, item_id: str, platz: str) -> None:
        """Rüstet ein gespeichertes Inventar-Item wieder auf seinem Platz aus."""
        item = self.item_finden(item_id)
        if item is None or item.platz != platz or not self.ausruesten(item):
            raise ValueError(f"Ausrüstung {item_id!r} passt nicht auf den Platz {platz}.")

    # --- Speichern (A5) -----------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "max_hp": self.max_hp,
            "hp": self.hp,
            "aktueller_raum_id": self.aktueller_raum_id,
            "schadens_wert": self.schadens_wert,
            "inventar": [item.to_dict() for item in self._inventar],
            "waffe_item_id": self.waffe.item_id if self.waffe else None,
            "ruestung_item_id": self.ruestung.item_id if self.ruestung else None,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> Player:
        """Stellt einen Spieler samt Inventar und Ausrüstung wieder her.

        >>> import json
        >>> from game.items import Armor, HealingPotion, Weapon
        >>> schwert = Weapon("schwert", "Schwert", "Eine Klinge.", 3)
        >>> panzer = Armor("panzer", "Panzer", "Ein Brustpanzer.", 2)
        >>> trank = HealingPotion("trank", "Heiltrank", "Heilt.", 4)
        >>> figur = Player("Ada", 10, "zelle", hp=3, inventar=[schwert, panzer, trank],
        ...                waffe=schwert, ruestung=panzer)
        >>> text = json.dumps(figur.to_dict(), ensure_ascii=False)
        >>> kopie = Player.from_dict(json.loads(text))
        >>> kopie.to_dict() == figur.to_dict()
        True
        >>> kopie.waffe is kopie.item_finden("schwert")
        True
        >>> kopie.get_schaden_wert()
        4
        >>> kopie.item_ablegen("schwert").name
        'Schwert'
        >>> (kopie.waffe, kopie.get_schaden_wert())
        (None, 1)

        Fehlerhafte Spielstände werden abgelehnt:

        >>> daten = figur.to_dict()
        >>> daten["waffe_item_id"] = "trank"
        >>> Player.from_dict(daten)
        Traceback (most recent call last):
        ...
        ValueError: Ausrüstung 'trank' passt nicht auf den Platz waffe.
        >>> del daten["hp"]
        >>> Player.from_dict(daten)
        Traceback (most recent call last):
        ...
        ValueError: Spielstand ohne hp ist unvollständig.
        """
        if not isinstance(daten, dict):
            raise ValueError("Spielerdaten müssen ein Objekt sein.")
        inventar_daten = daten.get("inventar")
        if not isinstance(inventar_daten, list):
            raise ValueError("inventar muss eine Liste sein.")
        if "hp" not in daten:
            raise ValueError("Spielstand ohne hp ist unvollständig.")
        pruefe_zahl(daten["hp"], "hp")
        inventar = [item_aus_dict(item) for item in inventar_daten]
        spieler = cls(
            daten.get("name"),
            daten.get("max_hp"),
            daten.get("aktueller_raum_id"),
            daten.get("hp"),
            inventar,
            schadens_wert=daten.get("schadens_wert", 1),
        )
        if daten.get("waffe_item_id") is not None:
            spieler._wieder_ausruesten(daten["waffe_item_id"], "waffe")
        if daten.get("ruestung_item_id") is not None:
            spieler._wieder_ausruesten(daten["ruestung_item_id"], "ruestung")
        return spieler


class Enemy(Figur):
    """Ein Gegner mit Lebenspunkten und festem Angriffsschaden.

    ``enemy_id`` verknüpft den Gegner mit Weltdatei und Spielstand,
    ``ist_boss`` markiert den Endgegner für die Siegbedingung.

    >>> gegner = Enemy("Wächter", 5, 3, enemy_id="waechter", ist_boss=True)
    >>> gegner.schaden_erhalten(7)
    0
    >>> (gegner.ist_besiegt(), gegner.ist_boss)
    (True, True)
    >>> gegner.angreifen(Player("Ada", 10, "zelle"))
    0
    >>> Enemy("Großer Wächter", 5, 1).enemy_id
    'großer_wächter'
    >>> Enemy("Wächter", 5, 0)
    Traceback (most recent call last):
    ...
    ValueError: schaden muss eine ganze Zahl ab 1 sein.
    """

    def __init__(
        self,
        name: str,
        max_hp: int,
        schaden: int,
        hp: int | None = None,
        *,
        enemy_id: str | None = None,
        ist_boss: bool = False,
    ) -> None:
        super().__init__(name, max_hp, hp)
        # Ohne eigene ID wird sie aus dem Namen abgeleitet ("Großer Wächter" -> "großer_wächter").
        if enemy_id is None:
            enemy_id = "_".join(self.name.lower().split())
        self._enemy_id = pruefe_text(enemy_id, "enemy_id")
        self._ist_boss = pruefe_wahrheitswert(ist_boss, "ist_boss")
        self.schaden = schaden

    @property
    def enemy_id(self) -> str:
        return self._enemy_id

    @property
    def ist_boss(self) -> bool:
        return self._ist_boss

    @property
    def schaden(self) -> int:
        return self._schaden

    @schaden.setter
    def schaden(self, wert: int) -> None:
        self._schaden = pruefe_zahl(wert, "schaden", 1)

    def __str__(self) -> str:
        return f"{super().__str__()}, {self.schaden} Schaden"

    def angreifen(self, spieler: Player) -> int:
        """Greift den Spieler an und gibt den tatsächlich verursachten Schaden zurück.

        >>> from game.items import Armor
        >>> panzer = Armor("panzer", "Panzer", "Ein Brustpanzer.", 2)
        >>> figur = Player("Ada", 10, "zelle", inventar=[panzer], ruestung=panzer)
        >>> Enemy("Wächter", 6, 4).angreifen(figur)
        2
        >>> figur.hp
        8
        """
        if self.ist_besiegt() or spieler.ist_besiegt():
            return 0
        vorher = spieler.hp
        spieler.schaden_erhalten(self.schaden)
        return vorher - spieler.hp

    def to_dict(self) -> dict:
        return {
            "enemy_id": self.enemy_id,
            "name": self.name,
            "max_hp": self.max_hp,
            "hp": self.hp,
            "schaden": self.schaden,
            "ist_boss": self.ist_boss,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> Enemy:
        """Stellt einen Gegner aus Weltdatei oder Spielstand wieder her.

        >>> import json
        >>> boss = Enemy("Kerkermeister", 60, 10, hp=17, ist_boss=True)
        >>> kopie = Enemy.from_dict(json.loads(json.dumps(boss.to_dict())))
        >>> (kopie.enemy_id, kopie.hp, kopie.ist_boss, kopie.schaden)
        ('kerkermeister', 17, True, 10)
        >>> daten = boss.to_dict()
        >>> del daten["hp"]
        >>> Enemy.from_dict(daten)
        Traceback (most recent call last):
        ...
        ValueError: Gegnerdaten ohne hp sind unvollständig.
        """
        if not isinstance(daten, dict):
            raise ValueError("Gegnerdaten müssen ein Objekt sein.")
        if "hp" not in daten:
            raise ValueError("Gegnerdaten ohne hp sind unvollständig.")
        pruefe_zahl(daten["hp"], "hp")
        return cls(
            daten.get("name"),
            daten.get("max_hp"),
            daten.get("schaden"),
            daten.get("hp"),
            enemy_id=daten.get("enemy_id"),
            ist_boss=daten.get("ist_boss", False),
        )


if __name__ == "__main__":
    import doctest
    from game import characters

    raise SystemExit(bool(doctest.testmod(characters).failed))
