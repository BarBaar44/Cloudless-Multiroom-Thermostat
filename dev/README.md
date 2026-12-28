# Test environment

A throwaway Home Assistant with a simulated house, to try Cloudless Multiroom Thermostat without touching a real heating system.

**Naming.** In the test HA, the docs and screenshots, call the integration **Cloudless Multiroom Thermostat**, or **Cloudless** for short (the sidebar dashboard is "Cloudless"). Don't call it "Heating": that's a generic word, not the product.

Nothing here controls real hardware. The `heating_sim` integration fakes everything:

| What | Entities |
|---|---|
| Room temperature sensors | `sensor.sim_<room>_temperature` |
| TRVs (regulate their own valve) | `climate.sim_<room>_trv_<n>` |
| TRV external temperature inputs | `number.sim_<room>_trv_<n>_external_temperature` |
| Boiler thermostat with a PID, like [`thermostat.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/thermostat.yaml) | `climate.sim_boiler` |
| Its settings, like the numbers in `thermostat.yaml` | `number.sim_central_heating_max_flow_temperature`, `number.sim_central_heating_kp`, `_ki`, `_kd` |
| What the PID is doing | `sensor.sim_central_heating_pid_result`, `sensor.sim_central_heating_pid_integral` |
| Boiler readings | `sensor.sim_boiler_water_temperature`, `sensor.sim_boiler_return_water_temperature`, `sensor.sim_boiler_flow_request`, `sensor.sim_boiler_relative_modulation`, `sensor.sim_boiler_burner_power`, `sensor.sim_boiler_burner_starts` |
| Hot water temperature on the boiler (read only on purpose) | `sensor.sim_boiler_hot_water_setpoint` |
| Boiler relay (on/off heat source) | `switch.sim_boiler_relay` |
| Central heating enable | `switch.sim_ch_enabled` |
| Boiler signals | `binary_sensor.sim_boiler_flame`, `binary_sensor.sim_central_heating_active`, `binary_sensor.sim_hot_water_active` |
| Gas meter (m³) | `sensor.sim_gas_meter` |
| Gas prices for tomorrow | `sensor.sim_gas_price_tomorrow_before_6`, `sensor.sim_gas_price_tomorrow_after_6` |
| Outdoor temperature and weather with an hourly forecast | `sensor.sim_outdoor_temperature`, `weather.sim_weather` |
| Windows, presence and a shower (toggle these yourself) | `input_boolean.sim_living_room_garden_door`, `input_boolean.sim_master_bedroom_window`, `input_boolean.sim_somebody_home`, `input_boolean.sim_hot_water` |
| How fast the sim runs | `number.sim_speed` |

Rooms: Living Room (3 TRVs, garden door), Office, Sports Room, Master Bedroom (2 TRVs, window) and Attic (no TRVs, only adds demand). These five are added to the heating system by `setup_heating.py`.

The sim also gives Home Assistant three floors and puts the rooms and the boiler (in the attic) on them, so the overview card can show a house. It only does so while there are no floors at all.

Two spare rooms are simulated but not added, so you can try "Add room" in the UI with real entities to pick:

| Spare room | Temperature sensor | TRVs | External inputs | Window |
|---|---|---|---|---|
| Guest Room | `sensor.sim_guest_room_temperature` | `climate.sim_guest_room_trv_1`, `_trv_2` | `number.sim_guest_room_trv_1_external_temperature`, `_trv_2_` | `input_boolean.sim_guest_room_window` |
| Bathroom | `sensor.sim_bathroom_temperature` | `climate.sim_bathroom_trv_1` | `number.sim_bathroom_trv_1_external_temperature` | none |

## How the house behaves

It is built to act like the house this integration was made in, so the learning features have something real to learn from.

- **Thermostat.** `climate.sim_boiler` works like `thermostat.yaml`: its PID compares the target it gets from the integration with the winning room temperature, and asks the boiler for a flow temperature of its output times the flow limit (40 °C by default). Change Kp, Ki or Kd and warm-ups really change.
- **Boiler.** It can't burn lower than 6.1 kW. When the open radiators take less than that, the water overheats, the burner stops, and it may only start again after 5 minutes. One room heating alone makes it start and stop often; several rooms together run smoother. You can watch this in `sensor.sim_boiler_burner_starts`.
- **Rooms.** A room warms up when the water is hotter than the room and its TRVs are open, and cools towards the outdoor temperature, faster with a window open. A TRV opens when its target is above what it measures: the external input when it got one in the last 2 hours, otherwise its own sensor, which reads 1.5 °C warm like a real TRV on a radiator.
- **Shower.** Turning on `input_boolean.sim_hot_water` makes the burner heat hot water. Central heating waits until it is off, as on a combi boiler.
- **Gas.** The meter counts gas from what the burner burns, plus a fixed amount per minute of hot water.

All of it lives in `config/custom_components/heating_sim/model.py`, without Home Assistant, so it can be tried on its own: `python3 dev/config/custom_components/heating_sim/model.py` prints a warm-up.

## Speed

`number.sim_speed` is how many sim seconds pass per real second. At 30 one hour passes in two minutes, handy for trying rooms, windows and presence. **The learning features need 1 (real time):** they time warm-ups in real minutes, so at higher speeds every warm-up is too short to count. Change it any time; the value is kept over a restart.

## Start

Two options: Docker on any machine, or a VM in Virtual Machine Manager (libvirt/KVM). Both run the code of the branch you have checked out.

**Branches:** `dev` is always in line with `main` (a workflow merges `main` into `dev` after every push to `main`), so `dev` runs the latest release plus these test tools. **To test a change, start from its own branch**: `--branch feat/my-change` for the VM, or `git checkout feat/my-change` for Docker.

### Get the code

Needs `git`. Clone the repo on the `dev` branch:

```bash
git clone -b dev https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat.git ~/Cloudless-Multiroom-Thermostat
cd ~/Cloudless-Multiroom-Thermostat
```

Already cloned? Update it instead: `cd ~/Cloudless-Multiroom-Thermostat && git checkout dev && git pull`.

All paths below are relative to this repo folder.

### Option 1: Docker

Requires Docker with Compose.

```bash
cd ~/Cloudless-Multiroom-Thermostat/dev
docker compose up -d
```

Open http://localhost:8124 (port 8124 so it never clashes with a real HA on 8123) and finish onboarding.

The integration is mounted read only from `../custom_components/`, so after changing its code: `docker compose restart`.

**In Dutch:** put `CMT_LANGUAGE=nl` in `dev/.env` (next to `docker-compose.yaml`) and `docker compose up -d`:

```bash
cd ~/Cloudless-Multiroom-Thermostat/dev
echo CMT_LANGUAGE=nl > .env
docker compose up -d
```

Home Assistant's language then is Dutch, so the integration's setup, options, entities and messages show in Dutch. Your profile's language must be on the server language (Profile > Language), or on Nederlands. The Cloudless Thermostat Card stays English for now.

### Option 2: VM in Virtual Machine Manager (Fedora)

The script is [`dev/vm/create-vm.sh`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/dev/vm/create-vm.sh). It builds a Debian 13 VM on your machine and lets cloud-init do the rest: it installs Docker, clones this repo inside the VM on the `dev` branch, starts the same test HA and, unless you pass `--no-setup`, does onboarding, creates the heating system with all rooms, switches on the learning features with every field filled in, and sets the sim to real time. The VM shows up in Virtual Machine Manager like any other.

**1. Once: install the VM tools.** Skip this if Virtual Machine Manager already runs VMs on your machine.

```bash
sudo dnf install -y git curl virt-install qemu-img virt-manager
sudo systemctl enable --now libvirtd
```

**2. Get the code on `dev`** (see [Get the code](#get-the-code)) **and go to the script's folder:**

```bash
cd ~/Cloudless-Multiroom-Thermostat/dev/vm
```

**3. Create the VM:**

```bash
./create-vm.sh                 # VM "cmt-test", English
./create-vm.sh --language nl   # VM "cmt-test", Home Assistant in Dutch
```

It asks for your sudo password once (disks live in `/var/lib/libvirt/images`; without the `libvirt` group, `virsh` runs through sudo too, so polkit doesn't ask again on every call), downloads the Debian cloud image once (~400 MB) and starts the VM. A VM named `cmt-test` that already exists is not overwritten: remove it first with `./create-vm.sh --delete`, or pick another name with `--name`.

**4. Wait for first boot.** Inside the VM, first boot installs Docker and Home Assistant and sets up the heating system. That takes about 5 to 10 minutes **after** the VM is created, and Home Assistant can't be opened before it's done. The script waits for this and shows dots meanwhile; leave it running until it prints `VM cmt-test is ready` (or that setting up failed). Ctrl+C only stops the waiting, not the VM. (`--no-wait` returns right away; then check yourself with the "ready" command below.)

**5. Open Home Assistant** at the address the script printed, `http://<vm-ip>:8124`, and log in with `test` / `testtest`.

**See "create a new home" (Home Assistant's onboarding)?** Don't click it: the VM creates the home and the `test` user itself, and doing it by hand makes that setup fail. You opened the page too early. Wait for `ready` (command below) and reload the page; it then shows the login. If the script said setting up **failed**, or the page still shows "create a new home" after `ready`, look at the end of the first-boot log (below) for the error, then start over: `./create-vm.sh --delete` and create the VM again.

**Don't install or update Cloudless Multiroom Thermostat through the Marketplace (or HACS) in the test VM or Docker setup.** The integration there is this repo's code, mounted read only into `/config/custom_components/cloudless_multiroom_thermostat`. The Marketplace doesn't know that: it offers to install the latest release (for example v2.0.9) and fails with `[Errno 16] Resource busy` when it tries to back up that folder. Even if it worked, it would replace the branch you're testing with the release. Click **Cancel** (Annuleren). To get new code from the branch, use `sudo cmt-update` (see below). If the offers get in the way, turn off the Marketplace in the test HA: Settings > Devices & services > Marketplace > three dots > Disable.

- Lost the IP? `virsh --connect qemu:///system domifaddr cmt-test`, or look in Virtual Machine Manager.
- Ready yet? `ssh test@<vm-ip> test -f /var/lib/cmt-ready && echo ready` prints `ready` once first boot is done. Failed? `ssh test@<vm-ip> test -f /var/lib/cmt-failed && echo failed`
- Follow the first boot: `ssh test@<vm-ip> sudo tail -f /var/log/cloud-init-output.log`
- SSH: `ssh test@<vm-ip>`, no password. The script makes a key of its own once, `~/.ssh/cmt-test_ed25519`, and adds a block for `192.168.122.*` (libvirt's network) to `~/.ssh/config` that uses it and skips host key checks, since a new VM gets the same address with a new host key. Your own `id_ed25519`, `id_ecdsa` or `id_rsa` key is added too; the password works as well.

**Later:**

- Pull new code from the branch and restart HA: `ssh test@<vm-ip> sudo cmt-update`
- Switch an existing VM to Dutch: `ssh test@<vm-ip> "echo CMT_LANGUAGE=nl | sudo tee /opt/thermostat/dev/.env && sudo cmt-update"`
- Remove: `./create-vm.sh --delete` (from `dev/vm`)

More examples:

```bash
./create-vm.sh --branch feat/my-change --name cmt-feat   # test a branch, in its own VM
./create-vm.sh --auto-apply                    # also let it apply PID advice by itself
./create-vm.sh --help                          # all options
```

Options: `--name`, `--branch` (default `dev`), `--memory`, `--vcpus`, `--disk`, `--username`, `--password`, `--ssh-key`, `--speed` (default 1), `--auto-apply`, `--language` (en or nl; default en), `--no-setup`, `--no-wait`, `--delete`. Another storage pool: `CMT_IMAGES=/path ./create-vm.sh`. The VM runs the `stable` Home Assistant image, so it tests against the current HA release.

## Add the heating system

On the VM this is already done for you (unless `--no-setup`).

Either through the UI (Settings > Devices & services > Add integration > Cloudless Multiroom Thermostat, then "Add room" per room), or with the script, which runs the same forms through the API:

1. Create a long-lived access token: your profile > Security > Long-lived access tokens.
2. Run:

```bash
python3 setup_heating.py --token <token>                       # boiler thermostat (climate)
python3 setup_heating.py --token <token> --source switch       # on/off relay instead
python3 setup_heating.py --token <token> --learning            # plus the learning features, real time
python3 setup_heating.py --token <token> --learning --auto-apply
```

On a fresh HA it can do onboarding as well: `python3 setup_heating.py --onboard --username test --password testtest`.

It creates "Sim heating" the v2 way: setup with the heat source and the first room (Office), then **Features** on (presence and away with `input_boolean.sim_somebody_home` and away mode off, windows, sun assist for the Office on `weather.sim_weather`, guest mode), then the other four rooms through Add room. It adds a Sleep preset (16 °C, not used in the Office) and a week schedule per room (weekdays Warm 06:30 to 08:30 and 17:00 to 22:30, Sleep at night; the Office Warm 08:00 to 17:00 on weekdays, then Off), and sets every room to heat. With `--learning` it also fills every field on the learning features page with a sim entity, following Living Room. Only one entry at a time: delete it first to switch heat source type.

## Things to try

- **Schedules (v2).** Open **Cloudless** in the sidebar: it holds the Cloudless Thermostat Card, set up for the sim (`config/heating-dashboard.yaml`). On another dashboard: Add card > Cloudless Thermostat Card. Rooms shows each room's schedule line and today strip; Today shows the whole house and what comes next; Week shows one room's week. The **Overview** view next to it is the [overview card](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/overview-card/). Tap a day to edit (drag on a wide screen, a list on a phone), **Presets…** for the presets dialog, tap a target for **Keep this until**. At speed 30 a day passes in 48 minutes, so switch points come by quickly.
- **Rooms without a schedule:** add the Guest Room or the Bathroom with Add room and pick **Scheduling off**, or try the upgrade path below.
- **Suspend and guest mode:** the header pills. Turn off `input_boolean.sim_somebody_home` with a change by hand on a room: it ends at once, unless Keep when everyone is away was ticked; with guest mode on nothing pauses.
- **Sun assist:** the Office waits for the sun at 08:00 on a sunny, mild forecast and checks its temperature an hour later (Configure > Sun assist).
- Set rooms to Heat and watch `sensor.sim_heating_winning_room`: the room with the biggest gap wins, its TRVs get the +1 °C buffer, `climate.sim_boiler` gets its target and starts asking for heat.
- Heat only the Master Bedroom and watch the burner start and stop; then heat the Living Room as well and see it calm down.
- Turn on `input_boolean.sim_living_room_garden_door`: after 30 s the living room pauses (`binary_sensor.living_room_paused`), its TRVs go to 10 °C; turn it off and it resumes.
- Turn off `input_boolean.sim_somebody_home`: all rooms pause and the CH switch goes off; turn it on and everything returns.
- Presets eco and warm on the room climates, pause/resume services, `set_all_off`.
- Learning features (at speed 1): a warm-up of the Living Room becomes an episode with water temperatures, overshoot and PID advice; with `--auto-apply` the advice is written to `number.sim_central_heating_kp` or `_ki` and checked on the next warm-ups. The evening report is in `sensor.sim_heating_learning_features_report`; call `cloudless_multiroom_thermostat.experimental_report` for one now. The night prediction runs at 21:00. Gas per degree-day needs a few real days of history, so it stays `unknown` at first. See [Learning features](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/learning/).
- Restart HA: rooms come back in the same mode, preset and target. The sim itself starts over (room temperatures from the config), but its settings (Kp, Ki, Kd, flow limit, speed) are kept.

## The upgrade path from v1

To see what an upgrade does to an existing house (every room without a schedule holds 15 °C, Repairs lists them, the card shows Make schedule and Scheduling off), set up the sim on v1 first and then switch to v2:

```bash
git checkout v1.9.2 && docker compose restart          # on the VM: cd /opt/thermostat/dev first
python3 setup_heating.py --token <token>               # the v1.9.2 version of this script
git checkout -                                         # back to the v2 branch
docker compose restart
```

## Tuning the simulation

In `config/configuration.yaml` under `heating_sim`:

- `outdoor_temperature`, `speed` (first start only), `tick_seconds`
- `boiler`: `min_kw`, `max_kw`, `anti_cycle_minutes`, `relay_flow_temperature` (the relay boiler's fixed flow), `hot_water_setpoint`
- per room: `start_temperature`, `trvs`, `heat_rate` (°C per hour with all valves open and the water 20 °C above the room), `radiator_kw` (heat the radiators take from the water then; default 1 per TRV), `loss_rate`, `window`
- `process_value`: the sensor the thermostat's PID reads, `gas_price_before_6`, `gas_price_after_6`

Restart after changes.

## Reset

```bash
docker compose down
git clean -fdX config/   # removes the test HA's database, users and entries
```

## Weekly check

[`.github/workflows/dev-env.yaml`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/.github/workflows/dev-env.yaml) rebuilds both test environments from scratch every Monday morning, and on PRs that change `dev/`:

- **Docker**: `docker-compose.yaml` on Home Assistant `stable` and `beta`. Try another release by hand with `HA_TAG=beta` (or a version such as `2026.12.2`) in `dev/.env`.
- **VM**: `vm/create-vm.sh` itself, in KVM on GitHub's Ubuntu runner (not Fedora, so the host side of Virtual Machine Manager isn't covered).

Each runs onboarding and `setup_heating.py`, lets the sim run for two minutes, then [`smoke_test.py`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/dev/smoke_test.py): the integration is loaded, a thermostat per room, the card is served, and no errors from the integrations in Home Assistant's log. Run it yourself after a setup:

```bash
python3 smoke_test.py --url http://<vm-ip>:8124
```

A failed run sends GitHub's usual workflow failure email; the job's log and the uploaded `ha-log-*` artifact show what broke.
