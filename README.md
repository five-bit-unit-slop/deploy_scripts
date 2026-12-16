# PICO and DMZ deploy scripts

Two Python wizards that update the pico and the dmz from your pc. They clone the GitHub repo and put the files on the device. No more manual scp or mpremote work.

The data still goes over MQTT:

```text
pico -> MQTT -> mosquitto on the dmz -> bridge.py -> worker
```

SSH is only used by `deploy_dmz.py` to copy files. The pico never talks to the dmz directly; it gets its mqtt login via discovery on the network.

Both wizards print their own ANSI banner. The art is embedded in the Python files, so there are no extra files to keep next to the scripts.

## contents

| file | what it does |
|---|---|
| `deploy_pico.py` | firmware and sensor drivers to the pico |
| `deploy_dmz.py` | DMZ repo to the pi, update the venv and restart the bridge |
| `wizard.py` | shared prompt helpers |
| `requirements.txt` | python packages for the scripts |
| `README.md` | this file |

## install

```bash
git clone https://github.com/five-bit-unit-slop/deploy_scripts.git
cd deploy_scripts
python -m pip install -r requirements.txt
```

You need Python 3.9 or newer and Git. On Linux/macOS use `python3` when `python` does not exist.

## deploy_pico.py

```bash
python deploy_pico.py
python deploy_pico.py COM4
python deploy_pico.py COM4 pir,ldr
python deploy_pico.py --help
```

Without a port the script waits until a pico shows up on usb. So you can start it first and plug the pico in afterwards.

The wizard first asks which sensors are connected: `button`, `pir` and/or `ldr`. An empty answer means all of them. The second argument skips that question, for example `pir,ldr` or `1,3`. After that you get a summary and can still stop before the pico is touched.

The script then does this:

1. Finds the pico on usb (or uses the port you gave it).
2. Clones `https://github.com/five-bit-unit-slop/PICO.git` (`main`) into a temp folder.
3. Copies `main.py` and every `drivers/*.py` to the root of the pico.
4. Writes a `config.py` with only an empty fallback server and the chosen sensors. The mqtt login is not in there anymore: the pico gets it via discovery from the dmz. `main.py` imports only the drivers of the chosen sensors.
5. Removes `wifi.json`, so the pico starts clean in bluetooth setup mode. `broker.json` stays, unless a dmz answers the discovery broadcast from your pc: then its broker ip/login overwrites `broker.json` as a fresh seed. That way the pico still finds the dmz after onboarding when the pico wifi and the dmz are in different subnets.
6. Installs `nus-server` in `/lib` on the pico.
7. Resets the pico. It advertises as `PICO_setup_ble` after that.

The dmz does not have to be on or nearby to flash. The pico only needs the dmz for the onboarding and after that.

Note: if the dmz still runs an old bridge that does not send the login, the pico joins wifi but not mqtt. Deploy the new dmz code first once the dmz is back, then do the onboarding.

After that you do the wifi onboarding via the tkinter app. The pico finds the dmz via udp, gets the broker and the mqtt login, connects and publishes on `pico/<device>/output`. The bridge on the dmz reads it and sends it to the worker.

`config.py` is only created for the deploy and is not in the repo. Files that are not from this project, like `max7219.py`, stay on the pico.

## sensors and pins

The pico firmware supports three sensors. These are the pins:

| sensor | signal pin | power | GND |
|---|---|---|---|
| button | GP14 (pin 19) | 3V3(OUT) (pin 36) | n/a |
| PIR HC-SR501 | OUT to GP0 (pin 1) | VCC to VBUS (pin 40, 5V) | GND (pin 3 or 38) |
| LDR | GP26 / ADC0 (pin 31) | 3V3(OUT) (pin 36) via the LDR | GND (pin 38) via 10kΩ |

The button sits between GP14 and 3V3(OUT) and uses the internal pull-down. The LDR is a voltage divider: 3V3(OUT) to the LDR, LDR to GP26, GP26 with 10kΩ to GND. Use 3V3(OUT) on pin 36 for the 3.3V side, not 3V3_EN on pin 37.

See [PICO/README.md](https://github.com/five-bit-unit-slop/PICO/blob/main/README.md) for the full explanation and the loose examples.

## deploy_dmz.py

```bash
python deploy_dmz.py                        # wizard asks soft or hard
python deploy_dmz.py hard                   # wipe everything and start clean
python deploy_dmz.py soft espress0@dmz.local
python deploy_dmz.py hard espress0@dmz.local
python deploy_dmz.py --help
```

Without arguments the wizard first asks for the mode, then for the ssh username, the password and the address. If you pass the mode it skips that question. If you also pass a target it skips the username and address questions and only asks for the password. With `hard` you get a confirmation first, because everything is removed.

The ssh connection uses `paramiko`, because the standard `ssh` on Windows cannot take a password on the command line. The files go to the dmz over SFTP.

There are two modes:

- **soft** (default): the code is updated, `config.json` and `.venv` stay. If there is no venv yet, soft skips creating one. This is the normal deploy.
- **hard**: `~/DMZ` is removed completely, including `config.json` and `.venv`. The script then puts everything back and creates a new venv. The mosquitto broker and systemd are left alone.

If you want to use a key instead of a password, set `DMZ_KEY`:

```powershell
$env:DMZ_KEY="$HOME\.ssh\id_ed25519_dmz"
python deploy_dmz.py soft espress0@dmz.local
```

On Linux/macOS that is `DMZ_KEY=~/.ssh/id_ed25519_dmz python deploy_dmz.py soft espress0@dmz.local`.

Both modes do this:

1. Clone `https://github.com/five-bit-unit-slop/DMZ.git` (`main`).
2. Check that `bridge.py` and `onboarding_server.py` parse.
3. Send the repo as a tar to `~/DMZ`.
4. Run `pip install -r requirements.txt` in the venv (soft only when the venv already exists).
5. Restart the bridge via port `5005`, or via `systemctl --user` / `sudo -n systemctl` when that fails.
6. Check that `mqtt-bridge` is active.

After a hard reinstall `config.json` is gone. The bridge then starts in wait mode and the onboarding server stays reachable. Finish the onboarding and put the mqtt login back in `config.json`; it is not stored anywhere else. Without that login the pico can still do discovery, but it cannot publish. Then run the soft deploy again (or restart the service) to load the new config.

## safety

- The scripts do not store passwords. The ssh password goes through `getpass` and only to the ssh connection.
- `DMZ_KEY` is optional; without that variable the script asks for a password.
- The mqtt login is not in this repo. The pico gets it via udp discovery from the dmz. That discovery sends the login as plain text over the lan, so anyone on that network can ask for it.
- The ssh host key is accepted automatically the first time. That is fine on a network you trust, but it is not a strict host key check.

## why this works

- `bridge.py` always starts `onboarding_server.py`. It listens on tcp/5005 and udp/5005.
- The tkinter app finds the dmz via udp and sends the new config over tcp. The dmz keeps its own mqtt credentials.
- The pico only needs to know how to get on wifi. The broker, the login and the rest come via udp discovery and mqtt. That way the pico can be flashed anywhere, even when the dmz is not there yet.
- Both scripts clone `main`. If you want another branch or fork, change `REPO` or `BRANCH` at the top of the script.

## troubleshooting

- `mpremote`, `nus-server` or `paramiko` not found: `python -m pip install -r requirements.txt`
- COM port busy: close Thonny or another serial monitor and try again
- pico not found: check `mpremote connect list`, or pass the port as an argument
- pico gets no mqtt login: is the dmz on and reachable? check udp/5005 on the dmz. If the pico wifi and dmz are in different subnets, broadcast discovery from the pico does not reach the dmz: run `deploy_pico.py` while the dmz is reachable from your pc so it seeds `broker.json`, or re-run it after the dmz ip changed
- dmz not reachable: check the address and whether `ssh <username>@<host>` works
- `ssh login failed`: check the username and password (or your `DMZ_KEY`)
- bridge does not restart: run `journalctl -u mqtt-bridge -n 20` on the dmz
- no data after `hard`: put the mqtt login back in `config.json` and restart the bridge with a soft deploy
