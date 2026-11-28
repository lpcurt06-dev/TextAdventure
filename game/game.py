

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
        >>> from game.world import Exit
        >>> game = Game(None, None)
        >>> game.spieler = Mock()
        >>> game.welt = Mock()
        >>> raum = Mock()

        >>> game.spieler.get_aktueller_raum_id.return_value = "raum1"
        >>> game.welt.get_room.return_value = raum
        >>> ausgang = Exit("tor", "raum2", verschlossen=True)
        >>> raum.get_ausgang.return_value = ausgang
        >>> game.gehe("norden")
        'Der Ausgang in Richtung norden ist verschlossen.'
        >>> game.spieler.bewegen.assert_not_called()
        >>> raum.get_ausgang.return_value = Exit("tor", "raum2")
        >>> game.spieler.bewegen.return_value = True
        >>> game.gehe("norden")
        'Du gehst norden und befindest dich nun in Raum raum2.'
        >>> game.spieler.bewegen.assert_called_once_with("norden", game.welt)
        """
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
        return raum.gebe_beschreibung()
        

    def nehmen(self,item_id: str) -> str:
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
        return f"Du hast {item.name} aufgenommen."

    def ablegen(self,item_id: str) -> str:

        if self.spieler.item_finden(item_id) is None:
            return "Du besitzt dieses Item nicht."
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        # Das Item erst aus dem Inventar entfernen, wenn der Raum feststeht.
        item = self.spieler.item_ablegen(item_id)
        if item is None:
            return "Das Item konnte nicht abgelegt werden."
        raum.item_hinzufuegen(item)
        return f"Du hast {item.name} abgelegt."

    def benutzen(self,item_id: str) -> str:
        item = self.spieler.item_finden(item_id)
        if item is None:
            return "Du besitzt dieses Item nicht."
        # Jedes Item bestimmt über seine eigene benutze-Methode, was passiert.
        return item.benutze(self.spieler, self.welt)


    def inventar_anzeigen(self) -> str:
        return self.spieler.inventar_zeigen()  # Gibt das Inventar des Spielers zurück
        

    def pruefe_spielziel(self) -> bool:
        raum_id = self.spieler.get_aktueller_raum_id()
        ziel = self.welt.spielziel_raum_id
        return ziel is not None and raum_id == ziel


    def angreifen(self) -> str:
        raum_id = self.spieler.get_aktueller_raum_id()
        raum = self.welt.get_room(raum_id)
        if raum is None:
            return "Der aktuelle Raum wurde nicht gefunden."
        if raum.enemy is not None:
            schaden = self.spieler.get_schaden_wert()
            raum.enemy.schaden_erhalten(schaden)
            return f"Du hast {raum.enemy.name} angegriffen und {schaden} Schaden verursacht."
        return "Es gibt hier nichts zu angreifen."

if __name__ == "__main__":
    import doctest
    doctest.testmod(verbose=True)
