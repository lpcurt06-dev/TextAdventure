
class GameWorld:

    def __init__(self,raeume: dict[str, Room],start_raum_id: str):
        self.raeume = raeume
        self.start_raum_id = start_raum_id

    @property
    def raeume(self):
        return self._raeume

    @raeume.setter
    def raeume(self, value):
        self._raeume = value

    @property
    def start_raum_id(self):
        return self._start_raum_id

    @start_raum_id.setter
    def start_raum_id(self, value):
        self._start_raum_id = value

    def __str__(self) -> str:
        return f"GameWorld(raeume={self.raeume}, start_raum_id={self.start_raum_id})"

    def get_room(self, raum_id: str) -> Room | None:
        return self.raeume.get(raum_id)  # Gibt den Raum mit der angegebenen raum_id zurück, falls vorhanden, sonst None

    def get_start_room(self) -> Room:
        return self.raeume.get(self.start_raum_id)  # Gibt den Start-Raum zurück, basierend auf der start_raum_id

    def to_dict(self) -> dict:  # Gibt die GameWorld als Dictionary zurück, um sie als JSON zu speichern
        return {
            "raeume": {
                raum_id: raum.to_dict()
                for raum_id, raum in self.raeume.items()
            },
            "start_raum_id": self.start_raum_id
        }

class Room:

    def __init__(self,raum_id: str,name: str,beschreibung: str,ausgaenge: dict[str, Exit],items: list[Item],enemy: Enemy | None):
        self.raum_id = raum_id
        self.name = name
        self.beschreibung = beschreibung
        self.ausgaenge = ausgaenge
        self.items = items
        self.enemy = enemy

    @property
    def raum_id(self):
        return self._raum_id

    @raum_id.setter
    def raum_id(self, value):
        self._raum_id = value

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = value

    @property
    def beschreibung(self):
        return self._beschreibung

    @beschreibung.setter
    def beschreibung(self, value):
        self._beschreibung = value

    @property
    def ausgaenge(self):
        return self._ausgaenge

    @ausgaenge.setter
    def ausgaenge(self, value):
        self._ausgaenge = value

    @property
    def items(self):
        return self._items

    @items.setter
    def items(self, value):
        self._items = value

    @property
    def enemy(self):
        return self._enemy

    @enemy.setter
    def enemy(self, value):
        self._enemy = value

    def __str__(self) -> str:
        return f"Room(raum_id={self.raum_id}, name={self.name}, beschreibung={self.beschreibung}, ausgaenge={self.ausgaenge}, items={self.items}, enemy={self.enemy})"

    def gebe_beschreibung(self) -> str:
        return f"{self.name}\n{self.beschreibung}\nAusgänge: {', '.join(self.ausgaenge.keys())}\nItems: {', '.join(item.name for item in self.items)}\nEnemy: {self.enemy.name if self.enemy else 'Kein Gegner'}"   # Ausgabe der Raum-Beschreibung, der verfügbaren Ausgänge, der Items und des Gegners (falls vorhanden)
        

    def item_hinzufuegen(self,item: Item) -> None:
        self.items.append(item)
        

    def item_entfernen(self,item_id: str) -> None:
        item = next((item for item in self.items if item.item_id == item_id), None)
        if item is None:
            raise ValueError(f"Item mit ID {item_id} nicht im Raum vorhanden.")
        self.items.remove(item)

    def get_ausgang(self, richtung: str) -> Exit:
        return self.ausgaenge.get(richtung)  # Gibt den Ausgang in der angegebenen Richtung zurück, falls vorhanden, sonst None

    def to_dict(self) -> dict:
        return {
            "raum_id": self.raum_id,
            "name": self.name,
            "beschreibung": self.beschreibung,
            "items": [...],
            "exits": [...],
            "gegner": [...]
        }
    

class Exit:

    def __init__(self,exit_id: str,ziel_raum_id: str,verschlossen: bool=False):
        self.exit_id = exit_id
        self.ziel_raum_id = ziel_raum_id
        self.verschlossen = verschlossen

    def __str__(self) -> str:
        return f"Exit(exit_id={self.exit_id}, ziel_raum_id={self.ziel_raum_id}, verschlossen={self.verschlossen})"

    @property
    def exit_id(self):
        return self._exit_id

    @exit_id.setter
    def exit_id(self, value):
        self._exit_id = value

    @property
    def ziel_raum_id(self):
        return self._ziel_raum_id

    @ziel_raum_id.setter
    def ziel_raum_id(self, value):
        self._ziel_raum_id = value

    @property
    def verschlossen(self):
        return self._verschlossen

    @verschlossen.setter
    def verschlossen(self, value):
        self._verschlossen = value

    def oeffnen(self,key: Key) -> bool:
        if key.oeffnet.exit_id == self.exit_id:
            self.verschlossen = False
            return True
        return False

    def ist_passierbar(self) -> bool:
        return not self.verschlossen  # Gibt True zurück, wenn der Ausgang nicht verschlossen ist, sonst False


class WorldRepository:

    def __init__(self, world_data):
        self.world_data = world_data

    @property
    def world_data(self):
        return self._world_data

    @world_data.setter
    def world_data(self, value):
        self._world_data = value

    def __str__(self) -> str:
        return f"WorldRepository(world_data={self.world_data})"

    def lade_welt(self) -> GameWorld:
        # Logic to load the game world from the provided data
        pass