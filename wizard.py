# small helpers for the deploy wizards
import os

YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"


def ansi_on(): # colors in the windows console
    if os.name == "nt":
        os.system("")


def header(text):
    print()
    print(BLUE + "=" * 64 + RESET)
    print(BLUE + " " + text + RESET)
    print(BLUE + "=" * 64 + RESET)


def step(n, total, text):
    print()
    print(YELLOW + "[" + str(n) + "/" + str(total) + "] " + text + RESET)


def ask(text, default=None):
    if default is not None:
        answer = input(text + " [" + default + "]: ").strip()
        return answer or default

    return input(text + ": ").strip()


def choose(text, options, default=None):
    print(text)

    for number, (_, label) in enumerate(options, 1):
        print("  " + str(number) + ") " + label)

    hint = "choice"

    if default is not None:
        hint += " [" + str(default) + "]"

    picked = input(hint + ": ").strip()

    if not picked and default is not None:
        return default

    try:
        number = int(picked)
    except ValueError:
        number = 0

    if 1 <= number <= len(options):
        return options[number - 1][0]

    print("invalid choice, try again")
    return choose(text, options, default)


def yes_no(text, default=True):
    picked = input(text + (" [Y/n]: " if default else " [y/N]: ")).strip().lower()

    if not picked:
        return default

    return picked in ("y", "yes", "j", "ja")
