from collections import deque
from pathlib import Path

from game.game import Game
from game.hud import HUD
from game.items import Armor, Weapon
from game.tutorial import erstelle_tutorialspiel, hinweis as tutorial_hinweis, ist_tutorial
from save_game_repository import SaveGameRepository


STANDARD_SPEICHERORDNER = Path(__file__).resolve().parents[1] / "savegames"

BEFEHLE = [
    ("ERKUNDUNG", [
        (("gehen",), "Richtung eingeben, z. B. gehen norden"),
        (("n", "norden"), "Nach Norden gehen"),
        (("s", "süden", "sueden"), "Nach Süden gehen"),
        (("o", "osten"), "Nach Osten gehen"),
        (("w", "westen"), "Nach Westen gehen"),
        (("umsehen", "u"), "Den Raum untersuchen"),
    ]),
    ("GEGENSTÄNDE UND KAMPF", [
        (("nehmen", "ne"), "Gegenstand aufnehmen"),
        (("ablegen", "ab"), "Gegenstand ablegen"),
        (("benutzen", "benutze", "b"), "Gegenstand benutzen oder ausrüsten"),
        (("inventar", "i"), "Inventar und Ausrüstung anzeigen"),
        (("angreifen", "a"), "Gegner angreifen"),
    ]),
    ("SPIELVERWALTUNG", [
        (("speichern", "sp"), "Spielstand speichern"),
        (("laden", "l"), "Spielstand laden"),
        (("hilfe", "h"), "Befehlsübersicht anzeigen"),
        (("quit", "q", "beenden"), "Spiel beenden"),
    ]),
]
ALIASE = {alias: namen[0] for _, gruppe in BEFEHLE for namen, _ in gruppe for alias in namen}
RICHTUNGSBEFEHLE = {"n": "norden", "s": "sueden", "o": "osten", "w": "westen"}


class GameController:
    def __init__(self, game, save_repository, speicherordner: str | Path = STANDARD_SPEICHERORDNER):
        self.game = game
        self.save_repository = save_repository
        self.speicherordner = Path(speicherordner)
        self.hud = HUD()
        self.ereignisse = deque(maxlen=4)
        self.spiel_laeuft = False
        self.tutorial_hinweis = ""

    @property
    def game(self):
        return self._game

    @game.setter
    def game(self, value):
        if value is not None and not isinstance(value, Game):
            raise ValueError("game muss ein Game oder None sein.")
        self._game = value

    @property
    def save_repository(self):
        return self._save_repository

    @save_repository.setter
    def save_repository(self, value):
        if not isinstance(value, SaveGameRepository):
            raise ValueError("save_repository muss ein SaveGameRepository sein.")
        self._save_repository = value

    def __str__(self) -> str:
        return f"GameController(game={self.game}, save_repository={self.save_repository})"

    def hauptmenue(self, erstelle_spiel) -> None:
        """Verwaltet den Spielstart und die Rückkehr nach Sieg oder Niederlage."""
        ergebnis = None
        meldung = ""
        try:
            while True:
                if ergebnis is None:
                    self.hud.hauptmenue(meldung)
                else:
                    self.hud.spielende(self.game, ergebnis == "sieg", self.ereignisse, meldung,
                                       tutorial=ist_tutorial(self.game))
                auswahl = input("❯ Auswahl: ").strip().lower()
                meldung = ""

                if auswahl == "3":
                    return
                if ergebnis is not None and auswahl in ("0", "z"):
                    ergebnis = None
                    continue
                tutorial_neustart = ergebnis == "niederlage" and ist_tutorial(self.game)
                if auswahl == "1" and (ergebnis is None or tutorial_neustart):
                    erstelle = erstelle_tutorialspiel
                elif auswahl == ("0" if ergebnis is None else "1"):
                    erstelle = erstelle_spiel
                else:
                    erstelle = None

                if erstelle is not None:
                    try:
                        self.game = erstelle()
                    except ValueError as fehler:
                        meldung = str(fehler)
                        continue
                    self.ereignisse.clear()
                    self.tutorial_hinweis = ""
                elif auswahl == "2":
                    if not self.laden():
                        meldung = self.ereignisse[-1] if self.ereignisse else ""
                        continue
                else:
                    meldung = "Bitte wähle eine der angezeigten Nummern."
                    continue

                ergebnis = self.start_game()
                if ergebnis == "beendet":
                    return
        except (EOFError, KeyboardInterrupt):
            print("Eingabe beendet. Das Spiel wird beendet.")

    def start_game(self) -> str:
        self.spiel_laeuft = True
        try:
            ergebnis = self._pruefe_spielende()
            while self.spiel_laeuft:
                hinweis = tutorial_hinweis(self.game) or self.tutorial_hinweis
                self.hud.anzeigen(self.game, self.ereignisse, hinweis)
                befehl = self.lese_befehle()
                self.verarbeite_befehl(befehl)
                if self.spiel_laeuft:
                    ergebnis = self._pruefe_spielende()
            return ergebnis or "beendet"
        except (EOFError, KeyboardInterrupt):
            self.zeige_ausgabe("Eingabe beendet. Das Spiel wird beendet.")
            return "beendet"
        finally:
            self.spiel_laeuft = False

    def _pruefe_spielende(self) -> str | None:
        if self.game.spieler.ist_besiegt():
            self.spiel_laeuft = False
            return "niederlage"
        if self.game.pruefe_spielziel():
            self.spiel_laeuft = False
            if ist_tutorial(self.game):
                self.zeige_ausgabe("Herzlichen Glückwunsch! Du hast das Tutorial abgeschlossen!")
            else:
                self.zeige_ausgabe("Herzlichen Glückwunsch! Du hast das Spielziel erreicht!")
            return "sieg"
        return None

    def lese_befehle(self) -> str:
        return input("❯ Was tust du? ").strip()

    def verarbeite_befehl(self, befehl: str) -> None:
        """Verarbeitet einen Befehl und dessen Abkürzungen.

        >>> from unittest.mock import patch
        >>> from main import erstelle_hauptspiel
        >>> controller = GameController(erstelle_hauptspiel(), SaveGameRepository())
        >>> controller.verarbeite_befehl("Norden")
        Du gehst norden und befindest dich nun in Raum bibliothek.
        >>> controller.game.spieler.aktueller_raum_id
        'bibliothek'
        >>> controller.verarbeite_befehl("xyz")
        Unbekannter Befehl. Gib 'hilfe' ein, um alle Befehle zu sehen.
        >>> controller.spiel_laeuft = True
        >>> with patch.object(controller, "_bestaetigen", return_value=False):
        ...     controller.verarbeite_befehl("q")
        >>> controller.spiel_laeuft
        True
        >>> with patch.object(controller, "_bestaetigen", return_value=True):
        ...     controller.verarbeite_befehl("q")
        >>> controller.spiel_laeuft
        False
        """
        befehl = befehl.strip().lower()
        teile = befehl.split(maxsplit=1)
        if teile and teile[0] == "gehen":
            richtung = teile[1] if len(teile) == 2 else input("❯ Richtung (n/s/o/w, z zurück): ").strip().lower()
            if richtung in ("", "z"):
                return
            if ALIASE.get(richtung) not in RICHTUNGSBEFEHLE:
                self.zeige_ausgabe("Ungültige Richtung. Wähle Norden, Süden, Osten oder Westen.")
                return
            befehl = richtung

        aktion = ALIASE.get(befehl)
        if aktion in RICHTUNGSBEFEHLE:
            self.zeige_ausgabe(self.game.gehe(RICHTUNGSBEFEHLE[aktion]))
            return

        match aktion:
            case "umsehen":
                self.zeige_ausgabe(self.game.umsehen())
            case "nehmen" | "ablegen" | "benutzen" as aktion:
                self._item_aktion(aktion)
            case "inventar":
                self.inventar()
            case "angreifen":
                self.zeige_ausgabe(self.game.angreifen())
            case "speichern":
                self.speichern()
            case "laden":
                self.laden()
            case "hilfe":
                gruppen = [(titel, [(" / ".join(namen), text) for namen, text in gruppe])
                           for titel, gruppe in BEFEHLE]
                self._warte_zurueck(lambda meldung: self.hud.hilfe(gruppen, meldung))
            case "quit":
                if self._bestaetigen("SPIEL VERLASSEN", ["Möchtest du das Spiel beenden?", "Denke daran, vorher zu speichern."]):
                    self.spiel_laeuft = False
            case _:
                self.zeige_ausgabe("Unbekannter Befehl. Gib 'hilfe' ein, um alle Befehle zu sehen.")

    def zeige_ausgabe(self, ausgabe: str) -> None:
        self.ereignisse.append(ausgabe)
        print(ausgabe)

    @staticmethod
    def _index(eingabe: str, anzahl: int) -> int | None:
        if not eingabe.isdecimal():
            return None
        try:
            nummer = int(eingabe)
        except ValueError:
            return None
        return nummer if 0 <= nummer < anzahl else None

    def _waehle_nummer(self, titel: str, frage: str, eintraege: list[str], anzahl: int, *, status: str = "") -> int | None:
        meldung = ""
        while True:
            self.hud.auswahl(titel, frage, eintraege, meldung, status=status)
            eingabe = input("❯ Nummer: ").strip().lower()
            if eingabe in ("", "z"):
                return None
            nummer = self._index(eingabe, anzahl)
            if nummer is not None:
                return nummer
            meldung = "Ungültige Nummer. Bitte wähle einen angezeigten Eintrag."

    def _warte_zurueck(self, anzeigen) -> None:
        meldung = ""
        while True:
            anzeigen(meldung)
            if input("❯ Auswahl: ").strip().lower() in ("z", ""):
                return
            meldung = "Gib 'z' ein, um zurückzukehren."

    def _bestaetigen(self, titel: str, zeilen: list[str]) -> bool:
        meldung = ""
        while True:
            self.hud.dialog(titel, zeilen, "[j] Ja   [n] Nein   [z] Zurück", meldung)
            eingabe = input("❯ Auswahl: ").strip().lower()
            if eingabe in ("j", "ja"):
                return True
            if eingabe in ("n", "nein", "z", ""):
                return False
            meldung = "Bitte wähle 'j', 'n' oder 'z'."

    def inventar(self) -> None:
        spieler = self.game.spieler
        meldung = ""
        while True:
            items = self.hud.sortierte_items(spieler.inventar)
            self.hud.inventar(spieler, items, meldung)
            eingabe = input("❯ Aktion oder Nummer: ").strip().lower()
            if eingabe in ("", "z"):
                return
            if eingabe in ("a", "ablegen", "b", "benutzen"):
                if not items:
                    meldung = "Dein Inventar ist leer."
                    continue
                aktion = "ablegen" if eingabe in ("a", "ablegen") else "benutzen"
                if self._item_aktion(aktion):
                    return
                meldung = "Auswahl abgebrochen."
                continue
            nummer = self._index(eingabe, len(items))
            if nummer is None:
                meldung = "Wähle eine Gegenstandsnummer oder eine angezeigte Aktion."
                continue
            item = items[nummer]
            self._warte_zurueck(lambda hinweis: self.hud.dialog(
                "GEGENSTANDSDETAILS", [item.name, item.beschreibung, "", self.hud.item_eigenschaft(item, spieler)],
                meldung=hinweis,
            ))
            meldung = ""

    def _item_aktion(self, aktion: str) -> bool:
        spieler = self.game.spieler
        raum = self.game.welt.get_room(spieler.aktueller_raum_id)
        if raum is None and aktion in ("nehmen", "ablegen"):
            self.zeige_ausgabe("Der aktuelle Raum wurde nicht gefunden.")
            return False
        if aktion == "nehmen":
            items = list(raum.items)
            titel = "FUNDSTÜCKE IM KERKER"
            if not items:
                self.zeige_ausgabe("In diesem Raum liegen keine Gegenstände.")
                return False
        else:
            items = self.hud.sortierte_items(spieler.inventar)
            titel = aktion.upper()
            if not items:
                self.zeige_ausgabe("Dein Inventar ist leer.")
                return False

        nummer = self._waehle_nummer(
            titel, f"Welchen Gegenstand möchtest du {aktion}?", self.hud.item_liste(items, spieler), len(items),
            status=f"Ort: {raum.name if raum else spieler.aktueller_raum_id}   Leben: {spieler.max_hp}/{spieler.hp}",
        )
        if nummer is None:
            return False
        item = items[nummer]
        if aktion == "nehmen":
            self.zeige_ausgabe(self.game.nehmen(item.item_id))
        elif aktion == "ablegen":
            if item is spieler.waffe or item is spieler.ruestung:
                if not self._bestaetigen("AUSRÜSTUNG ABLEGEN", [f"{item.name} ist angelegt.", "Möchtest du den Gegenstand wirklich ablegen?"]):
                    return False
            self.zeige_ausgabe(self.game.ablegen(item.item_id))
        else:
            bisher = spieler.ausruestung_zum_tauschen(item)
            if bisher is not None:
                if isinstance(item, Weapon):
                    vergleich = [f"Aktuelle Waffe: {bisher.name} (+{bisher.schadens_wert})", f"Neue Waffe: {item.name} (+{item.schadens_wert})",
                                f"Gesamtangriff: {spieler.get_schaden_wert()} → {spieler.schadens_wert + item.schadens_wert}"]
                elif isinstance(item, Armor):
                    vergleich = [f"Aktuelle Rüstung: {bisher.name} ({bisher.schutz_wert} Schutz)", f"Neue Rüstung: {item.name} ({item.schutz_wert} Schutz)",
                                f"Schutz: {bisher.schutz_wert} → {item.schutz_wert}"]
                else:
                    vergleich = [f"{bisher.name} → {item.name}"]
                if not self._bestaetigen("AUSRÜSTUNG WECHSELN", [*vergleich, "", "Möchtest du die Ausrüstung wechseln?"]):
                    return False
            self.zeige_ausgabe(self.game.benutzen(item.item_id))
        return True

    def speichern(self) -> None:
        self.hud.dialog("SPIELSTAND SPEICHERN", ["Gib deinem Spielstand einen Namen."], "[z] Abbrechen")
        name = input("❯ Name des Spielstands: ").strip()
        if not name or name.lower() == "z":
            self.zeige_ausgabe("Speichern abgebrochen.")
            return
        try:
            pfad = self.save_repository.spielstand_pfad(self.speicherordner, name)
            if not self.save_repository.speichern(self.game, pfad):
                if not self._bestaetigen("SPIELSTAND ÜBERSCHREIBEN", [f"Spielstand '{pfad.stem}' existiert bereits.", "Möchtest du ihn überschreiben?"]):
                    self.zeige_ausgabe("Speichern abgebrochen.")
                    return
                self.save_repository.speichern(self.game, pfad, ueberschreiben=True)
            self.zeige_ausgabe(f"Spielstand '{pfad.stem}' erfolgreich gespeichert.")
        except ValueError as fehler:
            self.zeige_ausgabe(str(fehler))

    def laden(self) -> bool:
        """Lädt den ausgewählten Spielstand und meldet, ob die Auswahl erfolgreich war."""
        try:
            spielstaende = self.save_repository.liste_spielstaende(self.speicherordner)
            if not spielstaende:
                self.zeige_ausgabe("Es sind noch keine Spielstände vorhanden.")
                return False
            eintraege = [f"[{nummer}] {pfad.stem}" for nummer, pfad in enumerate(spielstaende)]
            nummer = self._waehle_nummer("SPIELSTAND LADEN", "Welches Abenteuer möchtest du fortsetzen?", eintraege, len(spielstaende))
            if nummer is None:
                self.zeige_ausgabe("Laden abgebrochen.")
                return False
            pfad = spielstaende[nummer]
            self.game = self.save_repository.laden(pfad)
            self.ereignisse.clear()
            self.tutorial_hinweis = ""
            self.zeige_ausgabe(f"Spielstand '{pfad.stem}' erfolgreich geladen.")
            return True
        except ValueError as fehler:
            self.zeige_ausgabe(str(fehler))
            return False


if __name__ == "__main__":
    import doctest
    raise SystemExit(bool(doctest.testmod().failed))
