import getpass
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

import wizard

if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
    print("gebruik: python deploy_dmz.py [soft|hard] [username@adres]")
    print("  soft: code bijwerken, config.json en .venv blijven staan")
    print("  hard: alles in ~/DMZ wissen en schoon opnieuw")
    sys.exit(0)

#vars
REPO = "https://github.com/five-bit-unit-slop/DMZ.git"
BRANCH = "main"
MAP = "~/DMZ"
TOTAAL = 9
MODUS = None
DOEL = None

if len(sys.argv) > 1:
    if sys.argv[1] in ("soft", "hard"):
        MODUS = sys.argv[1]
        DOEL = sys.argv[2] if len(sys.argv) > 2 else None
    else: # oude aanroep: python deploy_dmz.py espress0@dmz
        DOEL = sys.argv[1]

wizard.ansi_aan()
wizard.kop("dmz deploy")

if not shutil.which("git"):
    print("git ontbreekt, dien je eerst te installeren sufferd")
    sys.exit(1)

try:
    import paramiko
except ImportError:
    print("paramiko ontbreekt, run: pip install paramiko")
    sys.exit(1)

# stap 1: modus
wizard.stap(1, TOTAAL, "kies de modus")

if MODUS is None:
    MODUS = wizard.kies(
        "soft laat config.json en .venv staan, hard wist alles",
        [
            ("soft", "soft   code bijwerken, config en venv blijven staan"),
            ("hard", "hard   alles wissen en schoon opnieuw"),
        ],
        1,
    )

print("modus:", MODUS)

if MODUS == "hard":
    print()
    print("let op: alles in " + MAP + " gaat weg, inclusief config.json en .venv")
    print("de mqtt-login moet je daarna opnieuw instellen")

    if not wizard.ja("weet je het zeker?", False):
        print("gestopt")
        sys.exit(0)

# stap 2: ssh gegevens
wizard.stap(2, TOTAAL, "ssh gegevens")

if DOEL and "@" in DOEL:
    GEBRUIKER, ADRES = DOEL.split("@", 1)
elif DOEL:
    GEBRUIKER, ADRES = "espress0", DOEL
else:
    GEBRUIKER = wizard.vraag("ssh username", "espress0")
    ADRES = wizard.vraag("dmz adres")

    if not ADRES:
        print("geen adres opgegeven")
        sys.exit(1)

KEY = os.environ.get("DMZ_KEY") # optioneel, anders vragen we een wachtwoord
WACHTWOORD = None

if KEY:
    print("key:", KEY)
else:
    WACHTWOORD = getpass.getpass("wachtwoord voor " + GEBRUIKER + "@" + ADRES + ": ")

print("dmz:", GEBRUIKER + "@" + ADRES)

# stap 3: verbinden
wizard.stap(3, TOTAAL, "verbinden")

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    if KEY:
        client.connect(ADRES, username=GEBRUIKER, key_filename=KEY, timeout=10)
    else:
        client.connect(ADRES, username=GEBRUIKER, password=WACHTWOORD, timeout=10)
except paramiko.AuthenticationException:
    print("ssh login mislukt, check username en wachtwoord")
    sys.exit(1)
except Exception as e:
    print("ssh verbinden mislukt:", e)
    sys.exit(1)

print("verbonden")


def ssh(cmd, invoer=None, check=True):
    stdin, stdout, stderr = client.exec_command(cmd)

    if invoer is not None:
        if isinstance(invoer, str):
            invoer = invoer.encode()
        stdin.write(invoer)
        stdin.channel.shutdown_write()

    uit = stdout.read().decode("utf-8", "replace")
    fout = stderr.read().decode("utf-8", "replace")
    status = stdout.channel.recv_exit_status()

    if check and status != 0:
        raise RuntimeError(fout.strip() or ("commando mislukt: " + cmd))

    return status, uit, fout


heeft_config = False

try:
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "DMZ")
        wizard.stap(4, TOTAAL, "dmz repo klonen")
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", BRANCH, REPO, repo], check=True)

        # ff checken of de code uberhaupt wel runt voordat we de bridge slopen
        for naam in ("bridge.py", "onboarding_server.py"):
            with open(os.path.join(repo, naam), encoding="utf-8") as f:
                compile(f.read(), naam, "exec")

        buf = io.BytesIO()

        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for naam in os.listdir(repo):
                if naam in (".git", "__pycache__"):
                    continue
                tar.add(os.path.join(repo, naam), arcname=naam)

        wizard.stap(5, TOTAAL, "bestanden naar de dmz sturen")
        buf.seek(0)
        sftp = client.open_sftp()

        try:
            sftp.putfo(buf, "/tmp/dmz-deploy.tar.gz")
        finally:
            sftp.close()

        wizard.stap(6, TOTAAL, "uitpakken in " + MAP)

        if MODUS == "hard": # alles weg, ook config.json en .venv
            uitpakken = "rm -rf " + MAP + " && mkdir -p " + MAP
        else: # code overschrijven, config.json en .venv blijven staan
            uitpakken = "mkdir -p " + MAP

        ssh(uitpakken + " && tar -xzf /tmp/dmz-deploy.tar.gz -C " + MAP + " && rm -f /tmp/dmz-deploy.tar.gz", check=True)

        venv = MAP + "/.venv"
        wizard.stap(7, TOTAAL, "python omgeving")

        if MODUS == "hard":
            print("schone venv maken...")
            ssh("python3 -m venv " + venv + " && " + venv + "/bin/python3 -m pip install -q --disable-pip-version-check -r " + MAP + "/requirements.txt", check=True)
        elif ssh("test -x " + venv + "/bin/python3", check=False)[0] == 0:
            print("requirements checken...")
            ssh(venv + "/bin/python3 -m pip install -q --disable-pip-version-check -r " + MAP + "/requirements.txt", check=True)
        else:
            print("geen .venv gevonden, soft slaat m over")

        heeft_config = ssh("test -f " + MAP + "/config.json", check=False)[0] == 0

        if not heeft_config:
            print("geen config.json op de dmz")

            if MODUS == "hard":
                print("hard heeft alles gewist. De bridge wacht op de onboarding; de mqtt-login moet je daarna nog zelf instellen.")
            else:
                print("doe eerst de onboarding via de tkinter app")

        wizard.stap(8, TOTAAL, "bridge herstarten")
        herstart = False

        if heeft_config:
            # setup poort triggert de bridge om zichzelf te herstarten met de nieuwe code
            code = r'''import json, os, socket
c = json.load(open(os.path.expanduser("__MAP__/config.json")))
s = socket.create_connection(("127.0.0.1", 5005), timeout=10)
s.sendall((json.dumps(c, separators=(",", ":")) + "\n").encode())
print(s.recv(1024).decode().strip())
s.close()
'''.replace("__MAP__", MAP)
            status, uit, fout = ssh("python3 -", invoer=code, check=False)

            if status == 0:
                print("bridge herstart:", uit.strip())
                herstart = True
            else:
                print("kon bridge niet herstarten via de setup poort")

        if not herstart: # hard heeft geen config, dus dan via de service
            for cmd in ("systemctl --user restart mqtt-bridge", "sudo -n systemctl restart mqtt-bridge"):
                if ssh(cmd, check=False)[0] == 0:
                    print("service herstart via:", cmd)
                    herstart = True
                    break

            if not herstart:
                print("kon de service niet herstarten, reboot de dmz of start mqtt-bridge zelf")

        wizard.stap(9, TOTAAL, "status checken")
        status, uit, fout = ssh("sleep 2; systemctl is-active mqtt-bridge 2>/dev/null || systemctl --user is-active mqtt-bridge 2>/dev/null", check=False)
        print("mqtt-bridge:", uit.strip() or "onbekend")
finally:
    client.close()

wizard.kop("klaar")

if heeft_config:
    print("de dmz draait de nieuwe code")
else:
    print("de code staat op de dmz, maar er is nog geen config.json")
    print("rond de onboarding af en zet daarna de mqtt-login in config.json")
