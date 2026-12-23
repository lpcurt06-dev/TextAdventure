"""Tutorialwelt und kontextabhängige Aufgaben für die erste Kerkerprüfung."""

from pathlib import Path

from game.characters import Player
from game.game import Game
from game.world import WorldRepository


def erstelle_tutorialspiel() -> Game:
    welt_pfad = Path(__file__).resolve().parents[1] / "savegames" / "welten" / "tutorialwelt.json"
    welt = WorldRepository(welt_pfad).lade_welt()
    spieler = Player("Gefangener", 10, welt.start_raum_id, hp=6)
    return Game(welt, spieler)


def ist_tutorial(spiel: Game) -> bool:
    """Die Welt-IDs bleiben auch beim Speichern und Laden erhalten."""
    return (spiel.welt.start_raum_id == "tutorial_zelle"
            and spiel.welt.spielziel_raum_id == "tutorial_hof")


def _fundort(spiel: Game, item_id: str) -> str | None:
    return next((raum.name for raum in spiel.welt.raeume.values() if raum.item_finden(item_id)), None)


def hinweis(spiel: Game) -> str:
    """Leitet die nächste Aufgabe aus Raum, Gegenständen und Spielerstatus ab."""
    if not ist_tutorial(spiel):
        return ""

    spieler = spiel.spieler
    raum = spiel.welt.get_room(spieler.aktueller_raum_id)
    match spieler.aktueller_raum_id:
        case "tutorial_zelle":
            erkundung = "Schritt 1/5 – Erkundung\n'Umsehen' beschreibt den Raum, 'hilfe' zeigt alle Befehle. Mit 'z' verlässt du Menüs.\n"
            if spieler.item_finden("tutorial_stein"):
                aufgabe = "Öffne 'inventar', untersuche den Stein mit seiner Nummer und lege ihn mit 'ablegen' wieder ab."
            else:
                aufgabe = "Übe mit dem Stein 'nehmen', 'inventar' und 'ablegen'. Wähle Gegenstände über ihre Nummer."
            return (erkundung + aufgabe + "\nBewegung: n = Norden, s = Süden, o = Osten, w = Westen. "
                    "Gehe anschließend mit 'n' in die Siegelkammer.")
        case "tutorial_siegelkammer":
            schritt = "Schritt 2/5 – Ein verschlossener Ausgang\n"
            if raum.get_ausgang("osten").ist_passierbar():
                return schritt + "Das Gitter ist offen. Gehe mit 'o' in die Waffenkammer. Mit 's' gelangst du zurück."
            if spieler.item_finden("tutorial_schluessel"):
                return schritt + "Du hast den Runenschlüssel. Gib 'benutzen' ein, wähle ihn aus und öffne das Gitter."
            ort = _fundort(spiel, "tutorial_schluessel")
            return schritt + f"Nutze 'nehmen', um den Runenschlüssel in {ort or 'der Siegelkammer'} aufzunehmen."
        case "tutorial_waffenkammer":
            schritt = "Schritt 3/5 – Ausrüstung und Heilung\n"
            ausruestungs_ids = ("tutorial_schwert", "tutorial_ruestung", "tutorial_trank")
            gegenstaende = ", ".join(item.name for item in raum.items if item.item_id in ausruestungs_ids)
            if gegenstaende:
                return schritt + f"Nimm die benötigten Gegenstände auf: {gegenstaende}. Wähle jeweils ihre Nummer."
            if spieler.waffe is None:
                ort = _fundort(spiel, "tutorial_schwert")
                if ort:
                    return schritt + f"Hole das Übungsschwert aus {ort}, bevor du es ausrüstest."
                return schritt + "Rüste das Übungsschwert mit 'benutzen' aus. Der Gesamtangriff steigt."
            if spieler.ruestung is None:
                ort = _fundort(spiel, "tutorial_ruestung")
                if ort:
                    return schritt + f"Hole die Übungsrüstung aus {ort}, bevor du sie ausrüstest."
                return schritt + "Rüste die Übungsrüstung mit 'benutzen' aus. Ihr Schutz verringert eingehenden Schaden."
            if spieler.item_finden("tutorial_trank") and spieler.hp < spieler.max_hp:
                return schritt + "Nutze den Heiltrank mit 'benutzen'. Die Heilungsvorschau zeigt dir, wie viele Lebenspunkte du zurückerhältst."
            return schritt + "Deine Ausrüstung ist angelegt. Prüfe sie mit 'inventar'. Gehe dann mit 's' in das Archiv."
        case "tutorial_archiv":
            return ("Schritt 4/5 – Spielstände\nÜbe 'speichern' mit einem eigenen Namen und 'laden' über die Nummer des Spielstands. "
                    "Mit 'quit' und anschließender Bestätigung kannst du das Spiel verlassen. Mit 'n' brichst du die Bestätigung ab. "
                    "Wenn du bereit bist, gehe mit 'o' zur Prüfung.")
        case "tutorial_hof":
            schritt = "Schritt 5/5 – Kampf\n"
            if spieler.waffe is None or spieler.ruestung is None:
                return schritt + "Du kannst mit 'w' zur Vorbereitung zurückkehren. Rüste dich aus, bevor du den Runenwächter mit 'angreifen' herausforderst."
            return (schritt + "Gib 'angreifen' (oder 'a') ein. Der Wächter schlägt zurück, solange er lebt. "
                    "Deine Rüstung schützt dich. Besiege ihn, um das Tutorial abzuschließen.")
        case _:
            return "Nutze 'hilfe', um die Befehle nachzuschlagen."
