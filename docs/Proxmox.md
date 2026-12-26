# Install a Proxmox VM

No firmware build workflow accesses Proxmox. Run an installer yourself only when you intend to create a new VM. Neither installation method has been tested on an actual Proxmox host yet.

## Community Scripts-style setup wizard

The full wizard is included at `install/proxmox-openwrt-fullcone.sh`. It preserves the upstream OpenWrt Default/Advanced setup flow while downloading this project's firmware. No separate Community Scripts fork or GitHub token is needed. The official core helpers are still downloaded at a pinned commit.

Run this reviewed, pinned command in **Proxmox > node > Shell**:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Corgei/OpenWrt_FullCone_NAT/49b8e18db8a2e51d4f800bd751b7b3db87717867/install/proxmox-openwrt-fullcone.sh)"
```

1. Select **Default** or **Advanced**. Advanced lets you choose VMID, hostname, CPU, RAM, disk size, storage, LAN/WAN bridges, LAN IP/netmask, MAC addresses, VLANs, MTU and whether to start the VM when finished.
2. Review the selected Full Cone release and network plan. Confirm explicitly to continue. The installer includes any prereleases as well as regular releases; neither label establishes runtime validation.
3. The installer downloads the BIOS image, validates SHA256 and gzip, creates the SeaBIOS VM and imports/resizes its virtual disk.
4. It temporarily boots the VM **without NICs** and sends guest UCI configuration through the console, then waits for shutdown. This temporary boot also happens when you choose not to start the VM at the end.
5. It attaches the selected LAN/WAN NICs and starts the VM if requested. Open the configured LAN IP in LuCI and set a root password before exposing it to a network. Full Cone itself remains disabled until you enable it in Firewall4/LuCI.

**Choose isolated LAN/WAN networks for the first test.** Upstream defaults use 1 CPU, 256 MiB RAM, a 1 GiB disk, LAN `192.168.1.1`, and both NICs on `vmbr0`. The wizard warns and requires confirmation if both NICs share a bridge/VLAN. OpenWrt's default DHCP service can affect other devices on that network. The script does not create host bridges or change host network configuration.

The core may install missing host tools such as `jq` or `gzip`, as in upstream Community Scripts. Custom-image telemetry is disabled. A failed newly created VM is retained for inspection instead of being automatically deleted. `FULLCONE_RELEASE` can select an exact release tag; otherwise the newest complete public release is chosen. Interactive confirmation is required; unattended mode is not supported.

Increasing the virtual disk does **not** automatically expand the root partition/ext4 filesystem. Back up before following OpenWrt's x86 filesystem expansion procedure if more package storage is required.

The wizard inherits upstream's console/boot timing assumptions. A running VM or successful shutdown does not independently prove every UCI command succeeded. Check the guest console, NIC-to-interface mapping and LuCI after the first test installation. See [runtime validation](Validation.md).

## Manual import from a local image

This smaller alternative uses `scripts/proxmox-import.sh`, also included in release assets. It never boots or configures guest networking automatically.

1. Download the BIOS image, `sha256sums` and `build-manifest.json` from the same release. Verify the release, commit and expected image SHA256 using a trusted download. A checksum detects corruption or a wrong file; it is not an independent signature against a compromised release account.
2. Transfer the image and reviewed helper to the host. Select an unused VMID and an active storage supporting VM images. The ID/storage below are examples.
3. Preview without creating a VM:

```bash
bash proxmox-import.sh 900 local-lvm openwrt-x86-64-generic-ext4-combined.img.gz EXPECTED_SHA256
```

4. Replace `EXPECTED_SHA256` with the image's 64-character SHA256. Add `--execute` before the VMID only after reviewing the plan. The helper checks the cluster-wide ID and storage, creates a SeaBIOS VM, and imports the disk. The VM remains **stopped, with onboot disabled and no NICs**. Partial imports are retained for inspection.
5. Configure isolated NICs yourself, boot through the console, set a root password and verify LAN/WAN interface mapping before connecting to production networks. Do not assume MAC-to-ethX ordering without checking.

This helper does not resize the disk. The firmware rootfs build setting is 512 MiB. EFI images require a separate manual OVMF setup with an appropriate EFI disk/Secure Boot configuration; both included helpers target the BIOS image. Use a **VM**, not an LXC container: an LXC shares the host kernel and cannot boot this patched OpenWrt kernel.
