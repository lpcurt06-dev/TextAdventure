"""Gemeinsame Prüfregeln für Eingabewerte (A2).

Jede Funktion gibt den Wert unverändert zurück, wenn er gültig ist, und wirft
sonst einen ``ValueError`` mit deutscher Meldung. So steht jede Regel nur an
einer Stelle und wird von ``items.py`` und ``characters.py`` gemeinsam genutzt.
"""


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


if __name__ == "__main__":
    import doctest

    doctest.testmod(verbose=False)
