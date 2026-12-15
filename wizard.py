# kleine helpers voor de deploy-wizards
import os

GEEL = "\033[93m"
BLAUW = "\033[94m"
RESET = "\033[0m"


def ansi_aan(): # truecolor/anSI in de windows console
    if os.name == "nt":
        os.system("")


def kop(tekst):
    print()
    print(BLAUW + "=" * 64 + RESET)
    print(BLAUW + " " + tekst + RESET)
    print(BLAUW + "=" * 64 + RESET)


def stap(n, totaal, tekst):
    print()
    print(GEEL + "[" + str(n) + "/" + str(totaal) + "] " + tekst + RESET)


def vraag(tekst, standaard=None):
    if standaard is not None:
        antwoord = input(tekst + " [" + standaard + "]: ").strip()
        return antwoord or standaard

    return input(tekst + ": ").strip()


def kies(tekst, opties, standaard=None):
    print(tekst)

    for nummer, (_, label) in enumerate(opties, 1):
        print("  " + str(nummer) + ") " + label)

    hint = "keuze"

    if standaard is not None:
        hint += " [" + str(standaard) + "]"

    keuze = input(hint + ": ").strip()

    if not keuze and standaard is not None:
        return standaard

    try:
        nummer = int(keuze)
    except ValueError:
        nummer = 0

    if 1 <= nummer <= len(opties):
        return opties[nummer - 1][0]

    print("ongeldige keuze, probeer nog een keer")
    return kies(tekst, opties, standaard)


def ja(tekst, standaard=True):
    keuze = input(tekst + (" [J/n]: " if standaard else " [j/N]: ")).strip().lower()

    if not keuze:
        return standaard

    return keuze in ("j", "ja", "y", "yes")
