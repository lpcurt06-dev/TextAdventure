<div align="center">

# TextAdventure

**Ein textbasiertes Dungeon-Abenteuer in Python**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Interface](https://img.shields.io/badge/Interface-Terminal-30363D)
![Data](https://img.shields.io/badge/Persistenz-JSON-555555)
![Projekt](https://img.shields.io/badge/Projekt-DHBW-B71C1C)

</div>

## Über das Spiel

Als Gefangener findest du dich in einem Dungeon wieder. Erkunde die Räume, sammle Gegenstände, öffne verschlossene Wege und stelle dich deinen Gegnern. Dein Ziel ist es, einen Weg aus dem Dungeon zu finden.

Das Spiel wurde als Studienprojekt im Modul **Grundlagen Programmierung** an der DHBW entwickelt. Im Mittelpunkt steht die praktische Anwendung der objektorientierten Programmierung.

## Funktionen

- Erkundung einer zusammenhängenden Spielwelt
- Kämpfe gegen Gegner mit Lebenspunkten und Ausrüstung
- Inventar mit Schlüsseln, Heiltränken, Waffen und Rüstungen
- Interaktives Tutorial und eigenständige Hauptwelt
- Textbasierte Benutzeroberfläche mit Statusanzeigen und Menüs
- Speichern und Laden von Spielständen im JSON-Format

## Spiel starten

Voraussetzung: Python 3.10 oder neuer (empfohlen) und ein UTF-8-fähiges Terminal.

```bash
git clone https://github.com/lpcurt06-dev/TextAdventure.git
cd TextAdventure
python main.py
```

Unter Linux kann je nach Installation stattdessen `python3 main.py` verwendet werden. Über das Hauptmenü lässt sich das Tutorial oder das Hauptspiel starten.

## Steuerung

| Befehl | Funktion |
| --- | --- |
| `n`, `s`, `o`, `w` | In eine Himmelsrichtung gehen |
| `u` | Raum untersuchen |
| `ne` / `ab` | Gegenstand aufnehmen / ablegen |
| `b` | Gegenstand benutzen oder ausrüsten |
| `i` | Inventar öffnen |
| `a` | Gegner angreifen |
| `sp` / `l` | Spielstand speichern / laden |
| `h` | Befehlsübersicht anzeigen |
| `q` | Spiel beenden |

## Projektstruktur

```text
TextAdventure/
├── main.py                     # Einstiegspunkt
├── game/
│   ├── characters.py           # Spieler und Gegner
│   ├── game.py                 # Spiellogik
│   ├── game_controller.py      # Eingabe und Spielablauf
│   ├── hud.py                  # Terminal-Oberfläche
│   ├── items.py                # Gegenstände und Ausrüstung
│   ├── tutorial.py             # Tutorial
│   └── world.py                # Räume und Spielwelt
├── save_game_repository.py      # Spielstandverwaltung
└── savegames/
    └── welten/
        ├── hauptwelt.json
        └── tutorialwelt.json
```

## Technischer Schwerpunkt

Die Spielwelt, Spielfiguren und Gegenstände werden durch eigenständige Klassen modelliert. Vererbung und Polymorphie ermöglichen unterschiedliche Gegenstandstypen mit individuellen Funktionen. Die Spiellogik, Benutzereingabe, Darstellung und Persistenz sind in separate Module aufgeteilt.

---

<div align="center">

Studienprojekt · Grundlagen Programmierung · DHBW

</div>
