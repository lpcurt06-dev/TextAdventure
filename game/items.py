"""Gegenstände und ihre Wirkungen im Textadventure."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game.characters import Player
    from game.world import GameWorld


# --- Prüfregeln (A2) --------------------------------------------------------
# Jede Funktion gibt den Wert unverändert zurück, wenn er gültig ist, und wirft
# sonst einen ValueError mit deutscher Meldung. characters.py importiert sie
# von hier, damit jede Regel nur an einer Stelle steht.


def pruefe_text(wert: str, feld: str) -> str:
    """Erlaubt nur nichtleeren Text.

    >>> pruefe_text("Ada", "name")
    'Ada'
    >>> pruefe_text("   ", "name")
    Traceback (most recent call last):
    ...
    ValueError: name muss ein nichtleerer Text sein.
    """
    if not isinstance(wert, str) or not wert.strip():
        raise ValueError(f"{feld} muss ein nichtleerer Text sein.")
    return wert


def pruefe_zahl(wert: int, feld: str, minimum: int = 0) -> int:
    """Erlaubt nur ganze Zahlen ab ``minimum`` (``True``/``False`` zählen nicht).

    >>> pruefe_zahl(3, "hp")
    3
    >>> pruefe_zahl(0, "heil_wert", 1)
    Traceback (most recent call last):
    ...
    ValueError: heil_wert muss eine ganze Zahl ab 1 sein.
    >>> pruefe_zahl(True, "hp")
    Traceback (most recent call last):
    ...
    ValueError: hp muss eine ganze Zahl ab 0 sein.
    """
    if type(wert) is not int or wert < minimum:
        raise ValueError(f"{feld} muss eine ganze Zahl ab {minimum} sein.")
    return wert


def pruefe_wahrheitswert(wert: bool, feld: str) -> bool:
    """Erlaubt nur ``True`` oder ``False``.

    >>> pruefe_wahrheitswert(False, "ist_boss")
    False
    >>> pruefe_wahrheitswert("ja", "ist_boss")
    Traceback (most recent call last):
    ...
    ValueError: ist_boss muss ein Wahrheitswert sein.
    """
    if type(wert) is not bool:
        raise ValueError(f"{feld} muss ein Wahrheitswert sein.")
    return wert


class Item(ABC):
    """Gemeinsame Schnittstelle aller benutzbaren Gegenstände.

    Jede Unterklasse legt ``typ`` (Name in der JSON-Datei) und ``zusatzfeld``
    (ihr eigenes Feld für ``from_dict``) fest und überschreibt ``benutze``.
    Damit sie geladen werden kann, steht sie außerdem in ``ITEM_TYPEN`` am
    Ende dieser Datei.

    >>> stein = GenericItem("stein", "Stein", "Ein grauer Stein.")
    >>> (str(stein), stein.platz)
    ('Stein: Ein grauer Stein.', None)
    >>> stein.name = ""
    Traceback (most recent call last):
    ...
    ValueError: name muss ein nichtleerer Text sein.
    """

    typ = "item"
    zusatzfeld: str | None = None
    # Ausrüstungsplatz ("waffe" oder "ruestung"); normale Gegenstände haben keinen.
    platz: str | None = None

    def __init__(
        self, item_id: str, name: str, beschreibung: str, verbrauchbar: bool = False
    ) -> None:
        self._item_id = pruefe_text(item_id, "item_id")
        self.name = name
        self.beschreibung = beschreibung
        self._verbrauchbar = pruefe_wahrheitswert(verbrauchbar, "verbrauchbar")

    @property
    def item_id(self) -> str:
        return self._item_id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, wert: str) -> None:
        self._name = pruefe_text(wert, "name")

    @property
    def beschreibung(self) -> str:
        return self._beschreibung

    @beschreibung.setter
    def beschreibung(self, wert: str) -> None:
        self._beschreibung = pruefe_text(wert, "beschreibung")

    @property
    def verbrauchbar(self) -> bool:
        return self._verbrauchbar

    def __str__(self) -> str:
        return f"{self.name}: {self.beschreibung}"

    @abstractmethod
    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        """Wirkt auf Spieler oder Welt und liefert einen deutschen Text.

        Jede Unterklasse muss diese Methode selbst überschreiben.

        >>> from inspect import isabstract
        >>> isabstract(Item)
        True
        """
        raise NotImplementedError(f"{type(self).__name__} muss benutze() selbst definieren.")

    def to_dict(self) -> dict:
        return {
            "typ": self.typ,
            "item_id": self.item_id,
            "name": self.name,
            "beschreibung": self.beschreibung,
            "verbrauchbar": self.verbrauchbar,
        }

    @staticmethod
    def from_dict(daten: dict) -> Item:
        """Rekonstruiert einen Gegenstand anhand seines ``typ``.

        >>> schluessel = Key("k1", "Schlüssel", "Öffnet das Tor.", "tor")
        >>> kopie = Item.from_dict(schluessel.to_dict())
        >>> (type(kopie).__name__, kopie.oeffnet_exit_id)
        ('Key', 'tor')
        >>> Item.from_dict({"typ": "fackel"})
        Traceback (most recent call last):
        ...
        ValueError: Unbekannter Gegenstandstyp: 'fackel'.
        """
        if not isinstance(daten, dict):
            raise ValueError("Gegenstandsdaten müssen ein Objekt sein.")
        typ = daten.get("typ")
        klasse = ITEM_TYPEN.get(typ) if isinstance(typ, str) else None
        if klasse is None:
            raise ValueError(f"Unbekannter Gegenstandstyp: {typ!r}.")
        argumente = [daten.get("item_id"), daten.get("name"), daten.get("beschreibung")]
        if klasse is GenericItem:
            argumente.append(daten.get("verbrauchbar", False))
        elif klasse.zusatzfeld is not None:
            argumente.append(daten.get(klasse.zusatzfeld))
        item = klasse(*argumente)
        # Weltdateien dürfen das aus dem Typ ableitbare Feld weglassen.
        verbrauchbar = daten.get("verbrauchbar", item.verbrauchbar)
        if verbrauchbar is not item.verbrauchbar:
            raise ValueError("Der Verbrauchsstatus passt nicht zum Gegenstandstyp.")
        return item


class GenericItem(Item):
    """Ein Gegenstand ohne besondere Wirkung, z. B. ein Stein.

    >>> from game.characters import Player
    >>> stein = GenericItem("stein", "Stein", "Ein grauer Stein.")
    >>> spieler = Player("Ada", 10, "zelle", inventar=[stein])
    >>> stein.benutze(spieler, None)
    'Stein hat keine besondere Wirkung.'
    >>> spieler.item_finden("stein") is stein
    True
    """

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        return f"{self.name} hat keine besondere Wirkung."


class Key(Item):
    """Öffnet genau den Ausgang mit der passenden ID.

    Zusammenspiel mit ``Game``: Tür verschlossen, Schlüssel nehmen,
    benutzen, durchgehen.

    >>> from game.characters import Player
    >>> from game.game import Game
    >>> from game.world import Exit, GameWorld, Room
    >>> schluessel = Key("tor_key", "Torschlüssel", "Ein eiserner Schlüssel.", "tor")
    >>> tor = Exit("tor", "ausgang", verschlossen=True)
    >>> zelle = Room("zelle", "Zelle", "Eine dunkle Zelle.", {"osten": tor}, [schluessel], None)
    >>> ziel = Room("ausgang", "Ausgang", "Frische Luft.", {}, [], None)
    >>> welt = GameWorld({"zelle": zelle, "ausgang": ziel}, "zelle", "ausgang")
    >>> spiel = Game(welt, Player("Ada", 10, "zelle"))
    >>> "verschlossen" in spiel.gehe("osten")
    True
    >>> "aufgenommen" in spiel.nehmen("tor_key")
    True
    >>> zelle.item_finden("tor_key") is None
    True
    >>> "öffnest" in spiel.benutzen("tor_key")
    True
    >>> "gewonnen" in spiel.gehe("osten")
    True
    >>> Key("k", "Schlüssel", "Alt.", "")
    Traceback (most recent call last):
    ...
    ValueError: oeffnet_exit_id muss ein nichtleerer Text sein.
    """

    typ = "key"
    zusatzfeld = "oeffnet_exit_id"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, oeffnet_exit_id: str
    ) -> None:
        super().__init__(item_id, name, beschreibung)
        self.oeffnet_exit_id = oeffnet_exit_id

    @property
    def oeffnet_exit_id(self) -> str:
        return self._oeffnet_exit_id

    @oeffnet_exit_id.setter
    def oeffnet_exit_id(self, wert: str) -> None:
        self._oeffnet_exit_id = pruefe_text(wert, "oeffnet_exit_id")

    def __str__(self) -> str:
        return f"{super().__str__()} (öffnet Ausgang {self.oeffnet_exit_id})"

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        """Öffnet alle passenden Ausgänge, auch die Gegenseite einer Tür.

        >>> from game.characters import Player
        >>> from game.world import Exit, GameWorld, Room
        >>> hin, zurueck = Exit("tor", "b", True), Exit("tor", "a", True)
        >>> a = Room("a", "A", "Raum A.", {"osten": hin}, [], None)
        >>> b = Room("b", "B", "Raum B.", {"westen": zurueck}, [], None)
        >>> schluessel = Key("k", "Schlüssel", "Alt.", "tor")
        >>> figur = Player("Ada", 10, "a", inventar=[schluessel])
        >>> welt = GameWorld({"a": a, "b": b}, "a")
        >>> schluessel.benutze(figur, welt)
        'Du öffnest den Ausgang mit Schlüssel.'
        >>> (hin.ist_passierbar(), zurueck.ist_passierbar())
        (True, True)
        >>> schluessel.benutze(figur, welt)
        'Dieser Ausgang ist bereits offen.'
        """
        if spieler.item_finden(self.item_id) is not self:
            return f"Du besitzt {self.name} nicht."
        raum = welt.get_room(spieler.get_aktueller_raum_id())
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        hier = [a for a in raum.sichtbare_ausgaenge().values() if a.exit_id == self.oeffnet_exit_id]
        if not hier:
            return f"Hier passt {self.name} zu keinem Ausgang."
        ausgaenge = welt.finde_ausgaenge(self.oeffnet_exit_id)
        if all(a.ist_passierbar() for a in ausgaenge):
            return "Dieser Ausgang ist bereits offen."
        # Beide Seiten einer Tür teilen sich die exit_id und werden gemeinsam geöffnet.
        for ausgang in ausgaenge:
            ausgang.oeffnen(self)
        return f"Du öffnest den Ausgang mit {self.name}."

    def to_dict(self) -> dict:
        return {**super().to_dict(), "oeffnet_exit_id": self.oeffnet_exit_id}


class HealingPotion(Item):
    """Heilt Lebenspunkte und wird nur bei erfolgreicher Heilung verbraucht.

    >>> from game.characters import Player
    >>> trank = HealingPotion("trank", "Heiltrank", "Heilt.", 3)
    >>> figur = Player("Ada", 10, "zelle", inventar=[trank])
    >>> trank.benutze(figur, None)
    'Deine Lebenspunkte sind bereits voll.'
    >>> figur.schaden_erhalten(5)
    5
    >>> trank.benutze(figur, None)
    'Du benutzt Heiltrank und erhältst 3 Lebenspunkte zurück.'
    >>> (figur.hp, figur.item_finden("trank"))
    (8, None)
    >>> HealingPotion("trank", "Heiltrank", "Heilt.", 0)
    Traceback (most recent call last):
    ...
    ValueError: heil_wert muss eine ganze Zahl ab 1 sein.
    """

    typ = "healing_potion"
    zusatzfeld = "heil_wert"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, heil_wert: int
    ) -> None:
        super().__init__(item_id, name, beschreibung, verbrauchbar=True)
        self.heil_wert = heil_wert

    @property
    def heil_wert(self) -> int:
        return self._heil_wert

    @heil_wert.setter
    def heil_wert(self, wert: int) -> None:
        self._heil_wert = pruefe_zahl(wert, "heil_wert", 1)

    def __str__(self) -> str:
        return f"{super().__str__()} (heilt {self.heil_wert} HP)"

    def benutze(self, spieler: Player, welt: GameWorld) -> str:
        """Eine besiegte Figur wird nicht wiederbelebt, der Trank bleibt erhalten.

        >>> from game.characters import Player
        >>> trank = HealingPotion("trank", "Heiltrank", "Heilt.", 4)
        >>> figur = Player("Ada", 10, "zelle", hp=0, inventar=[trank])
        >>> trank.benutze(figur, None)
        'Du bist besiegt. Der Heiltrank kann dir nicht mehr helfen.'
        >>> (figur.hp, figur.item_finden("trank") is trank)
        (0, True)
        """
        if spieler.item_finden(self.item_id) is not self:
            return f"Du besitzt {self.name} nicht."
        if spieler.ist_besiegt():
            return "Du bist besiegt. Der Heiltrank kann dir nicht mehr helfen."
        geheilt = spieler.heilen(self.heil_wert)
        if geheilt == 0:
            return "Deine Lebenspunkte sind bereits voll."
        # Game.benutzen() erwartet nur einen Text. Deshalb verbraucht sich
        # der Trank hier selbst, nachdem die Heilung erfolgreich war.
        spieler.item_ablegen(self.item_id)
        return f"Du benutzt {self.name} und erhältst {geheilt} Lebenspunkte zurück."

    def to_dict(self) -> dict:
        return {**super().to_dict(), "heil_wert": self.heil_wert}


class Equipment(Item):
    """Gemeinsames Verhalten für Gegenstände mit einem Ausrüstungsplatz.

    >>> from game.characters import Player
    >>> waffe = Weapon("schwert", "Schwert", "Eine Klinge.", 4)
    >>> spieler = Player("Ada", 10, "zelle")
    >>> waffe.ausruesten(spieler)
    False
    >>> spieler.item_nehmen(waffe)
    True
    >>> waffe.benutze(spieler, None)
    'Du rüstest Schwert aus.'
    >>> spieler.get_schaden_wert()
    5
    """

    @property
    @abstractmethod
    def platz(self) -> str:
        """Gibt an, welchen Ausrüstungsplatz der Gegenstand belegt."""
        raise NotImplementedError(f"{type(self).__name__} muss platz selbst festlegen.")

    def ausruesten(self, spieler: Player, *, ersetze: Equipment | None = None) -> bool:
        return spieler.ausruesten(self, ersetze=ersetze)

    def benutze(
        self, spieler: Player, welt: GameWorld, *, ersetze: Equipment | None = None
    ) -> str:
        if spieler.item_finden(self.item_id) is not self:
            return f"Du besitzt {self.name} nicht."
        # Die Benutzung einer anderen Ausrüstung bestätigt den Austausch.
        if ersetze is None:
            ersetze = spieler.ausruestung_zum_tauschen(self)
        if self.ausruesten(spieler, ersetze=ersetze):
            return f"Du rüstest {self.name} aus."
        return f"Du kannst {self.name} nicht ausrüsten."


class Weapon(Equipment):
    """Eine ausrüstbare Waffe; die bisherige Waffe bleibt beim Wechsel im Inventar.

    >>> from game.characters import Player
    >>> schwert = Weapon("schwert", "Schwert", "Eine Klinge.", 3)
    >>> axt = Weapon("axt", "Axt", "Eine schwere Axt.", 5)
    >>> figur = Player("Ada", 10, "zelle", inventar=[schwert, axt])
    >>> figur.ausruesten(schwert)
    True
    >>> figur.ausruesten(axt)
    False
    >>> figur.ausruestung_zum_tauschen(axt) is schwert
    True
    >>> axt.benutze(figur, None)
    'Du rüstest Axt aus.'
    >>> (figur.get_schaden_wert(), figur.item_finden("schwert") is schwert)
    (6, True)
    >>> Weapon("schwert", "Schwert", "Klinge.", 0)
    Traceback (most recent call last):
    ...
    ValueError: schadens_wert muss eine ganze Zahl ab 1 sein.
    """

    typ = "weapon"
    zusatzfeld = "schadens_wert"
    platz = "waffe"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, schadens_wert: int
    ) -> None:
        super().__init__(item_id, name, beschreibung)
        self.schadens_wert = schadens_wert

    @property
    def schadens_wert(self) -> int:
        return self._schadens_wert

    @schadens_wert.setter
    def schadens_wert(self, wert: int) -> None:
        self._schadens_wert = pruefe_zahl(wert, "schadens_wert", 1)

    def __str__(self) -> str:
        return f"{super().__str__()} (Schaden +{self.schadens_wert})"

    def to_dict(self) -> dict:
        return {**super().to_dict(), "schadens_wert": self.schadens_wert}


class Armor(Equipment):
    """Eine ausrüstbare Rüstung, die eingehenden Schaden verringert.

    >>> from game.characters import Player
    >>> panzer = Armor("panzer", "Panzer", "Ein Brustpanzer.", 3)
    >>> figur = Player("Ada", 10, "zelle", inventar=[panzer])
    >>> panzer.benutze(figur, None)
    'Du rüstest Panzer aus.'
    >>> figur.schaden_erhalten(5)
    8
    >>> Armor("panzer", "Panzer", "Schutz.", 0)
    Traceback (most recent call last):
    ...
    ValueError: schutz_wert muss eine ganze Zahl ab 1 sein.
    """

    typ = "armor"
    zusatzfeld = "schutz_wert"
    platz = "ruestung"

    def __init__(
        self, item_id: str, name: str, beschreibung: str, schutz_wert: int
    ) -> None:
        super().__init__(item_id, name, beschreibung)
        self.schutz_wert = schutz_wert

    @property
    def schutz_wert(self) -> int:
        return self._schutz_wert

    @schutz_wert.setter
    def schutz_wert(self, wert: int) -> None:
        self._schutz_wert = pruefe_zahl(wert, "schutz_wert", 1)

    def __str__(self) -> str:
        return f"{super().__str__()} (Schutz {self.schutz_wert})"

    def to_dict(self) -> dict:
        return {**super().to_dict(), "schutz_wert": self.schutz_wert}


# Welcher "typ" aus der JSON-Datei zu welcher Klasse gehört. Eine neue
# Itemart wird hier mit einer Zeile eingetragen; from_dict braucht dann
# keine if-Kette über die Typen (A3).
ITEM_TYPEN: dict[str, type[Item]] = {
    GenericItem.typ: GenericItem,
    Key.typ: Key,
    HealingPotion.typ: HealingPotion,
    Weapon.typ: Weapon,
    Armor.typ: Armor,
}


def item_aus_dict(daten: dict) -> Item:
    """Kurzform für ``Item.from_dict`` (bestehende Aufrufer bleiben gültig)."""
    return Item.from_dict(daten)


if __name__ == "__main__":
    import doctest
    from game import items

    raise SystemExit(bool(doctest.testmod(items).failed))
