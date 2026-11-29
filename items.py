"""Gegenstände und ihre Wirkungen im Textadventure."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from characters import Player
    from game.world import GameWorld


def _text(wert: str, feld: str) -> str:
    if not isinstance(wert, str) or not wert.strip():
        raise ValueError(f"{feld} muss ein nichtleerer Text sein.")
    return wert


def _positive_zahl(wert: int, feld: str) -> int:
    if type(wert) is not int or wert <= 0:
        raise ValueError(f"{feld} muss eine positive ganze Zahl sein.")
    return wert


class Item(ABC):
    """Gemeinsame Schnittstelle aller benutzbaren Gegenstände."""

    typ = "item"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, verbrauchbar: bool = False
    ) -> None:
        self._item_id = _text(item_id, "item_id")
        self.name = _text(name, "name")
        self.beschreibung = _text(beschreibung, "beschreibung")
        if type(verbrauchbar) is not bool:
            raise ValueError("verbrauchbar muss ein Wahrheitswert sein.")
        self._verbrauchbar = verbrauchbar

    @property
    def item_id(self) -> str:
        return self._item_id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, wert: str) -> None:
        self._name = _text(wert, "name")

    @property
    def beschreibung(self) -> str:
        return self._beschreibung

    @beschreibung.setter
    def beschreibung(self, wert: str) -> None:
        self._beschreibung = _text(wert, "beschreibung")

    @property
    def verbrauchbar(self) -> bool:
        return self._verbrauchbar

    def __str__(self) -> str:
        return f"{self.name}: {self.beschreibung}"

    @abstractmethod
    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        """Wirkt auf Spieler oder Welt und liefert einen deutschen Text."""

    def to_dict(self) -> dict:
        return {
            "typ": self.typ,
            "item_id": self.item_id,
            "name": self.name,
            "beschreibung": self.beschreibung,
            "verbrauchbar": self.verbrauchbar,
        }


class Key(Item):
    """Öffnet genau den Ausgang mit der passenden ID."""

    typ = "key"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, oeffnet_exit_id: str
    ) -> None:
        super().__init__(item_id, name, beschreibung)
        self.oeffnet_exit_id = _text(oeffnet_exit_id, "oeffnet_exit_id")

    @property
    def oeffnet_exit_id(self) -> str:
        return self._oeffnet_exit_id

    @oeffnet_exit_id.setter
    def oeffnet_exit_id(self, wert: str) -> None:
        self._oeffnet_exit_id = _text(wert, "oeffnet_exit_id")

    def __str__(self) -> str:
        return f"{super().__str__()} (öffnet Ausgang {self.oeffnet_exit_id})"

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        if spieler.item_finden(self.item_id) is not self:
            return f"Du besitzt {self.name} nicht."
        raum = welt.get_room(spieler.get_aktueller_raum_id())
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        for ausgang in raum.ausgaenge.values():
            if ausgang.exit_id == self.oeffnet_exit_id:
                if not ausgang.verschlossen:
                    return "Dieser Ausgang ist bereits offen."
                if ausgang.oeffnen(self):
                    return f"Du öffnest den Ausgang mit {self.name}."
        return f"Hier passt {self.name} zu keinem Ausgang."

    def to_dict(self) -> dict:
        return {**super().to_dict(), "oeffnet_exit_id": self.oeffnet_exit_id}


class HealingPotion(Item):
    """Heilt Lebenspunkte und wird nur bei erfolgreicher Heilung verbraucht.

    >>> from characters import Player
    >>> trank = HealingPotion("trank", "Heiltrank", "Heilt.", 3)
    >>> figur = Player("Ada", 10, "zelle", hp=5, inventar=[trank])
    >>> trank.benutze(figur, None)
    'Du benutzt Heiltrank und erhältst 3 Lebenspunkte zurück.'
    >>> (figur.hp, figur.item_finden("trank"))
    (8, None)
    """

    typ = "healing_potion"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, heil_wert: int
    ) -> None:
        super().__init__(item_id, name, beschreibung, verbrauchbar=True)
        self.heil_wert = _positive_zahl(heil_wert, "heil_wert")

    @property
    def heil_wert(self) -> int:
        return self._heil_wert

    @heil_wert.setter
    def heil_wert(self, wert: int) -> None:
        self._heil_wert = _positive_zahl(wert, "heil_wert")

    def __str__(self) -> str:
        return f"{super().__str__()} (heilt {self.heil_wert} HP)"

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        if spieler.item_finden(self.item_id) is not self:
            return f"Du besitzt {self.name} nicht."
        geheilt = spieler.heilen(self.heil_wert)
        if geheilt == 0:
            return "Deine Lebenspunkte sind bereits voll."
        # Game.benutzen() erwartet nur einen Text. Deshalb verbraucht sich
        # der Trank hier selbst, nachdem die Heilung erfolgreich war.
        spieler.item_ablegen(self.item_id)
        return f"Du benutzt {self.name} und erhältst {geheilt} Lebenspunkte zurück."

    def to_dict(self) -> dict:
        return {**super().to_dict(), "heil_wert": self.heil_wert}


class Weapon(Item):
    """Eine ausrüstbare Waffe; mehrmalige Benutzung stapelt keinen Schaden."""

    typ = "weapon"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, schadens_wert: int
    ) -> None:
        super().__init__(item_id, name, beschreibung)
        self.schadens_wert = _positive_zahl(schadens_wert, "schadens_wert")

    @property
    def schadens_wert(self) -> int:
        return self._schadens_wert

    @schadens_wert.setter
    def schadens_wert(self, wert: int) -> None:
        self._schadens_wert = _positive_zahl(wert, "schadens_wert")

    def __str__(self) -> str:
        return f"{super().__str__()} (Schaden +{self.schadens_wert})"

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        if not spieler.waffe_ausruesten(self):
            return f"Du besitzt {self.name} nicht."
        return f"Du rüstest {self.name} aus."

    def to_dict(self) -> dict:
        return {**super().to_dict(), "schadens_wert": self.schadens_wert}


class Armor(Item):
    """Eine ausrüstbare Rüstung, die eingehenden Schaden verringert."""

    typ = "armor"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, schutz_wert: int
    ) -> None:
        super().__init__(item_id, name, beschreibung)
        self.schutz_wert = _positive_zahl(schutz_wert, "schutz_wert")

    @property
    def schutz_wert(self) -> int:
        return self._schutz_wert

    @schutz_wert.setter
    def schutz_wert(self, wert: int) -> None:
        self._schutz_wert = _positive_zahl(wert, "schutz_wert")

    def __str__(self) -> str:
        return f"{super().__str__()} (Schutz {self.schutz_wert})"

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        if not spieler.ruestung_ausruesten(self):
            return f"Du besitzt {self.name} nicht."
        return f"Du rüstest {self.name} aus."

    def to_dict(self) -> dict:
        return {**super().to_dict(), "schutz_wert": self.schutz_wert}


_ITEM_TYPEN = {
    Key.typ: Key,
    HealingPotion.typ: HealingPotion,
    Weapon.typ: Weapon,
    Armor.typ: Armor,
}


def item_aus_dict(daten: dict) -> Item:
    """Rekonstruiert einen Gegenstand aus dem gemeinsamen Speicherformat.

    Weitere Itemarten werden hier registriert, wenn sie hinzukommen.
    """
    if not isinstance(daten, dict):
        raise ValueError("Gegenstandsdaten müssen ein Objekt sein.")
    typ = daten.get("typ")
    if not isinstance(typ, str):
        raise ValueError("Gegenstandstyp muss ein Text sein.")
    klasse = _ITEM_TYPEN.get(typ)
    if klasse is None:
        raise ValueError(f"Unbekannter Gegenstandstyp: {typ!r}.")
    basis = (daten.get("item_id"), daten.get("name"), daten.get("beschreibung"))
    zusatzfeld = {
        Key.typ: "oeffnet_exit_id",
        HealingPotion.typ: "heil_wert",
        Weapon.typ: "schadens_wert",
        Armor.typ: "schutz_wert",
    }[typ]
    item = klasse(*basis, daten.get(zusatzfeld))
    # Weltdateien dürfen das aus dem Typ ableitbare Feld weglassen.
    verbrauchbar = daten.get("verbrauchbar", item.verbrauchbar)
    if type(verbrauchbar) is not bool or verbrauchbar is not item.verbrauchbar:
        raise ValueError("Der Verbrauchsstatus passt nicht zum Gegenstandstyp.")
    return item
