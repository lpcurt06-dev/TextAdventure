"""Spielfigur und Gegner des Textadventures."""

from __future__ import annotations

from typing import TYPE_CHECKING

from items import Armor, Item, Weapon, item_aus_dict

if TYPE_CHECKING:
    from game.world import GameWorld


def _text(wert: str, feld: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise ValueError(f"{feld} muss ein nichtleerer Text sein.")
    return wert


def _zahl(wert: int, feld: str, minimum: int = 0) -> int:
    if type(wert) is not int or wert < minimum:
        raise ValueError(f"{feld} muss eine ganze Zahl ab {minimum} sein.")
    return wert


class Player:
    """Verwaltet Position, Lebenspunkte, Inventar und Ausrüstung.

    >>> figur = Player("Ada", 10, "zelle", hp=6)
    >>> figur.heilen(8)
    4
    >>> figur.schaden_erhalten(3)
    7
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
        self.name = _text(name, "name")
        self.max_hp = _zahl(max_hp, "max_hp", 1)
        self.hp = self.max_hp if hp is None else _zahl(hp, "hp")
        if self.hp > self.max_hp:
            raise ValueError("hp darf max_hp nicht überschreiten.")
        self.aktueller_raum_id = _text(aktueller_raum_id, "aktueller_raum_id")
        self.schadens_wert = _zahl(schadens_wert, "schadens_wert", 1)

        if inventar is not None and not isinstance(inventar, list):
            raise ValueError("inventar muss eine Liste von Gegenständen sein.")
        self.inventar: list[Item] = []
        for item in inventar or []:
            if not self.item_nehmen(item):
                raise ValueError(f"Doppelte item_id im Inventar: {item.item_id!r}.")

        self.waffe: Weapon | None = None
        self.ruestung: Armor | None = None
        if waffe is not None and not self.waffe_ausruesten(waffe):
            raise ValueError("Die ausgerüstete Waffe muss im Inventar liegen.")
        if ruestung is not None and not self.ruestung_ausruesten(ruestung):
            raise ValueError("Die ausgerüstete Rüstung muss im Inventar liegen.")

    def __str__(self) -> str:
        return (
            f"{self.name}: {self.hp}/{self.max_hp} Lebenspunkte, "
            f"Raum {self.aktueller_raum_id}"
        )

    def get_aktueller_raum_id(self) -> str:
        return self.aktueller_raum_id

    def bewegen(self, richtung: str, welt: GameWorld) -> bool:
        """Bewegt die Figur nur durch einen passierbaren Ausgang.

        >>> from game.world import Exit, GameWorld, Room
        >>> zelle = Room("zelle", "Zelle", "Eine Zelle.", {"osten": Exit("tuer", "flur")}, [], None)
        >>> flur = Room("flur", "Flur", "Ein Flur.", {}, [], None)
        >>> welt = GameWorld({"zelle": zelle, "flur": flur}, "zelle")
        >>> figur = Player("Ada", 10, "zelle")
        >>> figur.bewegen("osten", welt)
        True
        >>> figur.aktueller_raum_id
        'flur'
        """
        if not isinstance(richtung, str) or not richtung.strip():
            return False
        raum = welt.get_room(self.aktueller_raum_id)
        if raum is None:
            return False
        ausgang = raum.get_ausgang(richtung)
        if ausgang is None or not ausgang.ist_passierbar():
            return False
        if welt.get_room(ausgang.ziel_raum_id) is None:
            return False
        self.aktueller_raum_id = ausgang.ziel_raum_id
        return True

    def item_finden(self, item_id: str) -> Item | None:
        return next((item for item in self.inventar if item.item_id == item_id), None)

    def item_nehmen(self, item: Item) -> bool:
        """Nimmt ein Item auf; doppelte IDs werden abgelehnt."""
        if not isinstance(item, Item):
            raise ValueError("Nur Gegenstände können ins Inventar aufgenommen werden.")
        if self.item_finden(item.item_id) is not None:
            return False
        self.inventar.append(item)
        return True

    def item_ablegen(self, item_id: str) -> Item | None:
        item = self.item_finden(item_id)
        if item is None:
            return None
        self.inventar.remove(item)
        if self.waffe is item:
            self.waffe = None
        if self.ruestung is item:
            self.ruestung = None
        return item

    def inventar_zeigen(self) -> str:
        if not self.inventar:
            return "Dein Inventar ist leer."
        return "Du trägst: " + ", ".join(item.name for item in self.inventar)

    def heilen(self, wert: int) -> int:
        _zahl(wert, "wert", 1)
        vorher = self.hp
        self.hp = min(self.max_hp, self.hp + wert)
        return self.hp - vorher

    def schaden_erhalten(self, wert: int) -> int:
        """Wendet Rüstungsschutz an und gibt verbleibende HP zurück."""
        _zahl(wert, "wert")
        schutz = self.ruestung.schutz_wert if self.ruestung else 0
        self.hp = max(0, self.hp - max(0, wert - schutz))
        return self.hp

    def set_schaden(self, wert: int) -> int:
        self.schadens_wert = _zahl(wert, "schadens_wert", 1)
        return self.get_schaden_wert()

    def get_schaden(self) -> int:
        return self.get_schaden_wert()

    def get_schaden_wert(self) -> int:
        bonus = self.waffe.schadens_wert if self.waffe else 0
        return self.schadens_wert + bonus

    def waffe_ausruesten(self, waffe: Weapon) -> bool:
        if not isinstance(waffe, Weapon):
            raise ValueError("Eine Waffe wird benötigt.")
        if self.item_finden(waffe.item_id) is not waffe:
            return False
        self.waffe = waffe
        return True

    def ruestung_ausruesten(self, ruestung: Armor) -> bool:
        if not isinstance(ruestung, Armor):
            raise ValueError("Eine Rüstung wird benötigt.")
        if self.item_finden(ruestung.item_id) is not ruestung:
            return False
        self.ruestung = ruestung
        return True

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "max_hp": self.max_hp,
            "hp": self.hp,
            "aktueller_raum_id": self.aktueller_raum_id,
            "schadens_wert": self.schadens_wert,
            "inventar": [item.to_dict() for item in self.inventar],
            "waffe_item_id": self.waffe.item_id if self.waffe else None,
            "ruestung_item_id": self.ruestung.item_id if self.ruestung else None,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> Player:
        if not isinstance(daten, dict):
            raise ValueError("Spielerdaten müssen ein Objekt sein.")
        inventar_daten = daten.get("inventar")
        if not isinstance(inventar_daten, list):
            raise ValueError("inventar muss eine Liste sein.")
        inventar = [item_aus_dict(item) for item in inventar_daten]
        spieler = cls(
            daten.get("name"),
            daten.get("max_hp"),
            daten.get("aktueller_raum_id"),
            daten.get("hp"),
            inventar,
            schadens_wert=daten.get("schadens_wert", 1),
        )
        waffe_id = daten.get("waffe_item_id")
        if waffe_id is not None:
            waffe = spieler.item_finden(waffe_id)
            if not isinstance(waffe, Weapon) or not spieler.waffe_ausruesten(waffe):
                raise ValueError("Die gespeicherte Waffe fehlt im Inventar.")
        ruestung_id = daten.get("ruestung_item_id")
        if ruestung_id is not None:
            ruestung = spieler.item_finden(ruestung_id)
            if not isinstance(ruestung, Armor) or not spieler.ruestung_ausruesten(ruestung):
                raise ValueError("Die gespeicherte Rüstung fehlt im Inventar.")
        return spieler


class Enemy:
    """Ein Gegner mit Lebenspunkten und festem Angriffsschaden.

    >>> gegner = Enemy("Wächter", 5, 3)
    >>> gegner.schaden_erhalten(7)
    0
    >>> gegner.angreifen(Player("Ada", 10, "zelle"))
    0
    """

    def __init__(
        self, name: str, max_hp: int, schaden: int, hp: int | None = None
    ) -> None:
        self.name = _text(name, "name")
        self.max_hp = _zahl(max_hp, "max_hp", 1)
        self.schaden = _zahl(schaden, "schaden", 1)
        self.hp = self.max_hp if hp is None else _zahl(hp, "hp")
        if self.hp > self.max_hp:
            raise ValueError("hp darf max_hp nicht überschreiten.")

    def __str__(self) -> str:
        return f"{self.name}: {self.hp}/{self.max_hp} Lebenspunkte, {self.schaden} Schaden"

    def schaden_erhalten(self, wert: int) -> int:
        _zahl(wert, "wert")
        self.hp = max(0, self.hp - wert)
        return self.hp

    def angreifen(self, spieler: Player) -> int:
        if not isinstance(spieler, Player):
            raise ValueError("Ein Spieler wird benötigt.")
        if self.hp == 0 or spieler.hp == 0:
            return 0
        vorher = spieler.hp
        spieler.schaden_erhalten(self.schaden)
        return vorher - spieler.hp

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "max_hp": self.max_hp,
            "hp": self.hp,
            "schaden": self.schaden,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> Enemy:
        if not isinstance(daten, dict):
            raise ValueError("Gegnerdaten müssen ein Objekt sein.")
        return cls(
            daten.get("name"),
            daten.get("max_hp"),
            daten.get("schaden"),
            daten.get("hp"),
        )
