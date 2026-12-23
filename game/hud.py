"""Textbasierte Fantasy-Oberfläche des Spiels."""

from __future__ import annotations

import os
import sys
from itertools import zip_longest
from unicodedata import combining, east_asian_width

from game.items import Armor, HealingPotion, Weapon


class HUD:
    """Zeichnet alle Ansichten mit demselben Rahmen und Zeilenumbruch."""

    TOR = ("╭─────╮", "╱       ╲", "│ ┃ ┃ ┃ │", "│ ┃ ◇ ┃ │", "╰─┻─┻─┻─╯")
    TITEL = "DIE KETTEN DES KERKERS"

    def __init__(self) -> None:
        self.breite = 74

    def __str__(self) -> str:
        return f"HUD(breite={self.breite})"

    @staticmethod
    def textbreite(text: str) -> int:
        return sum(2 if east_asian_width(z) in ("W", "F") else 1 for z in text if not combining(z))

    def umbruch(self, text: str, breite: int) -> list[str]:
        """Bricht auch lange Namen und Beschreibungen innerhalb des Rahmens um."""
        zeilen = []
        for absatz in text.expandtabs(4).splitlines() or [""]:
            while self.textbreite(absatz) > breite:
                ende = 0
                belegt = 0
                for zeichen in absatz:
                    belegt += self.textbreite(zeichen)
                    if belegt > breite:
                        break
                    ende += 1
                trennstelle = absatz.rfind(" ", 0, ende + 1)
                if trennstelle > 0:
                    ende = trennstelle
                zeilen.append(absatz[:ende].rstrip())
                absatz = absatz[ende:].lstrip()
            zeilen.append(absatz)
        return zeilen

    def spalten(self, links: str, rechts: str) -> list[str]:
        links_breite = (self.breite - 3) // 2
        rechts_breite = self.breite - 3 - links_breite
        return [
            l + " " * (links_breite - self.textbreite(l)) + "   " + r
            for l, r in zip_longest(
                self.umbruch(links, links_breite), self.umbruch(rechts, rechts_breite), fillvalue=""
            )
        ]

    def _mittig(self, text: str) -> str:
        return " " * max(0, (self.breite - self.textbreite(text)) // 2) + text

    def _linie(self, links: str, rechts: str, titel: str = "") -> str:
        text = f" ◇─ {titel} ─◇ " if titel else ""
        frei = self.breite + 2 - self.textbreite(text)
        return links + "─" * (frei // 2) + text + "─" * (frei - frei // 2) + rechts

    def _zeigen(self, titel: str, abschnitte: list[tuple[str, list[str]]], *, portal: bool = False) -> None:
        # Bei umgeleiteter Ausgabe bleiben alle Ansichten im Text nachvollziehbar.
        if sys.stdout.isatty():
            if os.name == "nt":
                os.system("cls")
            else:
                print("\033[2J\033[H", end="")

        rahmen = [self._linie("╭", "╮", "ᚱ ᚢ ᚾ ᛟ")]

        def hinzufuegen(zeilen: list[str]) -> None:
            for text in zeilen:
                for zeile in self.umbruch(text, self.breite):
                    rahmen.append("│ " + zeile + " " * (self.breite - self.textbreite(zeile)) + " │")

        kopf = list(self.TOR) if portal else []
        kopf.append(titel)
        hinzufuegen([self._mittig(zeile) for zeile in kopf])
        for ueberschrift, zeilen in abschnitte:
            rahmen.append(self._linie("├", "┤", ueberschrift))
            hinzufuegen(zeilen)
        rahmen.append(self._linie("╰", "╯", "ᛟ ᚾ ᚢ ᚱ"))
        print("\n".join(rahmen))

    @staticmethod
    def lebensbalken(figur, laenge: int = 20) -> str:
        """Zeigt Maximum und aktuelle Lebenspunkte im gewünschten Format.

        >>> from game.characters import Figur
        >>> HUD.lebensbalken(Figur("Ada", 10, hp=6), 10)
        '[██████░░░░] 10/6'
        """
        voll = (figur.hp * laenge + figur.max_hp // 2) // figur.max_hp
        if 0 < figur.hp < figur.max_hp:
            voll = max(1, min(laenge - 1, voll))
        return f"[{'█' * voll}{'░' * (laenge - voll)}] {figur.max_hp}/{figur.hp}"

    @staticmethod
    def sortierte_items(items) -> list:
        reihenfolge = {"weapon": 0, "armor": 1, "key": 2, "healing_potion": 3}
        return sorted(items, key=lambda item: (reihenfolge.get(item.typ, 4), item.name.casefold(), item.item_id))

    @staticmethod
    def item_eigenschaft(item, spieler) -> str:
        angelegt = "Angelegt | " if item is spieler.waffe or item is spieler.ruestung else ""
        if isinstance(item, Weapon):
            return f"{angelegt}+{item.schadens_wert} Waffenschaden"
        if isinstance(item, Armor):
            return f"{angelegt}{item.schutz_wert} Schutz"
        if isinstance(item, HealingPotion):
            heilung = 0 if spieler.ist_besiegt() else min(item.heil_wert, spieler.max_hp - spieler.hp)
            return f"Heilt bis {item.heil_wert} LP (jetzt +{heilung} LP)"
        return item.beschreibung

    def item_liste(self, items, spieler) -> list[str]:
        zeilen = []
        for index, item in enumerate(items):
            zeilen.extend(self.spalten(f"[{index}] {item.name}", self.item_eigenschaft(item, spieler)))
        return zeilen

    def _ausruestung(self, spieler) -> list[str]:
        waffe = spieler.waffe
        ruestung = spieler.ruestung
        return [
            *self.spalten(f"Waffe   : {waffe.name if waffe else 'Keine angelegt'}", f"Waffenschaden : +{waffe.schadens_wert if waffe else 0}"),
            *self.spalten(f"Rüstung : {ruestung.name if ruestung else 'Keine angelegt'}", f"Schutz        : {ruestung.schutz_wert if ruestung else 0}"),
            *self.spalten(f"Inventar: {len(spieler.inventar)} Gegenstände", f"Gesamtangriff : {spieler.get_schaden_wert()}"),
            f"Heiltränke: {sum(isinstance(item, HealingPotion) for item in spieler.inventar)}",
        ]

    def hauptmenue(self, meldung: str = "") -> None:
        self._zeigen(self.TITEL, [
            ("HAUPTMENÜ", ["Tief unter den Mauern beginnt dein Weg in die Freiheit.", "",
                           "[0] Neues Abenteuer", "[1] Tutorial – Die ersten Schritte",
                           "[2] Spielstand laden", "[3] Spiel verlassen", meldung]),
        ], portal=True)

    def anzeigen(self, game, ereignisse, tutorial_hinweis: str = "") -> None:
        spieler = game.spieler
        raum = game.welt.get_room(spieler.aktueller_raum_id)
        richtungen = {"norden": "Norden", "sueden": "Süden", "osten": "Osten", "westen": "Westen"}
        if raum is None:
            ort = spieler.aktueller_raum_id
            umgebung = ["Der aktuelle Raum wurde nicht gefunden."]
        else:
            ort = raum.name
            ausgaenge = [
                f"{richtungen[richtung]} ({'offen' if ausgang.ist_passierbar() else 'verschlossen'})"
                for richtung, ausgang in raum.sichtbare_ausgaenge().items()
            ]
            gegner = raum.enemy
            umgebung = [raum.beschreibung, "", f"Ausgänge: {', '.join(ausgaenge) or 'Keine'}",
                        "Am Boden: " + (", ".join(item.name for item in raum.items) or "Keine Gegenstände")]
            if gegner:
                umgebung.extend([f"Gegner: {gegner.name}{' (Endgegner)' if gegner.ist_boss else ''}",
                                 f"Leben: {self.lebensbalken(gegner, 12)}   Angriff: {gegner.schaden}"])
            else:
                umgebung.append("Gegner: Keine")
        abschnitte = [
            ("DER GEFANGENE", [*self.spalten(f"Name: {spieler.name}", f"Ort: {ort}"),
                               f"Leben: {self.lebensbalken(spieler)} (Max/Aktuell)"]),
            ("AUSRÜSTUNG", self._ausruestung(spieler)),
            ("IM SCHATTEN DER MAUERN", umgebung),
        ]
        if tutorial_hinweis:
            abschnitte.append(("DIE ERSTEN SCHRITTE", [tutorial_hinweis]))
        abschnitte.extend([
            ("SPUREN DEINES WEGES", list(ereignisse) or ["Dein Abenteuer beginnt."]),
            ("", ["[i] Inventar   [h] Hilfe   [nehmen]   [angreifen]"]),
        ])
        self._zeigen(self.TITEL, abschnitte)

    def inventar(self, spieler, items, meldung: str = "") -> None:
        self._zeigen("BEUTEL DES ABENTEURERS", [
            ("GEGENSTÄNDE", [
                *self.spalten(f"Leben: {spieler.max_hp}/{spieler.hp}", f"Gegenstände: {len(items)}"), "",
                *(self.item_liste(items, spieler) or ["Dein Inventar ist leer."]),
            ]),
            ("DEINE AUSRÜSTUNG", self._ausruestung(spieler)),
            ("", ["[b] Benutzen   [a] Ablegen   [z] Zurück", "[0, 1, ...] Gegenstandsdetails", meldung]),
        ])

    def auswahl(self, titel: str, frage: str, eintraege: list[str], meldung: str = "", *, status: str = "") -> None:
        kopf = [status, ""] if status else []
        self._zeigen(titel, [("AUSWAHL", [*kopf, frage, "", *eintraege]), ("", ["[z] Zurück", meldung])])

    def dialog(self, titel: str, zeilen: list[str], bedienung: str = "[z] Zurück", meldung: str = "") -> None:
        self._zeigen(titel, [("", zeilen), ("", [bedienung, meldung])])

    def hilfe(self, befehle, meldung: str = "") -> None:
        abschnitte = []
        for titel, eintraege in befehle:
            zeilen = []
            for befehl, beschreibung in eintraege:
                zeilen.extend(self.spalten(befehl, beschreibung))
            abschnitte.append((titel, zeilen))
        abschnitte.append(("AUSWAHLMENÜS", ["0, 1, 2, ...  Angezeigten Eintrag auswählen", "b / a         Im Inventar benutzen / ablegen", "z             Zurück oder abbrechen", "", "[z] Zurück zum Abenteuer", meldung]))
        self._zeigen("CHRONIK DER BEFEHLE", abschnitte)

    def spielende(self, game, sieg: bool, ereignisse, meldung: str = "", *, tutorial: bool = False) -> None:
        spieler = game.spieler
        raum = game.welt.get_room(spieler.aktueller_raum_id)
        titel = "DIE KETTEN SIND GEBROCHEN" if sieg else "DIE FINSTERNIS HAT DICH VERSCHLUNGEN"
        beschreibung = "Das letzte Hindernis ist gefallen. Du bist frei." if sieg else "Deine Reise endet in den Tiefen des Kerkers."
        if tutorial and sieg:
            titel = "DIE PRÜFUNG IST BESTANDEN"
            beschreibung = "Du hast das Tutorial abgeschlossen. Du bist bereit für das eigentliche Abenteuer."
        elif tutorial:
            titel = "DIE PRÜFUNG IST GESCHEITERT"
            beschreibung = "Beginne das Tutorial erneut oder lade einen Spielstand, um weiter zu üben."
        neustart = "[1] Tutorial neu starten" if tutorial and not sieg else "[1] Neues Abenteuer"
        self._zeigen(titel, [
            ("DEIN SCHICKSAL", [beschreibung, f"Leben: {self.lebensbalken(spieler)} (Max/Aktuell)",
                                f"Letzter Ort: {raum.name if raum else spieler.aktueller_raum_id}", f"Inventar: {len(spieler.inventar)} Gegenstände"]),
            ("LETZTE EREIGNISSE", list(ereignisse)),
            ("", ["[0] Hauptmenü", neustart, "[2] Spielstand laden", "[3] Spiel verlassen", meldung]),
        ])
