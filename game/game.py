

class Game:

    def __init__(self, welt,spieler):
        self.welt = welt
        self.spieler = spieler

    @property
    def welt(self):
        return self._welt

    @welt.setter
    def welt(self, value):
        self._welt = value

    @property
    def spieler(self):
        return self._spieler

    @spieler.setter
    def spieler(self, value):
        self._spieler = value

    def __str__(self) -> str:
        return f"Game(welt={self.welt}, spieler={self.spieler})"

    def gehe(self, richtung: str) -> str:
        """Bewegt den Spieler in die angegebene Richtung, wenn ein Ausgang vorhanden ist.
        >>> from unittest.mock import Mock
        >>> game = Game(None, None)
        >>> game.spieler = Mock()
        >>> game.welt = Mock()
        >>> raum = Mock()

        >>> game.spieler.get_aktueller_raum_id.return_value = "raum1"
        >>> game.welt.get_room.return_value = raum
        >>> raum.get_ausgang.return_value = "raum2"

        >>> game.gehe("norden")
        'raum2'
        """
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        zielraum_id = raum.get_ausgang(richtung)

        if zielraum_id is not None:
            self.spieler.bewegen(zielraum_id)
            return f"Du gehst {richtung} und befindest dich nun in Raum {zielraum_id}."
        else:
            return f"Es gibt keinen Ausgang in Richtung {richtung}."

    def umsehen(self) -> str:
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        return raum.beschreibung  # Gibt die Beschreibung des aktuellen Raums zurück
        

    def nehmen(self,item_id: str) -> str:
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        item = raum.item_finden(item_id)
        if item is None:
            return "Dieses Item ist nicht im Raum vorhanden."
        raum.item_entfernen(item_id)
        self.spieler.item_nehmen(item)
        return f"Du hast {item.name} aufgenommen."

    def ablegen(self,item_id: str) -> str:
        item = self.spieler.item_finden(item_id)
        if item is None:
            return "Du besitzt dieses Item nicht."
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        self.spieler.item_ablegen(item_id)
        raum.item_hinzufuegen(item)
        return f"Du hast {item.name} abgelegt."

    def benutzen(self,item_id: str) -> str:
        item = self.spieler.item_finden(item_id)
        if item is None:
            return "Du besitzt dieses Item nicht."
        return item.benutze(self.spieler, self.welt)


    def inventar_anzeigen(self) -> str:
        return self.spieler.inventar_zeigen()  # Gibt das Inventar des Spielers zurück
        

    def pruefe_spielziel(self) -> bool:
        raum_id = self.spieler.get_aktueller_raum_id()
        return raum_id == self.welt.spielziel_raum_id  # Überprüft, ob der Spieler das Spielziel erreicht hat


    def angreifen(self) -> str:
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum.enemy is not None:
            schaden = self.spieler.get_schaden_wert()
            raum.enemy.schaden_erhalten(schaden)
            return f"Du hast {raum.enemy.name} angegriffen und {schaden} Schaden verursacht."
        return "Es gibt hier nichts zu angreifen."

if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=True)