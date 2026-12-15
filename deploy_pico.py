import os
import shutil
import subprocess
import sys
import tempfile
import time

import wizard

if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
    print("gebruik: python deploy_pico.py [poort] [sensoren]")
    print("  poort: COM3 of /dev/ttyACM0, leeg = zelf zoeken")
    print("  sensoren: pir,ldr,button, leeg = alles")
    sys.exit(0)

#vars
REPO = "https://github.com/five-bit-unit-slop/PICO.git"
BRANCH = "main"
TOTAAL = 7
ALLES = ["pir", "ldr", "button"]
PORT = sys.argv[1] if len(sys.argv) > 1 else None
SENSOR_KEUZE = sys.argv[2] if len(sys.argv) > 2 else None
NAMEN = {
    "1": "button", "knop": "button", "button": "button",
    "2": "pir", "pir": "pir",
    "3": "ldr", "ldr": "ldr",
}

wizard.ansi_aan()
wizard.kop("pico flashen")

for tool in ("git", "mpremote", "nus-server"):
    if not shutil.which(tool):
        print(tool, "ontbreekt, run: pip install mpremote nus-server")
        sys.exit(1)


def lees_sensoren(tekst): # "1,ldr" -> ["ldr", "button"]
    gekozen = set()

    for deel in tekst.replace(" ", "").lower().split(","):
        if not deel:
            continue
        if deel not in NAMEN:
            print("onbekend, ik sla over:", deel)
        else:
            gekozen.add(NAMEN[deel])

    return [naam for naam in ALLES if naam in gekozen]


def kies_sensoren(): # welke drivers erop gaan, leeg = alles
    print("  1) knop   (gp14)")
    print("  2) pir    (gp0, hc-sr501)")
    print("  3) ldr    (gp26 / adc0)")
    tekst = wizard.vraag("nummers of namen, kommagescheiden, leeg = alles")

    if not tekst:
        return list(ALLES)

    gekozen = lees_sensoren(tekst)

    if not gekozen:
        print("niks herkend, ik pak alles")
        return list(ALLES)

    return gekozen


def pico_poort(): # eerste pico die aan usb hangt, wacht tot je hem inplugt
    gemeld = False

    while True:
        uit = subprocess.run(["mpremote", "connect", "list"], capture_output=True, text=True).stdout
        for regel in uit.splitlines():
            if "2e8a" in regel: # raspberry pi usb id
                return regel.split()[0]
        if not gemeld:
            print("wacht op de pico, plug hem in via usb...")
            gemeld = True
        time.sleep(2)


def mpremote(*args):
    subprocess.run(["mpremote", "connect", PORT, *args], check=True)


# stap 1: sensoren
wizard.stap(1, TOTAAL, "welke sensoren hangen eraan?")

if SENSOR_KEUZE is not None:
    SENSOREN = lees_sensoren(SENSOR_KEUZE)
else:
    SENSOREN = kies_sensoren()

if not SENSOREN:
    print("geen geldige sensoren opgegeven")
    sys.exit(1)

# stap 2: poort
wizard.stap(2, TOTAAL, "pico zoeken")
PORT = PORT or pico_poort()
print("gevonden op", PORT)

# nog even checken voordat we de pico aanpakken
wizard.kop("klopt dit?")

print("poort:    ", PORT)
print("sensoren: ", ", ".join(SENSOREN))
print()
print("de wifi- en brokergegevens op de pico gaan weg, hij start daarna in bluetooth setup")

if not wizard.ja("flashen?", True):
    print("gestopt")
    sys.exit(0)

# mqtt-login hoeft er niet op: die haalt de pico via discovery bij de dmz

with tempfile.TemporaryDirectory() as tmp:
    repo = os.path.join(tmp, "PICO")
    wizard.stap(3, TOTAAL, "pico repo klonen")
    subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", BRANCH, REPO, repo], check=True)

    wizard.stap(4, TOTAAL, "bestanden naar de pico kopieren")
    mpremote("fs", "cp", os.path.join(repo, "main.py"), ":main.py")

    drivers = os.path.join(repo, "drivers")

    for naam in os.listdir(drivers):
        if naam.endswith(".py"):
            mpremote("fs", "cp", os.path.join(drivers, naam), ":" + naam)

    wizard.stap(5, TOTAAL, "config schrijven")

    config_tekst = (
        "# mqtt-login komt via discovery bij de dmz, dit is alleen de terugval\n"
        "mqtt_server = \"\"\n\n"
        "# sensoren die bij het flashen gekozen zijn\n"
        "sensoren = " + repr(SENSOREN) + "\n"
    )

    config_pad = os.path.join(tmp, "config.py")

    with open(config_pad, "w", encoding="utf-8") as f:
        f.write(config_tekst)

    mpremote("fs", "cp", config_pad, ":config.py")

    # schoon beginnen, pico moet weer in bluetooth setup mode wachten
    mpremote("exec", "import os; [os.remove(f) for f in ('wifi.json','broker.json') if f in os.listdir()]")

    wizard.stap(6, TOTAAL, "nus-server op de pico zetten")
    subprocess.run(["nus-server", "install", "--port", PORT], check=True)

    wizard.stap(7, TOTAAL, "resetten")
    mpremote("reset")

wizard.kop("klaar")

print("pico staat schoon in bluetooth setup als PICO_setup_ble")
print("sensoren:", ", ".join(SENSOREN))
