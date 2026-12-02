#!/usr/bin/env bash
# Run manually on the Proxmox host only after reviewing the script and assets.
set -Eeuo pipefail
execute=false
if [[ ${1:-} == --execute ]]; then execute=true; shift; fi
if [[ $# != 4 ]]; then
  echo "Usage: $0 [--execute] VMID STORAGE BIOS_IMAGE.img.gz EXPECTED_SHA256" >&2
  exit 2
fi
vmid=$1 storage=$2 image=$3 expected=$4
[[ $vmid =~ ^[1-9][0-9]{2,8}$ ]] || { echo 'Invalid VMID' >&2; exit 2; }
[[ $storage =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]] || { echo 'Invalid storage ID' >&2; exit 2; }
[[ $expected =~ ^[a-fA-F0-9]{64}$ ]] || { echo 'A trusted SHA256 is required' >&2; exit 2; }
[[ $(basename "$image") == *-x86-64-generic-ext4-combined.img.gz ]] || {
  echo 'Only the x86/64 generic ext4 BIOS combined image is supported by this helper' >&2; exit 2;
}
[[ -f $image && ! -L $image ]] || { echo 'Local regular image required' >&2; exit 2; }
actual=$(sha256sum -- "$image"); actual=${actual%% *}
[[ ${actual,,} == "${expected,,}" ]] || { echo 'Checksum mismatch; nothing imported' >&2; exit 1; }
gzip -t -- "$image"
printf 'Verified image. Plan: create new VM %s on %s, import BIOS disk, no NICs, no boot.\n' "$vmid" "$storage"
if ! $execute; then
  echo 'Preview only. Add --execute to explicitly create this new VM.'
  exit 0
fi
[[ $EUID == 0 && $(uname -m) == x86_64 ]] || { echo 'Requires root on x86_64 Proxmox' >&2; exit 1; }
for command in qm pvesh pvesm; do command -v "$command" >/dev/null; done
# Proxmox validates the ID is unused cluster-wide, including containers.
pvesh get /cluster/nextid --vmid "$vmid" >/dev/null
pvesm status --storage "$storage" --content images | grep -qE '[[:space:]]active[[:space:]]' || {
  echo 'Storage is unavailable for VM images' >&2; exit 1;
}
temp=$(mktemp -d)
trap 'rm -f -- "$temp/disk.img"; rmdir -- "$temp"' EXIT
gzip -dc -- "$image" > "$temp/disk.img"
qm create "$vmid" --name openwrt-fullcone --ostype l26 --cores 2 --memory 1024 \
  --bios seabios --scsihw virtio-scsi-pci --serial0 socket --vga serial0 --onboot 0
# No automatic VM deletion on failure; retain partial state for inspection.
qm disk import "$vmid" "$temp/disk.img" "$storage" --format raw
volume=$(qm config "$vmid" | sed -n 's/^unused0: //p')
[[ -n $volume && $volume != *$'\n'* ]] || { echo 'Inspect imported disk manually' >&2; exit 1; }
qm set "$vmid" --scsi0 "$volume" --boot order=scsi0
echo "Created stopped VM $vmid without network adapters. Review docs/Proxmox.md before adding NICs or booting."
