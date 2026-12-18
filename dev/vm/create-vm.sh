#!/usr/bin/env bash
# Create a KVM/libvirt test VM (shows up in Virtual Machine Manager) running
# the dev test Home Assistant with the simulated house.
#
# Debian 13 cloud image + cloud-init: installs Docker, clones this repo,
# starts dev/docker-compose.yaml and (unless --no-setup) does onboarding,
# creates the heating system with all simulated rooms and switches on the
# learning features, with the sim in real time (they time warm-ups in real
# minutes).
#
#   ./create-vm.sh                       # VM "cmt-test", branch dev (v2 work collects there)
#   ./create-vm.sh --branch main --name cmt-main
#   ./create-vm.sh --delete              # remove the VM and its disk
#
# Needs: virt-install, virsh, qemu-img, curl (Fedora: sudo dnf install virt-install qemu-img)
set -euo pipefail

NAME="cmt-test"
BRANCH=""
REPO="https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat"
MEMORY=2048
VCPUS=2
DISK_GB=16
USERNAME="test"
PASSWORD="testtest"
SSH_KEY=""
SETUP=1
WAIT=1
WAIT_MIN=30
SPEED=1
AUTO_APPLY=0
LANGUAGE="en"
DELETE=0
CONNECT="qemu:///system"
IMAGES="${CMT_IMAGES:-/var/lib/libvirt/images}"  # override with CMT_IMAGES
BASE_URL="https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2"
BASE_IMG="$IMAGES/debian-13-genericcloud-amd64.qcow2"

usage() {
  sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'
  cat <<EOF

Options:
  --name NAME        VM name (default $NAME)
  --branch BRANCH    repo branch to run (default: dev)
  --memory MB        default $MEMORY
  --vcpus N          default $VCPUS
  --disk GB          default $DISK_GB
  --username NAME    HA owner and VM login user (default $USERNAME)
  --password PASS    HA owner and VM console password (default $PASSWORD)
  --ssh-key FILE     public key for the VM user (default ~/.ssh/id_ed25519.pub, id_ecdsa.pub or id_rsa.pub; ~/.ssh/cmt-test_ed25519 is always added)
  --speed N          sim seconds per real second (default $SPEED, real time; 30 = an hour in 2 min)
  --auto-apply       let the learning features apply PID advice automatically
  --language CODE    Home Assistant's language, en or nl (default $LANGUAGE)
  --no-setup         only start HA, leave onboarding and the heating system to you
  --no-wait          return once the VM has an IP, without waiting for first boot to finish
  --delete           delete VM NAME and its disk
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --name) NAME="$2"; shift 2 ;;
    --branch) BRANCH="$2"; shift 2 ;;
    --memory) MEMORY="$2"; shift 2 ;;
    --vcpus) VCPUS="$2"; shift 2 ;;
    --disk) DISK_GB="$2"; shift 2 ;;
    --username) USERNAME="$2"; shift 2 ;;
    --password) PASSWORD="$2"; shift 2 ;;
    --ssh-key) SSH_KEY="$2"; shift 2 ;;
    --speed) SPEED="$2"; shift 2 ;;
    --auto-apply) AUTO_APPLY=1; shift ;;
    --language) LANGUAGE="$2"; shift 2 ;;
    --no-setup) SETUP=0; shift ;;
    --no-wait) WAIT=0; shift ;;
    --delete) DELETE=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
done

DISK="$IMAGES/$NAME.qcow2"
# One password prompt: sudo once and keep it fresh until the script ends. Without
# the libvirt group, every virsh call asks polkit for the password again, so
# libvirt then goes through sudo as well.
sudo -v || exit 1
( while sleep 50; do sudo -n true 2>/dev/null || exit; done ) &
SUDO_KEEPALIVE=$!
trap 'kill "$SUDO_KEEPALIVE" 2>/dev/null' EXIT
AS_ROOT=()
grep -qx libvirt <<<"$(id -nG | tr ' ' '\n')" || AS_ROOT=(sudo)
virsh_() { "${AS_ROOT[@]}" virsh --connect "$CONNECT" "$@"; }

if [[ $DELETE -eq 1 ]]; then
  if virsh_ dominfo "$NAME" >/dev/null 2>&1; then
    virsh_ destroy "$NAME" >/dev/null 2>&1 || true
    virsh_ undefine "$NAME" --nvram >/dev/null 2>&1 || virsh_ undefine "$NAME" >/dev/null
    echo "Removed VM $NAME"
  fi
  if sudo test -f "$DISK"; then sudo rm -f "$DISK"; echo "Removed $DISK"; fi
  exit 0
fi

for cmd in virt-install virsh qemu-img curl ssh-keygen; do
  command -v "$cmd" >/dev/null || { echo "Missing $cmd (Fedora: sudo dnf install virt-install qemu-img curl)" >&2; exit 1; }
done
if [[ ! "$USERNAME" =~ ^[a-z][a-z0-9_-]*$ ]]; then
  echo "--username must be a lowercase login name" >&2; exit 2
fi
if [[ ! "$SPEED" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
  echo "--speed must be a number from 1 to 600" >&2; exit 2
fi
if [[ ! "$LANGUAGE" =~ ^[a-z]{2}$ ]]; then
  echo "--language must be a language code such as en or nl" >&2; exit 2
fi
if [[ ${#PASSWORD} -lt 6 ]]; then
  echo "--password needs at least 6 characters" >&2; exit 2
fi
if virsh_ dominfo "$NAME" >/dev/null 2>&1; then
  echo "VM $NAME already exists. Remove it first: $0 --name $NAME --delete" >&2; exit 1
fi

# The test VM runs the dev branch, where v2 pull requests are merged first
[[ -z "$BRANCH" ]] && BRANCH="dev"
if [[ -z "$SSH_KEY" ]]; then
  for k in "$HOME/.ssh/id_ed25519.pub" "$HOME/.ssh/id_ecdsa.pub" "$HOME/.ssh/id_rsa.pub"; do
    [[ -f "$k" ]] && { SSH_KEY="$k"; break; }
  done
fi
# SSH without a password: a key of its own for the test VMs (no passphrase, made
# once), and an ~/.ssh/config block for libvirt's network. The VMs are throwaway and
# get the same addresses again, so their host keys aren't checked or remembered.
CMT_KEY="$HOME/.ssh/cmt-test_ed25519"
mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"
[[ -f "$CMT_KEY" ]] || ssh-keygen -q -t ed25519 -N "" -C "cmt-test VMs" -f "$CMT_KEY"
if ! grep -qs "$CMT_KEY" "$HOME/.ssh/config"; then
  printf '%s\n' "" \
    "# Cloudless Multiroom Thermostat test VMs (dev/vm/create-vm.sh)" \
    "Host 192.168.122.*" \
    "    IdentityFile $CMT_KEY" \
    "    StrictHostKeyChecking no" \
    "    UserKnownHostsFile /dev/null" \
    "    LogLevel ERROR" >> "$HOME/.ssh/config"
  chmod 600 "$HOME/.ssh/config"
  echo "Added a block for the test VMs (192.168.122.*) to ~/.ssh/config"
fi
KEYS="\"$(cat "$CMT_KEY.pub")\""
[[ -n "$SSH_KEY" ]] && KEYS="$KEYS, \"$(cat "$SSH_KEY")\""
KEY_LINE="    ssh_authorized_keys: [$KEYS]"

if ! sudo test -f "$BASE_IMG"; then
  echo "Downloading Debian 13 cloud image (once, ~400 MB)..."
  sudo curl -fL --progress-bar -o "$BASE_IMG.part" "$BASE_URL"
  sudo mv "$BASE_IMG.part" "$BASE_IMG"
fi
echo "Creating ${DISK_GB} GB disk $DISK (backed by the base image)..."
sudo qemu-img create -q -f qcow2 -F qcow2 -b "$BASE_IMG" "$DISK" "${DISK_GB}G"

SETUP_CMD="echo 'Skipping heating setup (--no-setup)'"
if [[ $SETUP -eq 1 ]]; then
  SETUP_CMD="python3 /opt/thermostat/dev/setup_heating.py --onboard --wait 1200 --learning --speed $SPEED --language $LANGUAGE --username '$USERNAME' --password '$PASSWORD'"
  [[ $AUTO_APPLY -eq 1 ]] && SETUP_CMD="$SETUP_CMD --auto-apply"
fi

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"; kill "$SUDO_KEEPALIVE" 2>/dev/null' EXIT
cat > "$TMP/user-data" <<EOF
#cloud-config
hostname: $NAME
users:
  - name: $USERNAME
    shell: /bin/bash
    groups: [sudo]
    sudo: "ALL=(ALL) NOPASSWD:ALL"
    lock_passwd: false
$KEY_LINE
chpasswd:
  expire: false
  users:
    - {name: $USERNAME, password: "$PASSWORD", type: text}
ssh_pwauth: true
package_update: true
packages: [git, curl, ca-certificates, python3, qemu-guest-agent]
write_files:
  - path: /usr/local/bin/cmt-update
    permissions: "0755"
    content: |
      #!/bin/sh
      # Pull the latest code of the branch and restart the test HA
      set -e
      cd /opt/thermostat && git pull --ff-only
      cd dev && docker compose up -d && docker compose restart
runcmd:
  - systemctl enable --now qemu-guest-agent
  - curl -fsSL https://get.docker.com | sh
  - usermod -aG docker $USERNAME
  - git clone --branch "$BRANCH" "$REPO" /opt/thermostat
  - echo "CMT_LANGUAGE=$LANGUAGE" > /opt/thermostat/dev/.env
  - cd /opt/thermostat/dev && docker compose up -d
  - if $SETUP_CMD; then touch /var/lib/cmt-ready; else touch /var/lib/cmt-failed; fi
final_message: "Cloudless Multiroom Thermostat test VM ready after \$UPTIME s"
EOF
printf 'instance-id: %s\nlocal-hostname: %s\n' "$NAME-$(date +%s)" "$NAME" > "$TMP/meta-data"

OSINFO="linux2022"
if command -v osinfo-query >/dev/null && grep -q debian13 <<<"$(osinfo-query os short-id=debian13 2>/dev/null)"; then
  OSINFO="debian13"
fi

echo "Creating VM $NAME (branch $BRANCH)..."
"${AS_ROOT[@]}" virt-install --connect "$CONNECT" \
  --name "$NAME" \
  --memory "$MEMORY" --vcpus "$VCPUS" \
  --osinfo "$OSINFO" \
  --disk "path=$DISK,format=qcow2,bus=virtio" \
  --network network=default,model=virtio \
  --channel unix,target.type=virtio,target.name=org.qemu.guest_agent.0 \
  --cloud-init "user-data=$TMP/user-data,meta-data=$TMP/meta-data" \
  --import --noautoconsole

echo -n "Waiting for an IP address"
IP=""
for _ in $(seq 1 60); do
  IP=$(virsh_ domifaddr "$NAME" 2>/dev/null | awk '/ipv4/ {split($4, a, "/"); print a[1]; exit}')
  [[ -n "$IP" ]] && break
  echo -n "."; sleep 5
done
echo

# First boot (Docker, Home Assistant, onboarding, heating setup) takes several
# minutes after the VM gets its IP. Until the setup is done, HA shows its own
# "create a new home" onboarding page. cloud-init's last step touches
# /var/lib/cmt-ready on success or /var/lib/cmt-failed; ask the guest agent.
# 0 = file is there, 1 = not (yet), 2 = can't tell.
vm_file() {
  local out handle
  if ! out=$(virsh_ qemu-agent-command "$NAME" \
      "{\"execute\":\"guest-file-open\",\"arguments\":{\"path\":\"$1\",\"mode\":\"r\"}}" 2>&1); then
    # Agent not up yet, or the file isn't there yet: keep waiting. Anything
    # else (command disabled, no permission) means we can't tell.
    [[ "$out" == *"not responding"* || "$out" == *"not connected"* || "$out" == *"No such file"* ]] && return 1
    return 2
  fi
  handle=$(sed -n 's/.*"return":\([0-9]*\).*/\1/p' <<<"$out")
  [[ -n "$handle" ]] && virsh_ qemu-agent-command "$NAME" \
    "{\"execute\":\"guest-file-close\",\"arguments\":{\"handle\":$handle}}" >/dev/null 2>&1
  return 0
}

HA_URL="http://${IP:-<vm-ip>}:8124"
LOGIN="login $USERNAME / $PASSWORD"
[[ $SETUP -eq 0 ]] && LOGIN="$LOGIN (do onboarding yourself)"
STATE="booting"
if [[ $WAIT -eq 1 ]]; then
  WHAT="installs Docker and Home Assistant"
  [[ $SETUP -eq 1 ]] && WHAT="$WHAT, then sets up the heating system"
  echo "Waiting for first boot to finish ($WHAT)."
  echo "This usually takes 5 to 10 minutes; Ctrl+C stops waiting, not the VM."
  echo -n "Waiting"
  START=$SECONDS
  while (( SECONDS - START < WAIT_MIN * 60 )); do
    rc=0; vm_file /var/lib/cmt-ready || rc=$?
    if [[ $rc -eq 0 ]]; then STATE="ready"; break; fi
    if [[ $rc -eq 2 ]]; then STATE="unknown"; break; fi
    if vm_file /var/lib/cmt-failed; then STATE="failed"; break; fi
    echo -n "."; sleep 15
  done
  echo
  [[ $STATE == "booting" ]] && STATE="slow"
fi

PROGRESS="ssh $USERNAME@${IP:-<vm-ip>} sudo tail -f /var/log/cloud-init-output.log"
READY_CHECK="ssh $USERNAME@${IP:-<vm-ip>} test -f /var/lib/cmt-ready && echo ready"
case "$STATE" in
  ready)
    HEAD="VM $NAME is ready (branch $BRANCH). Open Home Assistant now:" ;;
  failed)
    HEAD="VM $NAME finished first boot, but setting up Home Assistant FAILED
(branch $BRANCH). See the end of the progress log below for the error, then
remove the VM and create it again. Don't use \"create a new home\" on its page." ;;
  slow)
    HEAD="VM $NAME is still busy after $WAIT_MIN minutes (branch $BRANCH). Home Assistant
is not ready yet; check the progress log below for errors, and open the
address below once this prints \"ready\":
  $READY_CHECK" ;;
  *)
    HEAD="VM $NAME is booting (branch $BRANCH). Home Assistant is NOT reachable yet:
first boot installs Docker and Home Assistant, which takes about 5 to 10
minutes more."
    [[ $SETUP -eq 1 ]] && HEAD="$HEAD Until then its page shows \"create a new home\": don't
use that, the VM does it for you."
    HEAD="$HEAD Wait until this prints \"ready\", then open the address below:
  $READY_CHECK" ;;
esac

cat <<EOF

$HEAD

  Home Assistant:  $HA_URL   $LOGIN
  SSH / console:   ssh $USERNAME@${IP:-<vm-ip>}   (password $PASSWORD)
  Progress:        $PROGRESS
  New code:        ssh $USERNAME@${IP:-<vm-ip>} sudo cmt-update
  Remove:          $0 --name $NAME --delete
EOF
