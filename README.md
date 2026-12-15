# PICO en DMZ deploy scripts

Twee Python-wizards om de pico en de dmz vanaf je pc bij te werken. Ze klonen de GitHub-repo en zetten de bestanden op het apparaat. Geen handwerk met scp of mpremote meer.

De data blijft via MQTT lopen:

```text
pico -> MQTT -> mosquitto op de dmz -> bridge.py -> worker
```

SSH wordt alleen gebruikt door `deploy_dmz.py` om bestanden over te zetten. De pico praat nooit direct met de dmz; die haalt z'n mqtt-login via discovery op het netwerk.

## inhoud

| bestand | wat het doet |
|---|---|
| `deploy_pico.py` | firmware en sensordrivers naar de pico |
| `deploy_dmz.py` | DMZ-repo naar de pi, venv en bridge herstarten |
| `wizard.py` | gedeelde prompt-helpers |
| `requirements.txt` | python-pakketten voor de scripts |
| `README.md` | dit bestand |

## installatie

```bash
git clone https://github.com/five-bit-unit-slop/deploy_scripts.git
cd deploy_scripts
python -m pip install -r requirements.txt
```

Je hebt Python 3.9 of nieuwer en Git nodig. Op Linux/macOS gebruik je `python3` als `python` niet bestaat.

## deploy_pico.py

```bash
python deploy_pico.py
python deploy_pico.py COM4
python deploy_pico.py COM4 pir,ldr
python deploy_pico.py --help
```

Zonder poort wacht het script tot er een pico op usb verschijnt. Je kunt hem dus eerst starten en dan pas inpluggen.

De wizard vraagt eerst welke sensoren eraan hangen: `knop`, `pir` en/of `ldr`. Leeg antwoorden betekent alles. Met het tweede argument sla je die vraag over, bijvoorbeeld `pir,ldr` of `1,3`. Daarna zie je een samenvatting en kun je nog stoppen voordat de pico aangepakt wordt.

Daarna doet het script dit:

1. Zoekt de pico op usb (of gebruikt de poort die je meegaf).
2. Kloont `https://github.com/five-bit-unit-slop/PICO.git` (`main`) naar een tijdelijke map.
3. Kopieert `main.py` en alle `drivers/*.py` naar de root van de pico.
4. Maakt een `config.py` met alleen een lege terugval-server en de gekozen sensoren. De mqtt-login staat er niet meer in: die haalt de pico via discovery bij de dmz. `main.py` importeert alleen de drivers van de gekozen sensoren.
5. Gooit `wifi.json` en `broker.json` weg, zodat de pico schoon in bluetooth setup mode begint.
6. Installeert `nus-server` in `/lib` op de pico.
7. Reset de pico. Hij adverteert daarna als `PICO_setup_ble`.

De dmz hoeft dus niet aan te staan of in de buurt te zijn om te flashen. Pas bij de onboarding (en daarna) heeft de pico de dmz nodig.

Let op: draait de dmz nog op een oude bridge die de login niet meestuurt, dan komt de pico wel op wifi maar niet op mqtt. Deploy dus eerst de nieuwe dmz-code zodra de dmz weer aan is, daarna pas onboarden.

Daarna doe je de wifi-onboarding via de tkinter app. De pico zoekt de dmz via udp, krijgt daar de broker en de mqtt-login, verbindt en publiceert op `pico/<apparaat>/output`. De bridge op de dmz leest dat en stuurt het naar de worker.

`config.py` wordt alleen tijdelijk gemaakt en niet in de repo gezet. Bestanden die niet van dit project zijn, zoals `max7219.py`, blijven op de pico staan.

## sensoren en pins

De pico-firmware ondersteunt drie sensoren. Deze pins horen erbij:

| sensor | signaalpin | voeding | GND |
|---|---|---|---|
| knop | GP14 (pin 19) | 3V3(OUT) (pin 36) | n.v.t. |
| PIR HC-SR501 | OUT naar GP0 (pin 1) | VCC naar VBUS (pin 40, 5V) | GND (pin 3 of 38) |
| LDR | GP26 / ADC0 (pin 31) | 3V3(OUT) (pin 36) via de LDR | GND (pin 38) via 10kΩ |

De knop zit tussen GP14 en 3V3(OUT) en gebruikt de interne pull-down. De LDR is een spanningsdeler: 3V3(OUT) naar de LDR, LDR naar GP26, GP26 met 10kΩ naar GND. Gebruik voor de 3.3V-kant 3V3(OUT) op pin 36, niet 3V3_EN op pin 37.

Zie [PICO/README.md](https://github.com/five-bit-unit-slop/PICO/blob/main/README.md) voor de volledige uitleg en de losse voorbeelden.

## deploy_dmz.py

```bash
python deploy_dmz.py                        # wizard vraagt soft of hard
python deploy_dmz.py hard                   # alles wissen en schoon opnieuw
python deploy_dmz.py soft espress0@dmz.local
python deploy_dmz.py hard espress0@dmz.local
python deploy_dmz.py --help
```

Zonder argumenten vraagt de wizard eerst om de modus, daarna om de ssh username, het wachtwoord en het adres. Geef je de modus al mee, dan slaat hij die vraag over. Geef je ook een target mee, dan slaat hij de username- en adresvraag over en vraagt hij alleen nog het wachtwoord. Bij `hard` komt er eerst een bevestiging, want dan gaat alles weg.

De ssh-verbinding gaat via `paramiko`, omdat de standaard `ssh` op Windows geen wachtwoord via de command line kan doen. De bestanden gaan via SFTP naar de dmz.

Er zijn twee modi:

- **soft** (standaard): de code wordt bijgewerkt, `config.json` en `.venv` blijven staan. Bestaat er nog geen venv, dan slaat soft het aanmaken over. Dit is de normale deploy.
- **hard**: `~/DMZ` gaat helemaal weg, inclusief `config.json` en `.venv`. Daarna zet het script alles schoon opnieuw neer en maakt het een nieuwe venv. De mosquitto-broker en systemd blijven staan.

Wil je in plaats van een wachtwoord een key gebruiken, zet dan `DMZ_KEY`:

```powershell
$env:DMZ_KEY="$HOME\.ssh\id_ed25519_dmz"
python deploy_dmz.py soft espress0@dmz.local
```

Op Linux/macOS gaat dat met `DMZ_KEY=~/.ssh/id_ed25519_dmz python deploy_dmz.py soft espress0@dmz.local`.

Beide modi doen dit:

1. Klonen `https://github.com/five-bit-unit-slop/DMZ.git` (`main`).
2. Controleren of `bridge.py` en `onboarding_server.py` parsen.
3. Sturen de repo als tar naar `~/DMZ`.
4. Draaien `pip install -r requirements.txt` in de venv (soft alleen als de venv al bestaat).
5. Herstarten de bridge via poort `5005`, of via `systemctl --user` / `sudo -n systemctl` als dat niet lukt.
6. Checken of `mqtt-bridge` actief is.

Na een hard reinstall is `config.json` weg. De bridge start dan in wachtstand en de onboarding-server blijft bereikbaar. Rond de onboarding af en zet daarna de mqtt-login opnieuw in `config.json`; die staat nergens anders meer. Zonder die login kan de pico wel discovery doen, maar niet publiceren. Draai daarna nog een keer de soft deploy (of herstart de service) om de nieuwe config te laden.

## veiligheid

- De scripts bewaren geen wachtwoorden. Het ssh-wachtwoord gaat via `getpass` en alleen naar de ssh-verbinding.
- `DMZ_KEY` is optioneel; zonder die variabele vraagt het script om een wachtwoord.
- De mqtt-login staat niet in deze repo. De pico haalt hem via udp-discovery bij de dmz. Die discovery stuurt de login als platte tekst over het lan, dus iedereen op dat netwerk kan hem opvragen.
- De ssh-hostkey wordt de eerste keer automatisch geaccepteerd. Op een netwerk dat je vertrouwt is dat prima, maar het is geen strikte hostkey-check.

## waarom dit werkt

- `bridge.py` start altijd `onboarding_server.py` mee. Die luistert op tcp/5005 en udp/5005.
- De tkinter app vindt de dmz via udp en stuurt de nieuwe config via tcp. De dmz houdt zijn eigen mqtt-gegevens.
- De pico hoeft alleen te weten hoe hij op wifi komt. De broker, de login en de rest gaan via udp discovery + mqtt. Zo kan de pico overal geflasht worden, ook als de dmz er nog niet is.
- Beide scripts klonen `main`. Wil je een andere branch of fork, pas dan `REPO` of `BRANCH` bovenin het script aan.

## als het niet werkt

- `mpremote`, `nus-server` of `paramiko` niet gevonden: `python -m pip install -r requirements.txt`
- COM-poort bezet: sluit Thonny of een andere seriele monitor en probeer opnieuw
- pico niet gevonden: check `mpremote connect list`, of geef de poort mee als argument
- pico krijgt geen mqtt-login: staat de dmz aan en zit de pico op dezelfde wifi? check udp/5005 op de dmz
- dmz niet bereikbaar: check het adres en of je met `ssh <username>@<adres>` op de dmz komt
- `ssh login mislukt`: check username en wachtwoord (of je `DMZ_KEY`)
- bridge herstart niet: check `journalctl -u mqtt-bridge -n 20` op de dmz
- na `hard` geen data: zet de mqtt-login terug in `config.json` en herstart de bridge met een soft deploy
