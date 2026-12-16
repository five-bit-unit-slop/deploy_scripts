import getpass
import io
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile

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
BANNER = """                       \033[38;2;224;224;224m. +..
  \033[38;2;178;229;88m:\033[38;2;140;229;36m@\033[38;2;127;229;6m@\033[38;2;131;229;13m@\033[38;2;129;229;7m@\033[38;2;130;229;11m@\033[38;2;129;229;18m@\033[38;2;127;229;12m@\033[38;2;127;229;14m@\033[38;2;130;229;17m@\033[38;2;127;229;10m@\033[38;2;126;229;8m@\033[38;2;127;229;11m@\033[38;2;124;229;16m@\033[38;2;133;229;18m@\033[38;2;125;229;14m@\033[38;2;122;229;15m@\033[38;2;128;229;26m#\033[38;2;127;229;20m#\033[38;2;131;229;32m%\033[38;2;128;229;13m%\033[38;2;131;229;18m*\033[38;2;128;229;51m:\033[38;2;133;229;62m.\033[38;2;224;224;224m.      \033[38;2;160;229;60m*\033[38;2;135;229;25m@\033[38;2;126;229;11m@\033[38;2;131;229;9m@\033[38;2;130;229;10m@\033[38;2;131;229;15m@\033[38;2;127;229;23m@\033[38;2;119;229;10m@\033[38;2;131;229;33m#\033[38;2;127;229;50m%\033[38;2;174;229;69m*\033[38;2;115;229;42m+            \033[38;2;173;229;84m.\033[38;2;137;229;94m+\033[38;2;155;229;15m#\033[38;2;129;229;10m@\033[38;2;126;229;13m@\033[38;2;122;229;11m@\033[38;2;125;229;13m@\033[38;2;127;229;15m@\033[38;2;126;229;12m@\033[38;2;130;229;15m@\033[38;2;121;229;13m@\033[38;2;133;229;39m% \033[38;2;160;229;50m@\033[38;2;124;229;4m@\033[38;2;132;229;16m@\033[38;2;125;229;14m@\033[38;2;124;229;10m@\033[38;2;125;229;11m@\033[38;2;127;229;18m@\033[38;2;123;229;18m@\033[38;2;127;229;14m@\033[38;2;131;229;14m@\033[38;2;138;229;21m@\033[38;2;135;229;19m@\033[38;2;129;229;15m@\033[38;2;124;229;12m@\033[38;2;127;229;13m@\033[38;2;128;229;11m@\033[38;2;127;229;13m@\033[38;2;129;229;14m@\033[38;2;129;229;13m@\033[38;2;126;229;8m@\033[38;2;127;229;15m@\033[38;2;124;229;5m@\033[38;2;132;229;11m@\033[38;2;124;229;10m@\033[38;2;124;229;0m@\033[38;2;128;229;14m@\033[38;2;131;229;19m@\033[38;2;133;229;59m+\033[0m
  \033[38;2;180;229;84m:\033[38;2;127;229;15m@\033[38;2;122;229;3m@\033[38;2;126;229;10m@\033[38;2;126;229;0m@\033[38;2;122;229;2m@\033[38;2;130;229;10m@\033[38;2;127;229;2m@\033[38;2;128;229;3m@\033[38;2;127;229;10m@\033[38;2;122;229;6m@\033[38;2;121;229;0m@\033[38;2;122;229;1m@@\033[38;2;126;229;2m@\033[38;2;123;229;0m@\033[38;2;126;229;5m@\033[38;2;128;229;4m@\033[38;2;126;229;0m@\033[38;2;126;229;8m@\033[38;2;122;229;3m@\033[38;2;122;229;1m@\033[38;2;120;229;2m@\033[38;2;130;229;17m@\033[38;2;129;229;23m@\033[38;2;139;229;44m%\033[38;2;137;229;64m:    \033[38;2;167;229;60m*\033[38;2;136;229;17m@\033[38;2;120;229;0m@\033[38;2;121;229;0m@\033[38;2;122;229;5m@\033[38;2;123;229;3m@\033[38;2;120;229;22m@\033[38;2;119;229;67m:\033[38;2;224;224;224m:\033[38;2;161;229;99m:\033[38;2;159;229;45m*\033[38;2;116;229;0m@\033[38;2;127;229;40m#          \033[38;2;172;229;51m+\033[38;2;132;229;31m@\033[38;2;123;229;53m*\033[38;2;142;229;21m@\033[38;2;127;229;0m@\033[38;2;124;229;1m@\033[38;2;122;229;0m@\033[38;2;125;229;0m@@@\033[38;2;126;229;7m@\033[38;2;119;229;5m@\033[38;2;128;229;28m% \033[38;2;154;229;44m@\033[38;2;126;229;0m@\033[38;2;129;229;0m@\033[38;2;121;229;0m@\033[38;2;126;229;0m@\033[38;2;127;229;0m@\033[38;2;124;229;0m@\033[38;2;128;229;4m@\033[38;2;124;229;0m@\033[38;2;122;229;0m@\033[38;2;124;229;4m@\033[38;2;122;229;0m@\033[38;2;123;229;0m@\033[38;2;126;229;4m@\033[38;2;125;229;4m@\033[38;2;123;229;0m@\033[38;2;126;229;5m@\033[38;2;125;229;2m@\033[38;2;124;229;0m@@\033[38;2;123;229;1m@\033[38;2;123;229;0m@\033[38;2;128;229;3m@\033[38;2;123;229;1m@\033[38;2;121;229;0m@\033[38;2;127;229;1m@\033[38;2;126;229;11m@\033[38;2;126;229;60m+\033[0m
  \033[38;2;177;229;78m:\033[38;2;136;229;22m@\033[38;2;119;229;0m@\033[38;2;121;229;1m@\033[38;2;129;229;0m@\033[38;2;119;229;1m@\033[38;2;127;229;6m@\033[38;2;123;229;0m@\033[38;2;124;229;0m@\033[38;2;123;229;2m@\033[38;2;121;229;2m@\033[38;2;122;229;0m@@\033[38;2;121;229;0m@\033[38;2;121;229;1m@\033[38;2;121;229;0m@\033[38;2;125;229;0m@\033[38;2;127;229;0m@@\033[38;2;126;229;0m@\033[38;2;120;229;0m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;124;229;0m@\033[38;2;123;229;0m@\033[38;2;124;229;3m@\033[38;2;129;229;7m@\033[38;2;118;229;5m@\033[38;2;120;229;25m+  \033[38;2;158;229;58m*\033[38;2;130;229;14m@\033[38;2;118;229;0m@@\033[38;2;114;229;2m@\033[38;2;158;229;58m+\033[38;2;224;224;224m:*@+\033[38;2;175;229;60m+\033[38;2;121;229;2m@\033[38;2;119;229;0m@\033[38;2;118;229;9m@\033[38;2;126;229;31m+       \033[38;2;224;224;224m:\033[38;2;157;229;32m*\033[38;2;133;229;15m@\033[38;2;111;229;45m*\033[38;2;135;229;12m@\033[38;2;122;229;2m@\033[38;2;121;229;0m@@\033[38;2;123;229;0m@\033[38;2;125;229;1m@\033[38;2;124;229;0m@\033[38;2;124;229;3m@\033[38;2;116;229;4m@\033[38;2;124;229;29m% \033[38;2;156;229;45m@\033[38;2;123;229;0m@\033[38;2;127;229;0m@\033[38;2;119;229;0m@\033[38;2;126;229;0m@\033[38;2;128;229;0m@\033[38;2;119;229;0m@\033[38;2;124;229;3m@\033[38;2;122;229;0m@@@@\033[38;2;120;229;0m@\033[38;2;121;229;2m@\033[38;2;121;229;1m@\033[38;2;121;229;0m@\033[38;2;121;229;1m@\033[38;2;122;229;0m@@@@@@@\033[38;2;124;229;5m@\033[38;2;120;229;0m@\033[38;2;119;229;6m@\033[38;2;134;229;80m+\033[0m
  \033[38;2;175;229;70m+\033[38;2;136;229;21m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;124;229;0m@\033[38;2;121;229;0m@\033[38;2;123;229;6m@\033[38;2;120;229;0m@@\033[38;2;121;229;4m@\033[38;2;128;229;11m@\033[38;2;130;229;31m#\033[38;2;140;229;26m#\033[38;2;137;229;39m#\033[38;2;133;229;32m#\033[38;2;136;229;27m#\033[38;2;131;229;8m@\033[38;2;124;229;3m@\033[38;2;121;229;0m@\033[38;2;127;229;8m@\033[38;2;124;229;5m@\033[38;2;124;229;0m@\033[38;2;125;229;0m@\033[38;2;121;229;0m@@\033[38;2;121;229;1m@\033[38;2;120;229;0m@\033[38;2;121;229;5m@\033[38;2;111;229;10m@\033[38;2;125;229;50m% \033[38;2;157;229;51m*\033[38;2;128;229;12m@\033[38;2;115;229;0m@\033[38;2;126;229;6m@\033[38;2;121;229;19m@\033[38;2;224;224;224m+@@@%\033[38;2;192;229;56m+\033[38;2;123;229;14m@\033[38;2;129;229;0m@\033[38;2;127;229;6m@\033[38;2;130;229;10m@\033[38;2;130;229;29m#     \033[38;2;224;224;224m+#+:\033[38;2;141;229;108m+\033[38;2;148;229;19m@\033[38;2;128;229;8m@\033[38;2;122;229;3m@\033[38;2;117;229;0m@\033[38;2;121;229;0m@\033[38;2;119;229;0m@\033[38;2;117;229;0m@\033[38;2;118;229;0m@\033[38;2;123;229;11m@\033[38;2;124;229;31m% \033[38;2;164;229;63m*\033[38;2;125;229;19m*\033[38;2;126;229;15m*\033[38;2;129;229;16m*\033[38;2;135;229;22m*\033[38;2;134;229;23m*\033[38;2;129;229;23m*\033[38;2;127;229;25m*\033[38;2;129;229;23m*\033[38;2;139;229;28m*\033[38;2;139;229;42m*\033[38;2;127;229;15m*\033[38;2;128;229;28m*\033[38;2;132;229;16m@\033[38;2;122;229;5m@\033[38;2;121;229;0m@\033[38;2;122;229;1m@\033[38;2;123;229;2m@\033[38;2;122;229;0m@@\033[38;2;123;229;0m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;122;229;4m@\033[38;2;130;229;14m@\033[38;2;127;229;33m#\033[38;2;151;229;65m:\033[0m
  \033[38;2;174;229;68m:\033[38;2;136;229;20m@\033[38;2;122;229;2m@\033[38;2;125;229;8m@\033[38;2;120;229;0m@\033[38;2;122;229;4m@\033[38;2;125;229;10m@\033[38;2;122;229;3m@\033[38;2;122;229;1m@\033[38;2;125;229;14m@\033[38;2;141;229;59m+       \033[38;2;142;229;35m.\033[38;2;144;229;31m*\033[38;2;143;229;22m@\033[38;2;121;229;0m@\033[38;2;127;229;12m@\033[38;2;124;229;0m@\033[38;2;121;229;2m@\033[38;2;122;229;0m@\033[38;2;122;229;1m@\033[38;2;122;229;0m@\033[38;2;121;229;6m@\033[38;2;116;229;20m#\033[38;2;121;229;52m.\033[38;2;155;229;37m:\033[38;2;141;229;31m#\033[38;2;123;229;1m@\033[38;2;114;229;12m#\033[38;2;130;229;67m+\033[38;2;224;224;224m+@@@%.\033[38;2;166;229;57m:\033[38;2;144;229;17m@\033[38;2;121;229;6m@\033[38;2;123;229;3m@\033[38;2;123;229;8m@\033[38;2;130;229;27m@\033[38;2;118;229;48m+ \033[38;2;155;229;82m% \033[38;2;224;224;224m+@@% \033[38;2;138;229;18m@\033[38;2;122;229;13m@\033[38;2;119;229;8m@\033[38;2;117;229;0m@\033[38;2;125;229;8m@\033[38;2;121;229;6m@\033[38;2;119;229;0m@\033[38;2;118;229;0m@\033[38;2;122;229;7m@\033[38;2;123;229;25m%            \033[38;2;146;229;32m*\033[38;2;140;229;30m@\033[38;2;125;229;14m@\033[38;2;123;229;7m@\033[38;2;121;229;0m@\033[38;2;122;229;0m@\033[38;2;123;229;0m@\033[38;2;122;229;0m@@\033[38;2;124;229;0m@\033[38;2;118;229;1m@\033[38;2;119;229;13m@\033[38;2;132;229;35m%\033[38;2;142;229;67m.\033[0m
  \033[38;2;170;229;75m:\033[38;2;143;229;16m@\033[38;2;118;229;2m@\033[38;2;121;229;11m@\033[38;2;124;229;14m@\033[38;2;128;229;17m@\033[38;2;128;229;22m@\033[38;2;116;229;5m@\033[38;2;117;229;0m@\033[38;2;120;229;8m@\033[38;2;130;229;43m+          \033[38;2;129;229;16m@\033[38;2;132;229;12m@\033[38;2;123;229;0m@\033[38;2;112;229;4m@\033[38;2;119;229;4m@\033[38;2;126;229;9m%\033[38;2;128;229;41m*\033[38;2;169;229;120m*\033[38;2;224;224;224m**+*:+%*@@@%* \033[38;2;156;229;81m:\033[38;2;131;229;26m:\033[38;2;138;229;13m+\033[38;2;135;229;31m+\033[38;2;135;229;26m%\033[38;2;129;229;30m%\033[38;2;224;224;224m.. +@@% \033[38;2;158;229;69m%\033[38;2;152;229;63m:\033[38;2;224;224;224m+:+\033[38;2;146;229;45m#\033[38;2;118;229;17m*\033[38;2;192;229;101m+\033[38;2;179;229;112m+\033[38;2;224;224;224m+         \033[38;2;148;229;42m:\033[38;2;135;229;14m%\033[38;2;129;229;14m@\033[38;2;123;229;0m@@\033[38;2;123;229;7m@\033[38;2;121;229;8m@\033[38;2;120;229;5m@\033[38;2;124;229;10m@\033[38;2;123;229;6m@\033[38;2;117;229;9m@\033[38;2;122;229;7m@\033[38;2;137;229;35m#\033[38;2;129;229;19m+       \033[38;2;224;224;224m:
  \033[38;2;175;229;70m+\033[38;2;142;229;5m@\033[38;2;126;229;3m@\033[38;2;128;229;18m@\033[38;2;128;229;24m@\033[38;2;130;229;19m@\033[38;2;137;229;28m@\033[38;2;120;229;3m@\033[38;2;119;229;0m@\033[38;2;118;229;7m@\033[38;2;129;229;39m+          \033[38;2;146;229;36m@\033[38;2;127;229;32m@\033[38;2;121;229;34m%\033[38;2;142;229;67m+  \033[38;2;224;224;224m#:@@*@@@@@@@@% #@#@@ :*@ +@@% %@@@*.:#@%       \033[38;2;164;229;59m+\033[38;2;139;229;27m@\033[38;2;116;229;0m@\033[38;2;119;229;0m@\033[38;2;125;229;8m@\033[38;2;120;229;1m@\033[38;2;121;229;0m@\033[38;2;120;229;0m@\033[38;2;121;229;5m@\033[38;2;124;229;23m@\033[38;2;133;229;21m@\033[38;2;136;229;38m@\033[38;2;142;229;57m%\033[38;2;153;229;85m:         \033[38;2;224;224;224m:
  \033[38;2;178;229;59m:\033[38;2;137;229;4m@\033[38;2;125;229;1m@\033[38;2;123;229;4m@\033[38;2;119;229;0m@\033[38;2;117;229;1m@\033[38;2;122;229;7m@\033[38;2;119;229;0m@@\033[38;2;118;229;3m@\033[38;2;127;229;36m+         \033[38;2;172;229;103m:\033[38;2;149;229;71m*\033[38;2;224;224;224m::%@#@#@%*@@@@@@@@%  +@@@##@@@%@:  #@@@@@@@@%     \033[38;2;165;229;106m:\033[38;2;146;229;38m@\033[38;2;134;229;12m@\033[38;2;125;229;6m@\033[38;2;121;229;0m@\033[38;2;119;229;0m@\033[38;2;120;229;4m@\033[38;2;119;229;2m@\033[38;2;119;229;1m@\033[38;2;122;229;5m@\033[38;2;123;229;8m@\033[38;2;122;229;9m@\033[38;2;139;229;43m*
  \033[38;2;181;229;69m.\033[38;2;141;229;19m#\033[38;2;135;229;18m#\033[38;2;124;229;9m#\033[38;2;126;229;16m#\033[38;2;118;229;2m#\033[38;2;126;229;10m#\033[38;2;120;229;0m#\033[38;2;121;229;4m%\033[38;2;127;229;21m*\033[38;2;135;229;53m.        \033[38;2;154;229;82m: \033[38;2;224;224;224m%@@@@@@@@ *@@@@@@@@%    #@@@@@@*    #@@@@@@@@%  :%@ \033[38;2;138;229;3m:\033[38;2;138;229;16m+\033[38;2;141;229;25m*\033[38;2;129;229;14m*\033[38;2;117;229;4m%\033[38;2;121;229;6m%\033[38;2;122;229;5m%\033[38;2;123;229;3m%\033[38;2;123;229;7m#\033[38;2;130;229;29m+
  \033[38;2;224;224;224m.@@@@@@@@@@@@@@@@@@@@@@@@@@@#  *@@@@@@@@%     :@@@#.     #@@@@@@@@%:@@@@@@@@@@@@@@@@@@@@@@@@@@@#
  \033[38;2;224;224;224m.@@@@@@@@@@@@@@@@@@@@@@@@@@+   *@@@@@@@@%       **       #@@@@@@@@%*@@@@@@@@@@@@@@@@@@@@@@@@@@@@
  \033[38;2;224;224;224m.@@@@@@@@@@@@@@@@@@@@@@%+      *@@@@@@@@%                #@@@@@@@@%*@@@@@@@@@@@@@@@@@@@@@@@@@@@@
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
    print("you have to set up the mqtt login again afterwards")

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
        raise RuntimeError(err.strip() or ("command failed: " + cmd))

    return status, out, err


def sudo(cmd, check=True):
    global SUDO_PASSWORD

    quoted = shlex.quote(cmd)

    if SUDO_PASSWORD is None:
        status, out, err = ssh("sudo -n true", check=False)

        if status != 0:
            print("sudo password required")
            SUDO_PASSWORD = getpass.getpass("sudo password for " + SSH_USER + "@" + HOST + ": ")

    if SUDO_PASSWORD is None:
        status, out, err = ssh("sudo -n sh -c " + quoted, check=False)
    else:
        status, out, err = ssh(
            "sudo -S -p '' sh -c " + quoted,
            stdin_data=SUDO_PASSWORD + "\n",
            check=False,
        )

    if check and status != 0:
        raise RuntimeError(err.strip() or out.strip() or ("sudo command failed: " + cmd))

    return status, out, err


def build_service(source, remote_dir, venv):
    lines = []
    found_workdir = False
    found_exec = False
    found_install = False

    for line in source.splitlines():
        if line.startswith("WorkingDirectory="):
            lines.append("WorkingDirectory=" + '"' + remote_dir + '"')
            found_workdir = True
        elif line.startswith("ExecStart="):
            lines.append('ExecStart="' + venv + '/bin/python3" -u "' + remote_dir + '/bridge.py"')
            found_exec = True
        elif line.startswith("WantedBy="):
            lines.append("WantedBy=multi-user.target")
            found_install = True
        else:
            lines.append(line)

    if not found_workdir or not found_exec or not found_install:
        raise RuntimeError("deploy/mqtt-bridge.service has an unexpected format")

    return "\n".join(lines) + "\n"


has_config = False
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

        service_path = os.path.join(repo, "deploy", "mqtt-bridge.service")

        with open(service_path, encoding="utf-8") as f:
            service_source = f.read()

        buf = io.BytesIO()

        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for name in os.listdir(repo):
                if name in (".git", "__pycache__"):
                    continue
                tar.add(os.path.join(repo, name), arcname=name)

        wizard.step(5, TOTAL, "sending files to the dmz")
        buf.seek(0)
        sftp = client.open_sftp()

        try:
            sftp.putfo(buf, "/tmp/dmz-deploy.tar.gz")
        finally:
            sftp.close()

        remote_home = ssh("printf '%s' \"$HOME\"")[1].strip()

        if not remote_home.startswith("/"):
            raise RuntimeError("could not determine the remote home directory")

        REMOTE_DIR = remote_home.rstrip("/") + "/DMZ"
        remote_dir_q = shlex.quote(REMOTE_DIR)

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

        wizard.step(7, TOTAL, "python environment")

        if ssh("test -x " + venv_python_q, check=False)[0] != 0:
            print("creating a clean venv...")
            ssh("python3 -m venv " + venv_q, check=True)
        else:
            print("updating the existing venv...")

        ssh(venv_python_q + " -m pip install -q --disable-pip-version-check -r " + remote_dir_q + "/requirements.txt", check=True)

        has_config = ssh("test -f " + remote_dir_q + "/config.json", check=False)[0] == 0

        if not has_config:
            print("no config.json on the dmz")

            if MODE == "hard":
                print("hard wiped everything. The bridge will wait for onboarding; you still have to set the mqtt login yourself.")
            else:
                print("do the onboarding via the tkinter app first")

        wizard.step(8, TOTAL, "installing and starting the bridge")

        service_content = build_service(service_source, REMOTE_DIR, venv).encode("utf-8")
        service_buffer = io.BytesIO(service_content)

        sftp = client.open_sftp()

        try:
            sftp.putfo(service_buffer, "/tmp/mqtt-bridge.service")
        finally:
            sftp.close()

        service_cmd = (
            "install -o root -g root -m 644 /tmp/mqtt-bridge.service /etc/systemd/system/mqtt-bridge.service"
            " && rm -f /tmp/mqtt-bridge.service"
            " && systemctl daemon-reload"
            " && systemctl enable mqtt-bridge"
            " && systemctl restart mqtt-bridge"
        )

        try:
            status, out, err = sudo(service_cmd, check=True)
            print("service installed, enabled and restarted")
            service_installed = True
        except RuntimeError as e:
            print("could not install or start the service:", e)

        wizard.step(9, TOTAL, "checking status")

        if service_installed:
            status, out, err = sudo("systemctl is-enabled mqtt-bridge", check=False)
            service_enabled = out.strip() == "enabled"
            print("mqtt-bridge enabled:", out.strip() or "unknown")

            status, out, err = sudo("systemctl is-active mqtt-bridge", check=False)
            service_active = out.strip() == "active"
            print("mqtt-bridge:", out.strip() or "unknown")

            if not service_active:
                print()
                print("service logs:")
                status, out, err = sudo("journalctl -u mqtt-bridge -n 40 --no-pager", check=False)
                print(out.strip() or err.strip() or "no logs available")
        else:
            print("mqtt-bridge: not installed or not started")

finally:
    client.close()

wizard.header("done")

if service_active and service_enabled:
    if has_config:
        print("the dmz bridge is installed, enabled and running")
    else:
        print("the dmz bridge is installed, enabled and running in onboarding mode")
        print("finish the onboarding and then put the mqtt login in config.json")
elif service_active:
    print("the dmz bridge is running, but it is not enabled at boot")
elif service_installed:
    print("the service is installed, but mqtt-bridge is not running")
    print("check the journal logs above")
else:
    print("the code is on the dmz, but mqtt-bridge could not be installed or started")