# OpenWrt Full Cone NAT - x86/64

Build **official stable OpenWrt sources** with [SONiC-style Full Cone NAT](https://github.com/mufeng05/openwrt-sonic-fullcone), Firewall4 and LuCI integration. This project targets **x86/64 only** and produces generic ext4 combined images for BIOS and EFI.

Successful compilation does not establish that a VM boots or that Full Cone NAT works at runtime. Automated builds are published as **prereleases** until those checks are completed.

## Download firmware

Open [Releases](https://github.com/Corgei/OpenWrt_FullCone_NAT/releases) and choose a completed build. Download the BIOS `*-generic-ext4-combined.img.gz` or EFI `*-generic-ext4-combined-efi.img.gz`, along with `sha256sums`, `sources.lock.json` and `build-manifest.json`. Downloads are public and require no GitHub token.

GitHub's `/releases/latest` endpoint excludes prereleases; use the release list or the installer below.

## Install a Proxmox VM

The Community Scripts-style setup wizard is included in **this repository**. A separate `ProxmoxVE` fork is not required. The wizard retains Default/Advanced settings, resource and storage selection, LAN/WAN configuration, disk import and the optional final VM start.

Read [the installation guide](docs/Proxmox.md) before running this pinned installer in the **Proxmox node Shell**:

```bash
bash -c "$(curl -fsSL https://raw.githubusercontent.com/Corgei/OpenWrt_FullCone_NAT/49b8e18db8a2e51d4f800bd751b7b3db87717867/install/proxmox-openwrt-fullcone.sh)"
```

This command runs a real installer after interactive confirmation. It creates a new VM and temporarily boots it without NICs to configure the guest. It then attaches the selected NICs and starts the VM if requested. Choose **Advanced** to isolate LAN and WAN; upstream defaults put both on `vmbr0`. The wizard uses a pinned official Community Scripts core; it does not depend on `Corgei/ProxmoxVE`.

For a smaller, manual import that leaves the VM stopped without NICs, use [the local-image helper](docs/Proxmox.md#manual-import-from-a-local-image).

## Automated and manual builds

- The **Firmware** workflow checks daily at **21:17 UTC** (04:17 in Vietnam; GitHub may delay scheduled runs) for the official OpenWrt `stable_version`, the latest published SONiC integration release (or master when there are no published releases), and SONiC Git tag changes.
- **Actions > Firmware > Run workflow** builds the committed lock by default. Enable `discover` to resolve current upstream sources. Enable `rebuild` to rebuild an existing release as an Actions artifact without overwriting release assets.
- Discovery writes exact commits, feed pins and patch SHA256 values to `candidate-lock.json` before compilation. Successful releases include that lock. Review and commit a release lock to change the default source set.
- Changes to build scripts, firmware workflow, config or the lock trigger a build on `main`. Installer/documentation changes are checked by **Validate** and do not independently trigger a firmware build on push.
- Compatibility failures retain diagnostics and stop publication. Nothing automatically installs or updates firmware on a router or Proxmox host.

## Build locally on Linux

Use Ubuntu 24.04 with approximately 50 GB of free space and, as a practical starting point, 8 GB of RAM. Build as a normal user. Prerequisite packages are listed in the firmware workflow.

```bash
git clone https://github.com/Corgei/OpenWrt_FullCone_NAT.git
cd OpenWrt_FullCone_NAT
bash scripts/build.sh sources.lock.json
```

The `work/` directory must not already exist. To rebuild a release, check out its `pipeline_commit` and use its release lock. Sources and patches are pinned, but runner packages and the complete build environment are not frozen; **bit-for-bit reproducibility is not yet established**. Preserve source mirrors and downloads for long-term rebuilds.

## OW VM packages

The x86/64 image includes SmartDNS, LuCI Terminal, QEMU guest tools and the pinned nftables variants of mwan3 and its LuCI app. The build checks the package manifest before publishing. Keep the router configuration during sysupgrade to retain your existing DNS and network settings.

## Configure and maintain

Full Cone NAT is **disabled by default**. Enable the global gate and the intended WAN zone in LuCI after testing the VM. No private network configuration or credentials are embedded in the image.

See [architecture and sources](docs/Architecture.md), [runtime validation](docs/Validation.md), [updates and rollback](docs/Updates.md), and [third-party notices](THIRD_PARTY.md).
