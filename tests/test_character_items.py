"""Szenarien an der Grenze zwischen Team 2 und der Spielwelt."""

import unittest

from characters import Enemy, Player
from game.game import Game
from game.world import Exit, GameWorld, Room
from items import Armor, HealingPotion, Key, Weapon, item_aus_dict


class CharacterItemIntegrationTests(unittest.TestCase):
    def test_schluessel_oeffnet_tuer_und_spieler_erreicht_ziel(self):
        schluessel = Key("tor_key", "Torschlüssel", "Ein eiserner Schlüssel.", "tor")
        ausgang = Exit("tor", "ausgang", verschlossen=True)
        zelle = Room("zelle", "Zelle", "Eine dunkle Zelle.", {"osten": ausgang}, [schluessel], None)
        ziel = Room("ausgang", "Ausgang", "Frische Luft.", {}, [], None)
        welt = GameWorld({"zelle": zelle, "ausgang": ziel}, "zelle", "ausgang")
        spiel = Game(welt, Player("Ada", 10, "zelle"))

        self.assertIn("verschlossen", spiel.gehe("osten"))
        self.assertIn("aufgenommen", spiel.nehmen("tor_key"))
        self.assertIsNone(zelle.item_finden("tor_key"))
        self.assertIn("öffnest", spiel.benutzen("tor_key"))
        self.assertTrue(ausgang.ist_passierbar())
        self.assertIn("gewonnen", spiel.gehe("osten"))

    def test_heiltrank_wird_nur_bei_heilung_verbraucht(self):
        trank = HealingPotion("trank", "Heiltrank", "Heilt Wunden.", 4)
        figur = Player("Ada", 10, "zelle", inventar=[trank])

        self.assertIn("bereits voll", trank.benutze(figur, None))
        self.assertIs(figur.item_finden("trank"), trank)
        figur.schaden_erhalten(5)
        self.assertIn("4 Lebenspunkte", trank.benutze(figur, None))
        self.assertEqual(figur.hp, 9)
        self.assertIsNone(figur.item_finden("trank"))

    def test_ausruestung_schaden_und_spieler_rundreise(self):
        waffe = Weapon("schwert", "Schwert", "Eine Klinge.", 3)
        ruestung = Armor("panzer", "Panzer", "Ein Brustpanzer.", 2)
        figur = Player("Ada", 10, "zelle", inventar=[waffe, ruestung])
        grundschaden = figur.get_schaden_wert()

        self.assertIn("rüstest", waffe.benutze(figur, None))
        waffe.benutze(figur, None)
        self.assertEqual(figur.get_schaden_wert(), grundschaden + 3)
        ruestung.benutze(figur, None)
        gegner = Enemy("Wächter", 6, 4)
        self.assertEqual(gegner.angreifen(figur), 2)
        self.assertEqual(figur.hp, 8)

        kopie = Player.from_dict(figur.to_dict())
        self.assertEqual(kopie.get_schaden_wert(), figur.get_schaden_wert())
        self.assertEqual(kopie.ruestung.item_id, "panzer")
        self.assertEqual(kopie.hp, 8)
        self.assertEqual(kopie.item_ablegen("schwert").item_id, "schwert")
        self.assertEqual(kopie.get_schaden_wert(), grundschaden)

    def test_itemtyp_rundreise_und_unbekannter_typ(self):
        item = Key("k1", "Schlüssel", "Öffnet das Tor.", "tor")
        kopie = item_aus_dict(item.to_dict())
        self.assertIsInstance(kopie, Key)
        self.assertEqual(kopie.oeffnet_exit_id, "tor")
        with self.assertRaises(ValueError):
            item_aus_dict({"typ": "unbekannt"})


if __name__ == "__main__":
    unittest.main()
