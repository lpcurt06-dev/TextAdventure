from __future__ import annotations

import json
from pathlib import Path

from game.items import Item, Key, pruefe_text
from game.characters import Enemy

RICHTUNGEN = {"norden", "sueden", "osten", "westen"}


class GameWorld:
    """Verwaltet die Räume und überprüft ihre Beziehungen.

    >>> zelle = Room("zelle", "Zelle", "", {}, [], None)
    >>> welt = GameWorld({"zelle": zelle}, "zelle")
    >>> welt.get_start_room() is zelle
    True
    >>> welt.start_raum_id = "fehlt"
    Traceback (most recent call last):
    ...
    ValueError: Der Startraum 'fehlt' existiert nicht.
    >>> welt.start_raum_id
    'zelle'
    >>> GameWorld({"zelle": zelle}, "fehlt")
    Traceback (most recent call last):
    ...
    ValueError: Der Startraum 'fehlt' existiert nicht.
    >>> welt.raeume = {}  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ...
    AttributeError:
    >>> welt.get_room("zelle") is zelle
    True

    Zusammengehörige Türseiten teilen ihren Zustand auch nach dem Laden.

    >>> hin = Exit("tor", "b", verschlossen=True, versteckt=True)
    >>> zurueck = Exit("tor", "a", verschlossen=True, versteckt=True)
    >>> a = Room("a", "A", "", {"osten": hin}, [], None)
    >>> b = Room("b", "B", "", {"westen": zurueck}, [], None)
    >>> GameWorld({"a": a, "b": b}, "fehlt")
    Traceback (most recent call last):
    ...
    ValueError: Der Startraum 'fehlt' existiert nicht.
    >>> hin.versteckt = False
    >>> zurueck.versteckt
    True
    >>> GameWorld({"a": a, "b": b}, "a")
    Traceback (most recent call last):
    ...
    ValueError: Die Türseiten 'tor' haben unterschiedliche Sichtbarkeit.
    >>> hin.versteckt = True
    >>> welt = GameWorld({"a": a, "b": b}, "a")
    >>> hin.versteckt = False
    >>> zurueck.versteckt
    False
    >>> zurueck.verschlossen = False
    >>> hin.ist_passierbar()
    True
    >>> anderes_b = Room("b", "B", "", {"westen": Exit("tor", "a")}, [], None)
    >>> GameWorld({"a": a, "b": anderes_b}, "a")
    Traceback (most recent call last):
    ...
    ValueError: Eine Türseite 'tor' ist bereits mit einem anderen Ausgang verbunden.
    >>> hin.verschlossen = True
    >>> zurueck.verschlossen
    True
    >>> kopie = GameWorld.from_dict(welt.to_dict())
    >>> kopie.get_room("a").get_ausgang("osten").verschlossen = False
    >>> kopie.get_room("b").get_ausgang("westen").ist_passierbar()
    True
    >>> hin.verschlossen
    True
    """

    def __init__(
        self, raeume: dict[str, Room], start_raum_id: str,
        spielziel_raum_id: str | None = None,
    ):
        if not isinstance(raeume, dict):
            raise ValueError("raeume muss ein Dictionary mit Raum-IDs sein.")

        item_ids = set()
        gegner_ids = set()
        verbindungen = {}
        for raum_id, raum in raeume.items():
            if not isinstance(raum, Room) or raum_id != raum.raum_id:
                raise ValueError(f"Ungültiger Raum für die Raum-ID {raum_id!r}.")
            for ausgang in raum.ausgaenge.values():
                if ausgang.ziel_raum_id not in raeume:
                    raise ValueError(f"Zielraum {ausgang.ziel_raum_id!r} existiert nicht.")
                verbindungen.setdefault(ausgang.exit_id, []).append((raum_id, ausgang))
            for item in raum.items:
                if item.item_id in item_ids:
                    raise ValueError(f"Doppelte Item-ID {item.item_id!r} in der Welt.")
                item_ids.add(item.item_id)
            if raum.enemy is not None:
                if raum.enemy.enemy_id in gegner_ids:
                    raise ValueError(f"Doppelte Gegner-ID {raum.enemy.enemy_id!r} in der Welt.")
                gegner_ids.add(raum.enemy.enemy_id)

        for exit_id, ausgaenge in verbindungen.items():
            if len(ausgaenge) == 1:
                continue
            if len(ausgaenge) != 2:
                raise ValueError(f"Ausgangs-ID {exit_id!r} darf höchstens zwei Türseiten haben.")
            (raum_a, ausgang_a), (raum_b, ausgang_b) = ausgaenge
            if ausgang_a.ziel_raum_id != raum_b or ausgang_b.ziel_raum_id != raum_a:
                raise ValueError(f"Die Türseiten {exit_id!r} führen nicht zueinander.")
            if ausgang_a.verschlossen != ausgang_b.verschlossen:
                raise ValueError(f"Die Türseiten {exit_id!r} haben unterschiedliche Schlosszustände.")
            if ausgang_a.versteckt != ausgang_b.versteckt:
                raise ValueError(f"Die Türseiten {exit_id!r} haben unterschiedliche Sichtbarkeit.")
            if (
                ausgang_a._gegenausgang not in (None, ausgang_b)
                or ausgang_b._gegenausgang not in (None, ausgang_a)
            ):
                raise ValueError(f"Eine Türseite {exit_id!r} ist bereits mit einem anderen Ausgang verbunden.")

        self._raeume = dict(raeume)
        self.start_raum_id = start_raum_id
        self.spielziel_raum_id = spielziel_raum_id

        # Erst nach erfolgreicher Validierung teilen beide Seiten denselben Türzustand.
        for ausgaenge in verbindungen.values():
            if len(ausgaenge) == 2:
                (_, ausgang_a), (_, ausgang_b) = ausgaenge
                ausgang_b._tuerzustand = ausgang_a._tuerzustand
                ausgang_a._gegenausgang = ausgang_b
                ausgang_b._gegenausgang = ausgang_a

    @property
    def raeume(self):
        """Die Raumstruktur steht nach der Erstellung der Welt fest."""
        return dict(self._raeume)

    @property
    def start_raum_id(self):
        return self._start_raum_id

    @start_raum_id.setter
    def start_raum_id(self, value):
        pruefe_text(value, "start_raum_id")
        if value not in self.raeume:
            raise ValueError(f"Der Startraum {value!r} existiert nicht.")
        self._start_raum_id = value

    @property
    def spielziel_raum_id(self):
        return self._spielziel_raum_id

    @spielziel_raum_id.setter
    def spielziel_raum_id(self, value):
        self._pruefe_zielraum(self.raeume, value)
        self._spielziel_raum_id = value

    @staticmethod
    def _pruefe_zielraum(raeume: dict[str, Room], ziel: str | None) -> None:
        if ziel is None:
            return
        pruefe_text(ziel, "spielziel_raum_id")
        if ziel not in raeume:
            raise ValueError(f"Der Zielraum {ziel!r} existiert nicht.")
        for raum_id, raum in raeume.items():
            if raum.enemy is not None and raum.enemy.ist_boss and raum_id != ziel:
                raise ValueError("Der Endgegner muss sich im Zielraum befinden.")

    def __str__(self) -> str:
        return f"GameWorld(raeume={self.raeume}, start_raum_id={self.start_raum_id})"

    def get_room(self, raum_id: str) -> Room | None:
        return self._raeume.get(raum_id) if isinstance(raum_id, str) else None

    def get_start_room(self) -> Room:
        return self.raeume.get(self.start_raum_id)  # Gibt den Start-Raum zurück, basierend auf der start_raum_id

    def finde_ausgaenge(self, exit_id: str) -> list[Exit]:
        """Findet alle zusammengehörigen Seiten eines Ausgangs."""
        return [
            ausgang
            for raum in self.raeume.values()
            for ausgang in raum.ausgaenge.values()
            if ausgang.exit_id == exit_id
        ]

    def to_dict(self) -> dict:  # Gibt die GameWorld als Dictionary zurück, um sie als JSON zu speichern
        return {
            "raeume": {
                raum_id: raum.to_dict()
                for raum_id, raum in self.raeume.items()
            },
            "start_raum_id": self.start_raum_id,
            "spielziel_raum_id": self.spielziel_raum_id,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> GameWorld:
        """Erstellt eine Spielwelt aus ihren Raum-, Start- und Zieldaten."""
        if not isinstance(daten, dict):
            raise ValueError("Weltdaten müssen ein Objekt sein.")
        raum_daten = daten.get("raeume")
        if not isinstance(raum_daten, dict):
            raise ValueError("raeume muss ein Objekt mit Raum-IDs sein.")

        raeume = {
            raum_id: Room.from_dict(raum)
            for raum_id, raum in raum_daten.items()
        }
        return cls(raeume, daten.get("start_raum_id"), daten.get("spielziel_raum_id"))

class Room:
    """Enthält Gegenstände, Ausgänge und einen möglichen Gegner.

    >>> from game.items import GenericItem
    >>> raum = Room("zelle", "Zelle", "Dunkel.", {}, [], None)
    >>> stein = GenericItem("stein", "Stein", "Ein grauer Stein.")
    >>> raum.item_hinzufuegen(stein)
    >>> raum.item_finden("stein") is stein
    True
    >>> raum.item_hinzufuegen(stein)
    Traceback (most recent call last):
    ...
    ValueError: Item 'stein' liegt bereits im Raum.
    >>> raum.items.clear()
    >>> raum.item_entfernen("stein") is stein
    True
    >>> raum.items
    []
    >>> raum.raum_id = "unbekannt"  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ...
    AttributeError:
    >>> raum.ausgaenge = {"norden": Exit("tor", "unbekannt")}  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ...
    AttributeError:
    >>> (raum.raum_id, raum.ausgaenge)
    ('zelle', {})
    >>> Room("", "Zelle", "", {}, [], None)
    Traceback (most recent call last):
    ...
    ValueError: raum_id muss ein nichtleerer Text sein.
    """

    def __init__(self,raum_id: str,name: str,beschreibung: str,ausgaenge: dict[str, Exit],items: list[Item],enemy: Enemy | None):
        self._raum_id = pruefe_text(raum_id, "raum_id")
        self.name = name
        self.beschreibung = beschreibung
        if not isinstance(ausgaenge, dict):
            raise ValueError("ausgaenge muss ein Dictionary sein.")
        for richtung, ausgang in ausgaenge.items():
            if richtung not in RICHTUNGEN or not isinstance(ausgang, Exit):
                raise ValueError(f"Ungültiger Ausgang in Richtung {richtung!r}.")
        self._ausgaenge = dict(ausgaenge)
        self.items = items
        self.enemy = enemy

    @property
    def raum_id(self):
        return self._raum_id

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = pruefe_text(value, "name")

    @property
    def beschreibung(self):
        return self._beschreibung

    @beschreibung.setter
    def beschreibung(self, value):
        if not isinstance(value, str):
            raise ValueError("beschreibung muss ein Text sein.")
        self._beschreibung = value

    @property
    def ausgaenge(self):
        return dict(self._ausgaenge)

    @property
    def items(self):
        return list(self._items)

    @items.setter
    def items(self, value):
        if not isinstance(value, list) or not all(isinstance(item, Item) for item in value):
            raise ValueError("items muss eine Liste von Gegenständen sein.")
        item_ids = [item.item_id for item in value]
        if len(item_ids) != len(set(item_ids)):
            raise ValueError("Ein Raum darf keine doppelten Item-IDs enthalten.")
        self._items = list(value)

    @property
    def enemy(self):
        return self._enemy

    @enemy.setter
    def enemy(self, value):
        if value is not None and not isinstance(value, Enemy):
            raise ValueError("enemy muss ein Gegner oder None sein.")
        self._enemy = value if value is not None and not value.ist_besiegt() else None

    def __str__(self) -> str:
        return f"Room(raum_id={self.raum_id}, name={self.name}, beschreibung={self.beschreibung}, ausgaenge={self.ausgaenge}, items={self.items}, enemy={self.enemy})"

    def gebe_beschreibung(self) -> str:
        return f"{self.name}\n{self.beschreibung}\nAusgänge: {', '.join(self.sichtbare_ausgaenge())}\nItems: {', '.join(item.name for item in self.items)}\nEnemy: {self.enemy.name if self.enemy else 'Kein Gegner'}"

    def sichtbare_ausgaenge(self) -> dict[str, Exit]:
        """Listet die Ausgänge auf, die der Spieler bereits sehen kann."""
        return {richtung: ausgang for richtung, ausgang in self.ausgaenge.items() if not ausgang.versteckt}
        

    def item_hinzufuegen(self,item: Item) -> None:
        if not isinstance(item, Item):
            raise ValueError("Nur Gegenstände können in einen Raum gelegt werden.")
        if self.item_finden(item.item_id) is not None:
            raise ValueError(f"Item {item.item_id!r} liegt bereits im Raum.")
        self._items.append(item)
        

    def item_finden(self, item_id: str) -> Item | None:
        return next((item for item in self.items if item.item_id == item_id), None)

    def item_entfernen(self,item_id: str) -> Item:
        item = self.item_finden(item_id)
        if item is None:
            raise ValueError(f"Item mit ID {item_id} nicht im Raum vorhanden.")
        self._items.remove(item)
        return item

    def get_ausgang(self, richtung: str) -> Exit | None:
        ausgang = self._ausgaenge.get(richtung) if isinstance(richtung, str) else None
        return ausgang if ausgang is not None and not ausgang.versteckt else None

    def to_dict(self) -> dict:
        return {
            "raum_id": self.raum_id,
            "name": self.name,
            "beschreibung": self.beschreibung,
            "items": [item.to_dict() for item in self.items],
            "exits": {
                richtung: ausgang.to_dict()
                for richtung, ausgang in self.ausgaenge.items()
            },
            "gegner": self.enemy.to_dict() if self.enemy is not None else None,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> Room:
        """Stellt den Raum samt Gegenständen, Ausgängen und Gegner wieder her."""
        if not isinstance(daten, dict):
            raise ValueError("Raumdaten müssen ein Objekt sein.")
        if not isinstance(daten.get("items"), list):
            raise ValueError("items muss eine Liste sein.")
        if not isinstance(daten.get("exits"), dict):
            raise ValueError("exits muss ein Objekt mit Richtungen sein.")
        if "gegner" not in daten:
            raise ValueError("Die Gegnerdaten des Raums fehlen.")
        if not isinstance(daten.get("name"), str) or not isinstance(daten.get("beschreibung"), str):
            raise ValueError("name und beschreibung müssen Texte sein.")

        items = [Item.from_dict(item) for item in daten["items"]]
        ausgaenge = {
            pruefe_text(richtung, "richtung"): Exit.from_dict(ausgang)
            for richtung, ausgang in daten["exits"].items()
        }
        gegner = Enemy.from_dict(daten["gegner"]) if daten["gegner"] is not None else None
        return cls(
            pruefe_text(daten.get("raum_id"), "raum_id"),
            daten["name"],
            daten["beschreibung"],
            ausgaenge,
            items,
            gegner,
        )

class Exit:
    """Prüft Sichtbarkeit, Schlosszustand und passenden Schlüssel.

    >>> tor = Exit("tor", "hof", verschlossen=True, versteckt=True)
    >>> schluessel = Key("schluessel", "Schlüssel", "Alt.", "tor")
    >>> tor.oeffnen(schluessel)
    False
    >>> tor.versteckt = False
    >>> tor.oeffnen(schluessel)
    True
    >>> tor.ist_passierbar()
    True
    >>> tor.ziel_raum_id = "unbekannt"  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ...
    AttributeError:
    >>> tor.exit_id = "anderes_tor"  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ...
    AttributeError:
    >>> (tor.exit_id, tor.ziel_raum_id)
    ('tor', 'hof')
    >>> tor.verschlossen = "nein"
    Traceback (most recent call last):
    ...
    ValueError: verschlossen muss True oder False sein.
    >>> Exit("tor", "hof", versteckt="ja")
    Traceback (most recent call last):
    ...
    ValueError: versteckt muss True oder False sein.
    """

    def __init__(self, exit_id: str, ziel_raum_id: str, verschlossen: bool = False, *, versteckt: bool = False):
        self._exit_id = pruefe_text(exit_id, "exit_id")
        self._ziel_raum_id = pruefe_text(ziel_raum_id, "ziel_raum_id")
        self._gegenausgang: Exit | None = None
        self._tuerzustand: dict[str, bool] = {}
        self.verschlossen = verschlossen
        self.versteckt = versteckt

    def __str__(self) -> str:
        return f"Exit(exit_id={self.exit_id}, ziel_raum_id={self.ziel_raum_id}, verschlossen={self.verschlossen})"

    @property
    def exit_id(self):
        return self._exit_id

    @property
    def ziel_raum_id(self):
        return self._ziel_raum_id

    @property
    def verschlossen(self):
        return self._tuerzustand["verschlossen"]

    @verschlossen.setter
    def verschlossen(self, value):
        if value is not True and value is not False:
            raise ValueError("verschlossen muss True oder False sein.")
        self._tuerzustand["verschlossen"] = value

    @property
    def versteckt(self) -> bool:
        return self._tuerzustand["versteckt"]

    @versteckt.setter
    def versteckt(self, value: bool) -> None:
        if type(value) is not bool:
            raise ValueError("versteckt muss True oder False sein.")
        self._tuerzustand["versteckt"] = value

    def oeffnen(self,key: Key) -> bool:
        # Die im Schlüssel gespeicherte ID bestimmt, welchen Ausgang er öffnet.
        if isinstance(key, Key) and not self.versteckt and key.oeffnet_exit_id == self.exit_id:
            self.verschlossen = False
            return True
        return False

    def ist_passierbar(self) -> bool:
        return not self.versteckt and not self.verschlossen

    def to_dict(self) -> dict:
        """Speichert das Ziel und den aktuellen Zustand des Ausgangs."""
        return {
            "exit_id": self.exit_id,
            "ziel_raum_id": self.ziel_raum_id,
            "verschlossen": self.verschlossen,
            "versteckt": self.versteckt,
        }

    @classmethod
    def from_dict(cls, daten: dict) -> Exit:
        if not isinstance(daten, dict):
            raise ValueError("Ausgangsdaten müssen ein Objekt sein.")
        return cls(
            pruefe_text(daten.get("exit_id"), "exit_id"),
            pruefe_text(daten.get("ziel_raum_id"), "ziel_raum_id"),
            daten.get("verschlossen"),
            versteckt=daten.get("versteckt", False),
        )


class WorldRepository:
    """Lädt validierte Weltdaten unabhängig von der Spielsteuerung.

    >>> start = Room("start", "Start", "", {}, [], None)
    >>> daten = GameWorld({"start": start}, "start").to_dict()
    >>> WorldRepository(daten).lade_welt().get_start_room().name
    'Start'
    >>> WorldRepository(42)
    Traceback (most recent call last):
    ...
    ValueError: world_data muss ein Dictionary oder ein Dateipfad sein.
    """

    def __init__(self, world_data):
        self.world_data = world_data

    @property
    def world_data(self):
        return self._world_data

    @world_data.setter
    def world_data(self, value):
        if not isinstance(value, (dict, str, Path)):
            raise ValueError("world_data muss ein Dictionary oder ein Dateipfad sein.")
        self._world_data = value

    def __str__(self) -> str:
        return f"WorldRepository(world_data={self.world_data})"

    def lade_welt(self) -> GameWorld:
        """Lädt eine Welt aus einem Dictionary oder einer JSON-Datei."""
        if isinstance(self.world_data, dict):
            return GameWorld.from_dict(self.world_data)
        try:
            with Path(self.world_data).open("r", encoding="utf-8") as datei:
                daten = json.load(datei)
            return GameWorld.from_dict(daten)
        except (OSError, TypeError, ValueError) as fehler:
            raise ValueError(f"Welt {self.world_data!r} konnte nicht geladen werden: {fehler}") from fehler
