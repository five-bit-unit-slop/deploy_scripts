import getpass
import io
import ipaddress
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

import wizard

if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
    print("usage: python deploy_dmz.py [soft|hard] [username@host]")
    print("  soft: update the code, keep config.json and .venv")
    print("  hard: wipe everything in ~/DMZ and start clean")
    sys.exit(0)

#vars
REPO = "https://github.com/five-bit-unit-slop/DMZ.git"
BRANCH = "main"
REMOTE_DIR = None
TOTAL = 9
MODE = None
TARGET = None
SUDO_PASSWORD = None
MQTT_USERNAME = "aegis-pico"
MQTT_HOST = "127.0.0.1"
MQTT_PORT = 1883
BANNER = """                       \033[38;2;224;224;224m. +..
  \033[38;2;178;229;88m:\033[38;2;140;229;36m@\033[38;2;127;229;6m@\033[38;2;131;229;13m@\033[38;2;129;229;7m@\033[38;2;130;229;11m@\033[38;2;129;229;18m@\033[38;2;127;229;12m@\033[38;2;127;229;14m@\033[38;2;130;229;17m@\033[38;2;127;229;10m@\033[38;2;126;229;8m@\033[38;2;127;229;11m@\033[38;2;124;229;16m@\033[38;2;133;229;18m@\033[38;2;125;229;14m@\033[38;2;122;229;15m@\033[38;2;128;229;26m#\033[38;2;127;229;20m#\033[38;2;131;229;32m%\033[38;2;128;229;13m%\033[38;2;131;229;18m*\033[38;2;128;229;51m:\033[38;2;133;229;62m.\033[38;2;224;224;224m.      \033[38;2;160;229;60m*\033[38;2;135;229;25m@\033[38;2;126;229;11m@\033[38;2;131;229;9m@\033[38;2;130;229;10m@\033[38;2;131;229;15m@\033[38;2;127;229;23m@\033[38;2;119;229;10m@\033[38;2;131;229;33m#\033[38;2;127;229;50m%\033[38;2;174;229;69m*\033[38;2;115;229;42m+            \033[38;2;173;229;84m.\033[38;2;137;229;94m+\033[38;2;155;229;15m#\033[38;2;129;229;10m@\033[38;2;126;229;13m@\033[38;2;122;229;11m@\033[38;2;125;229;13m@\033[38;2;127;229;15m@\033[38;2;126;229;12m@\033[38;2;130;229;15m@\033[38;2;121;229;13m@\033[38;2;133;229;39m% \033[38;2;160;229;50m@\033[38;2;124;229;4m@\033[38;2;132;229;16m@\033[38;2;125;229;14m@\033[38;2;124;229;10m@\033[38;2;125;229;11m@\033[38;2;127;229;18m@\033[38;2;123;229;18m@\033[38;2;127;229;14m@\033[38;2;131;229;14m@\033[38;2;138;229;21m@\033[38;2;135;229;19m@\033[38;2;129;229;15m@\033[38;2;124;229;12m@\033[38;2;127;229;13m@\033[38;2;128;229;11m@\033[38;2;127;229;13m@\033[38;2;129;229;14m@\033[38;2;129;229;13m@\033[38;2;126;229;8m@\033[38;2;127;229;15m@\033[38;2;124;229;5m@\033[38;2;132;229;11m@\033[38;2;124;229;10m@\033[38;2;124;229;0m@\033[38;2;128;229;14m@\033[38;2;131;229;19m@\033[38;2;133;229;59m+\033[0m
  \033[38;2;180;229;84m:\033[38;2;127;229;15m@\033[38;2;122;229;3m@\033[38;2;126;229;10m@\033[38;2;126;229;0m@\033[38;2;122;229;2m@\033[38;2;130;229;10m@\033[38;2;127;229;2m@\033[38;2;128;229;3m@\033[38;2;127;229;10m@\033[38;2;122;229;6m@\033[38;2;121;229;0m@\033[38;2;122;229;1m@@\033[38;2;126;229;2m@\033[38;2;123;229;0m@\033[38;2;126;229;5m@\033[38;2;128;229;4m@\033[38;2;126;229;0m@\033[38;2;126;229;8m@\033[38;2;122;229;3m@\033[38;2;122;229;1m@\033[38;2;120;229;2m@\033[38;2;130;229;17m@\033[38;2;129;229;23m@\033[38;2;139;229;44m%\033[38;2;137;229;64m:    \033[38;2;167;229;60m*\033[38;2;136;229;17m@\033[38;2;120;229;0m@\033[38;2;121;229;0m@\033[38;2;122;229;5m@\033[38;2;123;229;3m@\033[38;2;120;229;22m@\033[38;2;119;229;67m:\033[38;2;224;224;224m:\033[38;2;161;229;99m:\033[38;2;159;229;45m*\033[38;2;116;229;0m@\033[38;2;127;229;40m#          \033[38;2;172;229;51m+\033[38;2;132;229;31m@\033[38;2;123;229;53m*\033[38;2;142;229;21m@\033[38;2;127;229;0m@\033[38;2;124;229;1m@\033[38;2;122;229;0m@\033[38;2;125;229;0m@@@\033[38;2;126;229;7m@\033[38;2;119;229;5m@\033[38;2;128;229;28m% \033[38;2;154;229;44m@\033[38;2;126;229;0m@\033[38;2;129;229;0m@\033[38;2;121;229;0m@\033[38;2;126;229;0m@\033[38;2;127;229;0m@\033[38;2;124;229;0m@\033[38;2;128;229;4m@\033[38;2;124;229;0m@\033[38;2;122;229;0m@\033[38;2;124;229;4m@\033[38;2;122;229;0m@\033[38;2;123;229;0m@\033[38;2;126;229;4m@\033[38;2;125;229;4m@\033[38;2;123;229;0m@\033[38;2;126;229;5m@\033[38;2;125;229;2m@\033[38;2;124;229;0m@@\033[38;2;123;229;1m@\033[38;2;123;229;0m@\033[38;2;128;229;3m@\033[38;2;123;229;1m@\033[38;2;121;229;0m@\033[38;2;127;229;1m@\033[38;2;126;229;11m@\033[38;2;126;229;60m+\033[0m
  \033[38;2;177;229;78m:\033[38;2;136;229;22m@\033[38;2;119;229;0m@\033[38;2;121;229;1m@\033[38;2;129;229;0m@\033[38;2;119;229;1m@\033[38;2;127;229;6m@\033[38;2;123;229;0m@\033[38;2;124;229;0m@\033[38;2;123;229;2m@\033[38;2;121;229;2m@\033[38;2;122;229;0m@@\033[38;2;121;229;0m@\033[38;2;121;229;1m@\033[38;2;121;229;0m@\033[38;2;125;229;0m@\033[38;2;127;229;0m@@\033[38;2;126;229;0m@\033[38;2;120;229;0m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;124;229;0m@\033[38;2;123;229;0m@\033[38;2;124;229;3m@\033[38;2;129;229;7m@\033[38;2;118;229;5m@\033[38;2;120;229;25m+  \033[38;2;158;229;58m*\033[38;2;130;229;14m@\033[38;2;118;229;0m@@\033[38;2;114;229;2m@\033[38;2;158;229;58m+\033[38;2;224;224;224m:*@+\033[38;2;175;229;60m+\033[38;2;121;229;2m@\033[38;2;119;229;0m@\033[38;2;118;229;9m@\033[38;2;126;229;31m+       \033[38;2;224;224;224m:\033[38;2;157;229;32m*\033[38;2;133;229;15m@\033[38;2;111;229;45m*\033[38;2;135;229;12m@\033[38;2;122;229;2m@\033[38;2;121;229;0m@@\033[38;2;123;229;0m@\033[38;2;125;229;1m@\033[38;2;124;229;0m@\033[38;2;124;229;3m@\033[38;2;116;229;4m@\033[38;2;124;229;29m% \033[38;2;156;229;45m@\033[38;2;123;229;0m@\033[38;2;127;229;0m@\033[38;2;119;229;0m@\033[38;2;126;229;0m@\033[38;2;128;229;0m@\033[38;2;119;229;0m@\033[38;2;124;229;3m@\033[38;2;122;229;0m@@@@\033[38;2;120;229;0m@\033[38;2;121;229;2m@\033[38;2;121;229;1m@\033[38;2;121;229;0m@\033[38;2;121;229;1m@\033[38;2;122;229;0m@@@@@@@\033[38;2;124;229;5m@\033[38;2;120;229;0m@\033[38;2;119;229;6m@\033[38;2;134;229;80m+\033[0m
  \033[38;2;175;229;70m+\033[38;2;136;229;21m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;124;229;0m@\033[38;2;121;229;0m@\033[38;2;123;229;6m@\033[38;2;120;229;0m@@\033[38;2;121;229;4m@\033[38;2;128;229;11m@\033[38;2;130;229;31m#\033[38;2;140;229;26m#\033[38;2;137;229;39m#\033[38;2;133;229;32m#\033[38;2;136;229;27m#\033[38;2;131;229;8m@\033[38;2;124;229;3m@\033[38;2;121;229;0m@\033[38;2;127;229;8m@\033[38;2;124;229;5m@\033[38;2;124;229;0m@\033[38;2;125;229;0m@\033[38;2;121;229;0m@@\033[38;2;121;229;1m@\033[38;2;120;229;0m@\033[38;2;121;229;5m@\033[38;2;111;229;10m@\033[38;2;125;229;50m% \033[38;2;157;229;51m*\033[38;2;128;229;12m@\033[38;2;115;229;0m@\033[38;2;126;229;6m@\033[38;2;121;229;19m@\033[38;2;224;224;224m+@@@%\033[38;2;192;229;56m+\033[38;2;123;229;14m@\033[38;2;129;229;0m@\033[38;2;127;229;6m@\033[38;2;130;229;10m@\033[38;2;130;229;29m#     \033[38;2;224;224;224m+#+:\033[38;2;141;229;108m+\033[38;2;148;229;19m@\033[38;2;128;229;8m@\033[38;2;122;229;3m@\033[38;2;117;229;0m@\033[38;2;121;229;0m@\033[38;2;119;229;0m@\033[38;2;117;229;0m@\033[38;2;118;229;0m@\033[38;2;123;229;11m@\033[38;2;124;229;31m% \033[38;2;164;229;63m*\033[38;2;125;229;19m*\033[38;2;126;229;15m*\033[38;2;129;229;16m*\033[38;2;135;229;22m*\033[38;2;134;229;23m*\033[38;2;129;229;23m*\033[38;2;127;229;25m*\033[38;2;129;229;23m*\033[38;2;139;229;28m*\033[38;2;139;229;42m*\033[38;2;127;229;15m*\033[38;2;128;229;28m*\033[38;2;132;229;16m@\033[38;2;122;229;5m@\033[38;2;121;229;0m@\033[38;2;122;229;1m@\033[38;2;123;229;2m@\033[38;2;122;229;0m@@\033[38;2;123;229;0m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;122;229;4m@\033[38;2;130;229;14m@\033[38;2;127;229;33m#\033[38;2;151;229;65m:\033[0m
  \033[38;2;174;229;68m:\033[38;2;136;229;20m@\033[38;2;122;229;2m@\033[38;2;125;229;8m@\033[38;2;120;229;0m@\033[38;2;122;229;4m@\033[38;2;125;229;10m@\033[38;2;122;229;3m@\033[38;2;122;229;1m@\033[38;2;125;229;14m@\033[38;2;141;229;59m+       \033[38;2;142;229;35m.\033[38;2;144;229;31m*\033[38;2;143;229;22m@\033[38;2;121;229;0m@\033[38;2;127;229;12m@\033[38;2;124;229;0m@\033[38;2;121;229;2m@\033[38;2;122;229;0m@\033[38;2;122;229;1m@\033[38;2;122;229;0m@\033[38;2;121;229;6m@\033[38;2;116;229;20m#\033[38;2;121;229;52m.\033[38;2;155;229;37m:\033[38;2;141;229;31m#\033[38;2;123;229;1m@\033[38;2;114;229;12m#\033[38;2;130;229;67m+\033[38;2;224;224;224m+@@@%.\033[38;2;166;229;57m:\033[38;2;144;229;17m@\033[38;2;121;229;6m@\033[38;2;123;229;3m@\033[38;2;123;229;8m@\033[38;2;130;229;27m@\033[38;2;118;229;48m+ \033[38;2;155;229;82m% \033[38;2;224;224;224m+@@% \033[38;2;138;229;18m@\033[38;2;122;229;13m@\033[38;2;119;229;8m@\033[38;2;117;229;0m@\033[38;2;125;229;8m@\033[38;2;121;229;6m@\033[38;2;119;229;0m@\033[38;2;118;229;0m@\033[38;2;122;229;7m@\033[38;2;123;229;25m%            \033[38;2;146;229;32m*\033[38;2;140;229;30m@\033[38;2;125;229;14m@\033[38;2;123;229;7m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;123;229;0m@\033[38;2;122;229;0m@@\033[38;2;124;229;0m@\033[38;2;118;229;1m@\033[38;2;119;229;13m@\033[38;2;132;229;35m%\033[38;2;142;229;67m.\033[0m
  \033[38;2;170;229;75m:\033[38;2;143;229;16m@\033[38;2;118;229;2m@\033[38;2;121;229;11m@\033[38;2;124;229;14m@\033[38;2;128;229;17m@\033[38;2;128;229;22m@\033[38;2;116;229;5m@\033[38;2;117;229;0m@\033[38;2;120;229;8m@\033[38;2;130;229;43m+          \033[38;2;129;229;16m@\033[38;2;132;229;12m@\033[38;2;123;229;0m@\033[38;2;112;229;4m@\033[38;2;119;229;4m@\033[38;2;126;229;9m%\033[38;2;128;229;41m*\033[38;2;169;229;120m*\033[38;2;224;224;224m**+*:+%*@@@%* \033[38;2;156;229;81m:\033[38;2;131;229;26m:\033[38;2;138;229;13m+\033[38;2;135;229;31m+\033[38;2;135;229;26m%\033[38;2;129;229;30m%\033[38;2;224;224;224m.. +@@% \033[38;2;158;229;69m%\033[38;2;152;229;63m:\033[38;2;224;224;224m+:+\033[38;2;146;229;45m#\033[38;2;118;229;17m*\033[38;2;192;229;101m+\033[38;2;179;229;112m+\033[38;2;224;224;224m+         \033[38;2;148;229;42m:\033[38;2;135;229;14m%\033[38;2;129;229;14m@\033[38;2;123;229;0m@@\033[38;2;123;229;7m@\033[38;2;121;229;8m@\033[38;2;120;229;5m@\033[38;2;124;229;10m@\033[38;2;123;229;6m@\033[38;2;117;229;9m@\033[38;2;122;229;7m@\033[38;2;137;229;35m#\033[38;2;129;229;19m+       \033[38;2;224;224;224m:
  \033[38;2;175;229;70m+\033[38;2;142;229;5m@\033[38;2;126;229;3m@\033[38;2;128;229;18m@\033[38;2;128;229;24m@\033[38;2;130;229;19m@\033[38;2;137;229;28m@\033[38;2;120;229;3m@\033[38;2;119;229;0m@\033[38;2;118;229;7m@\033[38;2;129;229;39m+          \033[38;2;146;229;36m@\033[38;2;127;229;32m@\033[38;2;121;229;34m%\033[38;2;142;229;67m+  \033[38;2;224;224;224m#:@@*@@@@@@@@% #@#@@ :*@ +@@% %@@@*.:#@%       \033[38;2;164;229;59m+\033[38;2;139;229;27m@\033[38;2;116;229;0m@\033[38;2;119;229;0m@\033[38;2;125;229;8m@\033[38;2;120;229;1m@\033[38;2;121;229;0m@\033[38;2;120;229;0m@\033[38;2;121;229;5m@\033[38;2;124;229;23m@\033[38;2;133;229;21m@\033[38;2;136;229;38m@\033[38;2;142;229;57m%\033[38;2;153;229;85m:         \033[38;2;224;224;224m:
  \033[38;2;178;229;59m:\033[38;2;137;229;4m@\033[38;2;125;229;1m@\033[38;2;123;229;4m@\033[38;2;119;229;0m@\033[38;2;117;229;1m@\033[38;2;122;229;7m@\033[38;2;119;229;0m@@\033[38;2;118;229;3m@\033[38;2;127;229;36m+         \033[38;2;172;229;103m:\033[38;2;149;229;71m*\033[38;2;224;224;224m::%@#@#@%*@@@@@@@@%  +@@@##@@@%@:  #@@@@@@@@%     \033[38;2;165;229;106m:\033[38;2;146;229;38m@\033[38;2;134;229;12m@\033[38;2;125;229;6m@\033[38;2;121;229;0m@\033[38;2;119;229;0m@\033[38;2;120;229;4m@\033[38;2;119;229;2m@\033[38;2;119;229;1m@\033[38;2;122;229;5m@\033[38;2;123;229;8m@\033[38;2;122;229;9m@\033[38;2;139;229;43m*\033[0m
  \033[38;2;181;229;69m.\033[38;2;141;229;19m#\033[38;2;135;229;18m#\033[38;2;124;229;9m#\033[38;2;126;229;16m#\033[38;2;118;229;2m#\033[38;2;126;229;10m#\033[38;2;120;229;0m#\033[38;2;121;229;4m%\033[38;2;127;229;21m*\033[38;2;135;229;53m.        \033[38;2;154;229;82m: \033[38;2;224;224;224m%@@@@@@@@ *@@@@@@@@%    #@@@@@@*    #@@@@@@@@%  :%@ \033[38;2;138;229;3m:\033[38;2;138;229;16m+\033[38;2;141;229;25m*\033[38;2;129;229;14m*\033[38;2;117;229;4m%\033[38;2;121;229;6m%\033[38;2;122;229;5m%\033[38;2;123;229;3m%\033[38;2;123;229;7m#\033[38;2;130;229;29m+\033[0m
  \033[38;2;224;224;224m.@@@@@@@@@@@@@@@@@@@@@@@@@@@#  *@@@@@@@@%     :@@@#.     #@@@@@@@@%:@@@@@@@@@@@@@@@@@@@@@@@@@@@#\033[0m
  \033[38;2;224;224;224m.@@@@@@@@@@@@@@@@@@@@@@@@@@+   *@@@@@@@@%       **       #@@@@@@@@%*@@@@@@@@@@@@@@@@@@@@@@@@@@@@\033[0m
  \033[38;2;224;224;224m.@@@@@@@@@@@@@@@@@@@@@@%+      *@@@@@@@@%                #@@@@@@@@%*@@@@@@@@@@@@@@@@@@@@@@@@@@@@\033[0m
"""

if len(sys.argv) > 1:
    if sys.argv[1] in ("soft", "hard"):
        MODE = sys.argv[1]
        TARGET = sys.argv[2] if len(sys.argv) > 2 else None
    else: # old call: python deploy_dmz.py espress0@dmz
        TARGET = sys.argv[1]

wizard.ansi_on()
print(BANNER)
wizard.header("dmz deploy")

if not shutil.which("git"):
    print("git is missing, install it first")
    sys.exit(1)

try:
    import paramiko
except ImportError:
    print("paramiko is missing, run: pip install paramiko")
    sys.exit(1)

# step 1: mode
wizard.step(1, TOTAL, "pick the mode")

if MODE is None:
    MODE = wizard.choose(
        "soft keeps config.json and .venv, hard wipes everything",
        [
            ("soft", "soft   update the code, keep config and venv"),
            ("hard", "hard   wipe everything and start clean"),
        ],
        1,
    )

print("mode:", MODE)

if MODE == "hard":
    print()
    print("note: everything in ~/DMZ is removed, including config.json and .venv")
    print("a fresh MQTT login will be generated automatically")

    if not wizard.yes_no("are you sure?", False):
        print("stopped")
        sys.exit(0)

# step 2: ssh details
wizard.step(2, TOTAL, "ssh details")

if TARGET and "@" in TARGET:
    SSH_USER, HOST = TARGET.split("@", 1)
elif TARGET:
    SSH_USER, HOST = "espress0", TARGET
else:
    SSH_USER = wizard.ask("ssh username", "espress0")
    HOST = wizard.ask("dmz address")

    if not HOST:
        print("no address given")
        sys.exit(1)

if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", SSH_USER):
    print("invalid ssh username")
    sys.exit(1)

KEY = os.environ.get("DMZ_KEY") # optional, otherwise we ask for a password
PASSWORD = None

if KEY:
    print("key:", KEY)
else:
    PASSWORD = getpass.getpass("password for " + SSH_USER + "@" + HOST + ": ")

print("dmz:", SSH_USER + "@" + HOST)

# step 3: connect
wizard.step(3, TOTAL, "connecting")

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    if KEY:
        client.connect(HOST, username=SSH_USER, key_filename=KEY, timeout=10)
    else:
        client.connect(HOST, username=SSH_USER, password=PASSWORD, timeout=10)
except paramiko.AuthenticationException:
    print("ssh login failed, check username and password")
    sys.exit(1)
except Exception as e:
    print("ssh connection failed:", e)
    sys.exit(1)

print("connected")


def ssh(cmd, stdin_data=None, check=True):
    stdin, stdout, stderr = client.exec_command(cmd)

    if stdin_data is not None:
        if isinstance(stdin_data, str):
            stdin_data = stdin_data.encode()
        stdin.write(stdin_data)
        stdin.channel.shutdown_write()

    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    status = stdout.channel.recv_exit_status()

    if check and status != 0:
        raise RuntimeError(err.strip() or out.strip() or ("command failed: " + cmd))

    return status, out, err


def sudo(cmd, stdin_data=None, check=True):
    global SUDO_PASSWORD

    status, out, err = ssh("sudo -n true", check=False)

    if status != 0:
        if SUDO_PASSWORD is None:
            print("sudo password required")
            SUDO_PASSWORD = getpass.getpass("sudo password for " + SSH_USER + "@" + HOST + ": ")

        status, out, err = ssh("sudo -S -p '' -v", stdin_data=SUDO_PASSWORD + "\n", check=False)

        if status != 0:
            raise RuntimeError("sudo authentication failed: " + (err.strip() or out.strip()))

    status, out, err = ssh("sudo -n sh -c " + shlex.quote(cmd), stdin_data=stdin_data, check=False)

    if check and status != 0:
        raise RuntimeError(err.strip() or out.strip() or ("sudo command failed: " + cmd))

    return status, out, err


def create_mqtt_password(username, password):
    global SUDO_PASSWORD

    marker = "__DMZ_SUDO_PROMPT__"
    channel = client.get_transport().open_session()
    channel.get_pty(term="vt100", width=80, height=24)
    channel.exec_command("sudo -S -p " + shlex.quote(marker) + " mosquitto_passwd -c /etc/mosquitto/passwd " + shlex.quote(username))

    output = ""
    sudo_prompts = 0
    mqtt_prompts = 0
    deadline = time.monotonic() + 30

    while time.monotonic() < deadline:
        if channel.recv_ready():
            output += channel.recv(4096).decode("utf-8", "replace")
            lower = output.lower()
            prompt_count = lower.count(marker.lower())

            while sudo_prompts < prompt_count:
                if SUDO_PASSWORD is None:
                    SUDO_PASSWORD = getpass.getpass("sudo password for " + SSH_USER + "@" + HOST + ": ")
                channel.sendall((SUDO_PASSWORD + "\n").encode("utf-8"))
                sudo_prompts += 1

            if mqtt_prompts == 0 and "password:" in lower and "reenter password:" not in lower:
                channel.sendall((password + "\n").encode("utf-8"))
                mqtt_prompts = 1
            elif mqtt_prompts == 1 and "reenter password:" in lower:
                channel.sendall((password + "\n").encode("utf-8"))
                mqtt_prompts = 2

        if channel.exit_status_ready():
            break

        time.sleep(0.1)

    if not channel.exit_status_ready():
        channel.close()
        raise RuntimeError("timed out while creating the MQTT password")

    status = channel.recv_exit_status()
    channel.close()

    if status != 0 or mqtt_prompts != 2:
        raise RuntimeError("could not create MQTT password: " + output.strip()[-1000:])


def upload_text(remote_path, content, mode=0o600):
    data = io.BytesIO(content.encode("utf-8"))
    sftp = client.open_sftp()

    try:
        sftp.putfo(data, remote_path)
        sftp.chmod(remote_path, mode)
    finally:
        sftp.close()


def make_service(remote_dir, python_path, service_user, bluetooth_group):
    extra_group = "SupplementaryGroups=bluetooth\n" if bluetooth_group else ""

    return (
        "[Unit]\n"
        "Description=DMZ mqtt bridge\n"
        "Wants=network-online.target mosquitto.service bluetooth.service\n"
        "After=network-online.target mosquitto.service bluetooth.service\n"
        "\n"
        "[Service]\n"
        "Type=simple\n"
        "User=" + service_user + "\n"
        + extra_group +
        "WorkingDirectory=" + remote_dir + "\n"
        "ExecStart=" + python_path + " -u " + remote_dir + "/bridge.py\n"
        "Restart=always\n"
        "RestartSec=5\n"
        "\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    )


has_config = False
onboarded = False
mqtt_active = False
bluetooth_active = False
service_installed = False
service_active = False
service_enabled = False

try:
    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "DMZ")
        wizard.step(4, TOTAL, "cloning the dmz repo")
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", BRANCH, REPO, repo], check=True)

        # check that the code even runs before we touch the bridge
        for name in ("bridge.py", "onboarding_server.py"):
            with open(os.path.join(repo, name), encoding="utf-8") as f:
                compile(f.read(), name, "exec")

        if not os.path.isfile(os.path.join(repo, "deploy", "mqtt-bridge.service")):
            raise RuntimeError("deploy/mqtt-bridge.service is missing from the DMZ repository")

        wizard.step(5, TOTAL, "sending files to the dmz")
        remote_home = ssh("printf '%s' \"$HOME\"")[1].strip()

        if not remote_home.startswith("/") or any(c.isspace() for c in remote_home):
            raise RuntimeError("could not determine a usable remote home directory")

        REMOTE_DIR = remote_home.rstrip("/") + "/DMZ"
        remote_dir_q = shlex.quote(REMOTE_DIR)

        if MODE == "hard":
            print("stopping existing bridge before wiping...")
            sudo("systemctl stop mqtt-bridge", check=False)

        buf = io.BytesIO()

        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name in os.listdir(repo):
                if name in (".git", "__pycache__"):
                    continue
                tar.add(os.path.join(repo, name), arcname=name)

        buf.seek(0)
        sftp = client.open_sftp()

        try:
            sftp.putfo(buf, "/tmp/dmz-deploy.tar.gz")
        finally:
            sftp.close()

        wizard.step(6, TOTAL, "unpacking in " + REMOTE_DIR)

        if MODE == "hard": # everything gone, including config.json and .venv
            unpack_cmd = "rm -rf " + remote_dir_q + " && mkdir -p " + remote_dir_q
        else: # overwrite the code, keep config.json and .venv
            unpack_cmd = "mkdir -p " + remote_dir_q

        ssh(unpack_cmd + " && tar -xzf /tmp/dmz-deploy.tar.gz -C " + remote_dir_q + " && rm -f /tmp/dmz-deploy.tar.gz", check=True)

        venv = REMOTE_DIR + "/.venv"
        venv_q = shlex.quote(venv)
        venv_python = venv + "/bin/python3"
        venv_python_q = shlex.quote(venv_python)

        wizard.step(7, TOTAL, "python environment and mqtt setup")

        print("repairing apt and installing system packages...")
        sudo(
            "systemctl stop mosquitto 2>/dev/null || true; "
            "dpkg --configure -a && "
            "DEBIAN_FRONTEND=noninteractive apt-get -f install -y && "
            "DEBIAN_FRONTEND=noninteractive apt-get update && "
            "DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv mosquitto mosquitto-clients bluez && "
            "apt-get check",
            check=True,
        )

        if ssh("test -x " + venv_python_q, check=False)[0] != 0:
            print("creating a clean venv...")
            ssh("python3 -m venv " + venv_q, check=True)
        else:
            print("updating the existing venv...")

        ssh(venv_python_q + " -m pip install -q --disable-pip-version-check -r " + remote_dir_q + "/requirements.txt", check=True)

        has_config = ssh("test -f " + remote_dir_q + "/config.json", check=False)[0] == 0
        old_mqtt_config = ssh(
            "python3 -c " + shlex.quote(
                "import json,os; p=os.path.expanduser('~/DMZ/config.json'); "
                "c=json.load(open(p,encoding='utf-8')) if os.path.isfile(p) else {}; "
                "print('yes' if isinstance(c,dict) and c.get('mqtt_username') and c.get('mqtt_password') else 'no')"
            ),
            check=False,
        )[1].strip() == "yes"

        passwd_exists = sudo("test -s /etc/mosquitto/passwd", check=False)[0] == 0
        keep_mqtt_credentials = MODE == "soft" and old_mqtt_config and passwd_exists

        if keep_mqtt_credentials:
            mqtt_username = ssh(
                "python3 -c " + shlex.quote(
                    "import json,os; print(json.load(open(os.path.expanduser('~/DMZ/config.json'),encoding='utf-8'))['mqtt_username'])"
                ),
                check=True,
            )[1].strip()

            if not re.fullmatch(r"[A-Za-z0-9_.-]+", mqtt_username):
                raise RuntimeError("existing MQTT username contains unsupported characters")

            mqtt_update = {"mqtt_host": MQTT_HOST, "mqtt_username": mqtt_username}
            print("keeping existing MQTT credentials")
        else:
            mqtt_username = MQTT_USERNAME
            mqtt_password = secrets.token_urlsafe(32)
            create_mqtt_password(mqtt_username, mqtt_password)
            sudo("chown root:mosquitto /etc/mosquitto/passwd && chmod 640 /etc/mosquitto/passwd", check=True)
            mqtt_update = {"mqtt_host": MQTT_HOST, "mqtt_username": mqtt_username, "mqtt_password": mqtt_password}
            print("created MQTT credentials")

        bootstrap = {
            "topic": "pico/#",
            "apparaat": "pico-unconfigured",
            "sensoren": {},
            "batch_seconden": 5,
            "stuur_alerts": False,
            "server_url": "https://mitm-server.5bus.workers.dev/api/sensor-data",
            "hub_token": "",
        }

        update_payload = json.dumps({"mqtt": mqtt_update, "bootstrap": bootstrap}, separators=(",", ":"))
        update_code = "import json, os\npayload = json.loads(" + repr(update_payload) + ")\n" + r'''path = os.path.expanduser("~/DMZ/config.json")
try:
    with open(path, "r", encoding="utf-8") as file:
        config = json.load(file)
except FileNotFoundError:
    config = {}
if not isinstance(config, dict):
    raise SystemExit("config.json is not a JSON object")
config.update(payload["mqtt"])
for key, value in payload["bootstrap"].items():
    config.setdefault(key, value)
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as file:
    json.dump(config, file, indent=4, ensure_ascii=False)
    file.write("\n")
os.chmod(path, 0o600)
'''
        ssh("python3 -", stdin_data=update_code, check=True)

        onboarded = ssh(
            "python3 -c " + shlex.quote(
                "import json,os; c=json.load(open(os.path.expanduser('~/DMZ/config.json'),encoding='utf-8')); "
                "print('yes' if isinstance(c.get('hub_token'),str) and c['hub_token'].startswith('5bus_h_') and c.get('sensoren') else 'no')"
            ),
            check=True,
        )[1].strip() == "yes"
        has_config = True

        private_ips = []
        private_networks = []
        private_ranges = (
            ipaddress.ip_network("10.0.0.0/8"),
            ipaddress.ip_network("172.16.0.0/12"),
            ipaddress.ip_network("192.168.0.0/16"),
        )
        ip_status, ip_out, ip_err = ssh("ip -o -4 addr show scope global", check=False)

        for line in ip_out.splitlines():
            fields = line.split()

            if len(fields) < 4:
                continue

            try:
                interface = ipaddress.ip_interface(fields[3])
            except ValueError:
                continue

            if any(interface.ip in network for network in private_ranges):
                private_ips.append(str(interface.ip))
                private_networks.append(str(interface.network))

        private_ips = list(dict.fromkeys(private_ips))
        private_networks = list(dict.fromkeys(private_networks))

        if not private_ips:
            raise RuntimeError("no private IPv4 address found; refusing to expose the MQTT listener")

        mosquitto_listeners = ["listener 1883 127.0.0.1"]
        mosquitto_listeners.extend("listener 1883 " + address for address in private_ips)
        mosquitto_conf = (
            "# DMZ-managed Mosquitto configuration.\n"
            "# The package default config is backed up as mosquitto.conf.pre-dmz.\n"
            "per_listener_settings false\n"
            "allow_anonymous false\n"
            "password_file /etc/mosquitto/passwd\n"
            "acl_file /etc/mosquitto/acl\n"
            "persistence true\n"
            "persistence_location /var/lib/mosquitto/\n"
            "log_dest syslog\n"
            + "\n".join(mosquitto_listeners) + "\n"
        )
        mosquitto_acl = (
            "user " + mqtt_username + "\n"
            "topic read pico/#\n"
            "topic write pico/+/output\n"
            "topic write pico/output\n"
        )

        upload_text("/tmp/dmz-mosquitto.conf", mosquitto_conf)
        upload_text("/tmp/dmz-mosquitto.acl", mosquitto_acl)
        sudo(
            "if [ -f /etc/mosquitto/mosquitto.conf ] && [ ! -f /etc/mosquitto/mosquitto.conf.pre-dmz ]; then cp -a /etc/mosquitto/mosquitto.conf /etc/mosquitto/mosquitto.conf.pre-dmz; fi"
            " && install -o root -g root -m 644 /tmp/dmz-mosquitto.conf /etc/mosquitto/mosquitto.conf"
            " && install -o root -g mosquitto -m 640 /tmp/dmz-mosquitto.acl /etc/mosquitto/acl"
            " && rm -f /etc/mosquitto/conf.d/dmz.conf /tmp/dmz-mosquitto.conf /tmp/dmz-mosquitto.acl"
            " && if mosquitto --help 2>&1 | grep -q -- '--test-config'; then mosquitto --test-config -c /etc/mosquitto/mosquitto.conf; fi",
            check=True,
        )

        sudo("systemctl enable --now bluetooth", check=True)

        ufw_active = ssh(
            "command -v ufw >/dev/null 2>&1 && ufw status | grep -q '^Status: active' && echo yes || echo no",
            check=False,
        )[1].strip() == "yes"

        if ufw_active:
            print("opening MQTT and onboarding ports for private LANs...")

            for subnet in private_networks:
                sudo("ufw allow from " + subnet + " to any port 1883 proto tcp", check=True)
                sudo("ufw allow from " + subnet + " to any port 5005 proto tcp", check=True)
                sudo("ufw allow from " + subnet + " to any port 5005 proto udp", check=True)

        bluetooth_group = ssh("getent group bluetooth", check=False)[1].strip() != ""

        if bluetooth_group:
            sudo("usermod -aG bluetooth " + shlex.quote(SSH_USER), check=True)

        service_content = make_service(REMOTE_DIR, venv_python, SSH_USER, bluetooth_group)
        upload_text("/tmp/mqtt-bridge.service", service_content)

        wizard.step(8, TOTAL, "installing and starting the services")

        try:
            sudo(
                "install -o root -g root -m 644 /tmp/mqtt-bridge.service /etc/systemd/system/mqtt-bridge.service"
                " && rm -f /tmp/mqtt-bridge.service"
                " && systemd-analyze verify /etc/systemd/system/mqtt-bridge.service"
                " && systemctl daemon-reload"
                " && systemctl enable mosquitto bluetooth mqtt-bridge"
                " && (systemctl reset-failed mosquitto mqtt-bridge 2>/dev/null || true)"
                " && systemctl restart mosquitto"
                " && systemctl is-active --quiet mosquitto"
                " && systemctl restart mqtt-bridge"
                " && systemctl is-active --quiet mqtt-bridge",
                check=True,
            )
            service_installed = True
            print("mosquitto and mqtt-bridge installed, enabled and restarted")
        except RuntimeError as e:
            print("could not install or start the services:", e)

        wizard.step(9, TOTAL, "checking status")

        status, out, err = sudo("systemctl is-active mosquitto", check=False)
        mqtt_active = out.strip() == "active"
        print("mosquitto:", out.strip() or "unknown")

        status, out, err = sudo("systemctl is-active bluetooth", check=False)
        bluetooth_active = out.strip() == "active"
        print("bluetooth:", out.strip() or "unknown")

        if service_installed:
            status, out, err = sudo("systemctl is-enabled mqtt-bridge", check=False)
            service_enabled = out.strip() == "enabled"
            print("mqtt-bridge enabled:", out.strip() or "unknown")

            status, out, err = sudo("systemctl is-active mqtt-bridge", check=False)
            service_active = out.strip() == "active"
            print("mqtt-bridge:", out.strip() or "unknown")

        if not mqtt_active or not service_active:
            print()
            print("service logs:")
            status, out, err = sudo(
                "systemd-analyze verify /etc/systemd/system/mqtt-bridge.service 2>&1; "
                "journalctl -u mosquitto -u mqtt-bridge -n 60 --no-pager",
                check=False,
            )
            print(out.strip() or err.strip() or "no logs available")
finally:
    client.close()

wizard.header("done")

if mqtt_active and bluetooth_active and service_active and service_enabled:
    if onboarded:
        print("the dmz is installed and running; existing Tkinter onboarding is preserved")
    else:
        print("the dmz is prepared for Tkinter onboarding")
        print("open the Tkinter app, go to DMZ HUB and send the hub configuration")
        print("the MQTT broker is already running with a generated login")
elif service_installed:
    print("deployment completed, but one or more services are not healthy")
    print("check the service logs above")
else:
    print("the code is on the dmz, but service installation or startup failed")